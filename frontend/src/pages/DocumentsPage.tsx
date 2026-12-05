import React, { useEffect, useState } from 'react';
import {
  CheckCircle2,
  Download,
  FileScan,
  FileText,
  Save,
  Sparkles,
  Trash2,
  Upload,
} from 'lucide-react';
import { api } from '../api';
import { SkeletonRows, StatusBadge } from '../components/ui';
import type { VehicleDocument, VehicleSummary } from '../types';

interface Props {
  initialVehicleId?: string;
  onToast: (msg: string) => void;
}

export default function DocumentsPage({ initialVehicleId, onToast }: Props) {
  const [vehicles, setVehicles] = useState<VehicleSummary[]>([]);
  const [docs, setDocs] = useState<VehicleDocument[]>([]);
  const [selectedDoc, setSelectedDoc] = useState<VehicleDocument | null>(null);
  const [filterVehicle, setFilterVehicle] = useState(initialVehicleId || '');
  const [uploadVehicleId, setUploadVehicleId] = useState(initialVehicleId || '');
  const [uploadDocType, setUploadDocType] = useState<'insurance' | 'puc' | 'rc' | 'service_invoice'>('insurance');
  const [uploading, setUploading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [loading, setLoading] = useState(true);

  const [editForm, setEditForm] = useState({
    title: '',
    policy_or_cert_number: '',
    provider_name: '',
    issue_date: '',
    expiry_date: '',
    coverage_amount: '',
  });

  const syncEditForm = (doc: VehicleDocument | null) => {
    if (!doc) return;
    setEditForm({
      title: doc.title || '',
      policy_or_cert_number: doc.policy_or_cert_number || '',
      provider_name: doc.provider_name || '',
      issue_date: doc.issue_date || '',
      expiry_date: doc.expiry_date || '',
      coverage_amount: doc.coverage_amount || '',
    });
  };

  const load = async (selectId?: string) => {
    setLoading(true);
    try {
      const [vList, dList] = await Promise.all([
        api.listVehicles(),
        api.listDocuments(filterVehicle || undefined),
      ]);
      setVehicles(vList);
      setDocs(dList);
      if (!uploadVehicleId && vList.length > 0) setUploadVehicleId(vList[0].id);

      const target =
        dList.find((d) => d.id === (selectId || selectedDoc?.id)) || dList[0] || null;
      setSelectedDoc(target);
      syncEditForm(target);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [filterVehicle]);

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file || !uploadVehicleId) return;
    setUploading(true);
    try {
      const fd = new FormData();
      fd.append('vehicle_id', uploadVehicleId);
      fd.append('doc_type', uploadDocType);
      fd.append('auto_create_reminder', 'true');
      fd.append('file', file);
      const created = await api.uploadDocument(fd);
      onToast(`OCR extracted '${created.original_filename}' (${Math.round(created.ocr_confidence * 100)}% confidence) & scheduled renewal alert!`);
      await load(created.id);
    } catch (err: any) {
      onToast(err.message || 'Upload failed.');
    } finally {
      setUploading(false);
      e.target.value = '';
    }
  };

  const handleGenerateSample = async () => {
    if (!uploadVehicleId) {
      onToast('Add a vehicle first before generating a sample document.');
      return;
    }
    setUploading(true);
    try {
      const created = await api.generateSampleDocument(uploadVehicleId, uploadDocType);
      onToast(`Generated synthetic ${uploadDocType.toUpperCase()} PDF & extracted fields via OCR!`);
      await load(created.id);
    } catch (err: any) {
      onToast(err.message || 'Could not generate sample document.');
    } finally {
      setUploading(false);
    }
  };

  const handleSaveFields = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedDoc) return;
    setSaving(true);
    try {
      const updated = await api.updateDocument(selectedDoc.id, {
        ...editForm,
        issue_date: editForm.issue_date || null,
        expiry_date: editForm.expiry_date || null,
        user_verified: true,
      });
      onToast('Document fields updated & marked user-verified!');
      await load(updated.id);
    } catch (err: any) {
      onToast(err.message || 'Could not update document.');
    } finally {
      setSaving(false);
    }
  };

  const handleDownload = async (doc: VehicleDocument) => {
    try {
      const blob = await api.downloadDocumentBlob(doc.id);
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = doc.original_filename;
      a.click();
      URL.revokeObjectURL(url);
    } catch (err: any) {
      onToast(err.message || 'Download failed.');
    }
  };

  const handleDelete = async (id: string) => {
    await api.deleteDocument(id);
    onToast('Document deleted.');
    setSelectedDoc(null);
    await load();
  };

  return (
    <div className="space-y-6">
      {/* Header & Upload Studio */}
      <div className="rounded-2xl border border-slate-200 bg-white p-5">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl font-extrabold text-slate-900 flex items-center gap-2">
              <FileScan className="h-6 w-6 text-sky-600" />
              Vehicle Document Manager & OCR Studio
            </h1>
            <p className="text-sm text-slate-500">
              Upload PDFs, images, or text files to extract policy numbers & expiry dates and auto-schedule renewals.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <select
              value={uploadVehicleId}
              onChange={(e) => setUploadVehicleId(e.target.value)}
              className="rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs font-semibold text-slate-700"
            >
              {vehicles.map((v) => (
                <option key={v.id} value={v.id}>
                  {v.nickname} ({v.registration_number})
                </option>
              ))}
            </select>
            <select
              value={uploadDocType}
              onChange={(e) => setUploadDocType(e.target.value as any)}
              className="rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs font-semibold text-slate-700"
            >
              <option value="insurance">Insurance Policy</option>
              <option value="puc">PUC Certificate</option>
              <option value="rc">Registration (RC)</option>
              <option value="service_invoice">Service Invoice</option>
            </select>
            <label className="inline-flex items-center gap-1.5 rounded-xl bg-slate-900 px-4 py-2 text-xs font-semibold text-white hover:bg-sky-600 transition cursor-pointer">
              <Upload className="h-3.5 w-3.5" />
              {uploading ? 'Processing OCR...' : 'Upload PDF / Image'}
              <input
                type="file"
                accept=".pdf,.png,.jpg,.jpeg,.webp,.txt"
                onChange={handleFileUpload}
                disabled={uploading}
                className="hidden"
              />
            </label>
            <button
              onClick={handleGenerateSample}
              disabled={uploading}
              className="inline-flex items-center gap-1.5 rounded-xl border border-sky-300 bg-sky-50 px-3.5 py-2 text-xs font-semibold text-sky-800 hover:bg-sky-100 transition cursor-pointer disabled:opacity-50"
            >
              <Sparkles className="h-3.5 w-3.5" />
              Generate & OCR Sample PDF
            </button>
          </div>
        </div>
      </div>

      {loading ? (
        <SkeletonRows count={4} />
      ) : (
        <div className="grid lg:grid-cols-12 gap-6">
          {/* Document Vault List */}
          <div className="lg:col-span-5 space-y-3">
            <div className="flex items-center justify-between">
              <span className="text-xs font-bold uppercase tracking-wider text-slate-500">
                Stored Documents ({docs.length})
              </span>
              <select
                value={filterVehicle}
                onChange={(e) => setFilterVehicle(e.target.value)}
                className="rounded-lg border border-slate-200 bg-white px-2.5 py-1 text-xs text-slate-700"
              >
                <option value="">All Vehicles</option>
                {vehicles.map((v) => (
                  <option key={v.id} value={v.id}>
                    {v.nickname}
                  </option>
                ))}
              </select>
            </div>

            {docs.map((d) => {
              const active = selectedDoc?.id === d.id;
              return (
                <div
                  key={d.id}
                  onClick={() => {
                    setSelectedDoc(d);
                    syncEditForm(d);
                  }}
                  className={`rounded-2xl border p-4 transition cursor-pointer ${
                    active
                      ? 'border-sky-500 bg-sky-50/40 ring-2 ring-sky-500/15'
                      : 'border-slate-200 bg-white hover:border-slate-300'
                  }`}
                >
                  <div className="flex items-start justify-between gap-2">
                    <div className="min-w-0">
                      <div className="flex items-center gap-2">
                        <span className="rounded bg-slate-900 px-1.5 py-0.5 text-[10px] font-bold uppercase text-white">
                          {d.doc_type}
                        </span>
                        {d.is_synthetic && (
                          <span className="rounded bg-amber-50 border border-amber-200 px-1.5 py-0.5 text-[10px] font-semibold text-amber-800">
                            Synthetic Demo
                          </span>
                        )}
                      </div>
                      <div className="mt-1.5 truncate text-sm font-bold text-slate-900">{d.title}</div>
                      <div className="text-xs text-slate-500">{d.vehicle_label}</div>
                    </div>
                    <StatusBadge status={d.status} />
                  </div>
                  <div className="mt-3 flex items-center justify-between text-[11px] text-slate-500 border-t border-slate-100 pt-2">
                    <span className="font-mono">{d.policy_or_cert_number || 'Unnumbered'}</span>
                    <span>
                      {d.expiry_date
                        ? `Exp: ${d.expiry_date} (${
                            d.days_until_expiry !== null && d.days_until_expiry < 0
                              ? `${Math.abs(d.days_until_expiry)}d ago`
                              : `${d.days_until_expiry}d left`
                          })`
                        : 'No expiry'}
                    </span>
                  </div>
                </div>
              );
            })}
            {docs.length === 0 && (
              <div className="rounded-2xl border border-dashed border-slate-300 bg-white p-8 text-center text-sm text-slate-500">
                No documents yet. Upload a PDF/image or click <strong>Generate & OCR Sample PDF</strong>.
              </div>
            )}
          </div>

          {/* Right Split-View OCR Extraction Inspector & Editor */}
          <div className="lg:col-span-7">
            {selectedDoc ? (
              <div className="rounded-2xl border border-slate-200 bg-white p-6 space-y-5">
                <div className="flex flex-wrap items-start justify-between gap-3 border-b border-slate-100 pb-4">
                  <div>
                    <div className="flex items-center gap-2">
                      <FileText className="h-5 w-5 text-sky-600" />
                      <h2 className="text-lg font-bold text-slate-900">{selectedDoc.original_filename}</h2>
                    </div>
                    <div className="mt-1.5 flex flex-wrap items-center gap-2 text-xs">
                      <StatusBadge status={selectedDoc.status} />
                      <span className="rounded-full bg-slate-100 px-2.5 py-0.5 font-mono text-[11px] text-slate-700">
                        OCR Confidence: {Math.round(selectedDoc.ocr_confidence * 100)}%
                      </span>
                      <span className="text-slate-500 font-mono text-[11px]">{selectedDoc.extraction_engine}</span>
                      {selectedDoc.user_verified && (
                        <span className="inline-flex items-center gap-1 text-emerald-700 font-semibold">
                          <CheckCircle2 className="h-3.5 w-3.5" />
                          Verified
                        </span>
                      )}
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    <button
                      onClick={() => handleDownload(selectedDoc)}
                      className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:border-sky-500 cursor-pointer"
                    >
                      <Download className="h-3.5 w-3.5" />
                      Download File
                    </button>
                    <button
                      onClick={() => handleDelete(selectedDoc.id)}
                      className="rounded-lg border border-slate-200 p-1.5 text-slate-400 hover:border-red-300 hover:text-red-600 cursor-pointer"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>
                </div>

                {/* Editable Extracted Fields Form */}
                <form onSubmit={handleSaveFields} className="space-y-4">
                  <div className="text-xs font-bold uppercase tracking-wider text-slate-500">
                    Extracted Structured Fields (Editable)
                  </div>
                  <div className="grid sm:grid-cols-2 gap-3">
                    <div className="sm:col-span-2">
                      <label className="text-xs font-semibold text-slate-600">Document Title</label>
                      <input
                        value={editForm.title}
                        onChange={(e) => setEditForm({ ...editForm, title: e.target.value })}
                        className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                      />
                    </div>
                    <div>
                      <label className="text-xs font-semibold text-slate-600">Policy / Certificate Number</label>
                      <input
                        value={editForm.policy_or_cert_number}
                        onChange={(e) => setEditForm({ ...editForm, policy_or_cert_number: e.target.value })}
                        className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 font-mono text-sm"
                      />
                    </div>
                    <div>
                      <label className="text-xs font-semibold text-slate-600">Provider / Insurer / Center</label>
                      <input
                        value={editForm.provider_name}
                        onChange={(e) => setEditForm({ ...editForm, provider_name: e.target.value })}
                        className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                      />
                    </div>
                    <div>
                      <label className="text-xs font-semibold text-slate-600">Issue Date</label>
                      <input
                        type="date"
                        value={editForm.issue_date}
                        onChange={(e) => setEditForm({ ...editForm, issue_date: e.target.value })}
                        className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                      />
                    </div>
                    <div>
                      <label className="text-xs font-semibold text-slate-600">Expiry Date (Drives Reminders)</label>
                      <input
                        type="date"
                        value={editForm.expiry_date}
                        onChange={(e) => setEditForm({ ...editForm, expiry_date: e.target.value })}
                        className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm font-semibold"
                      />
                    </div>
                    <div className="sm:col-span-2">
                      <label className="text-xs font-semibold text-slate-600">Coverage / IDV / Invoice Amount</label>
                      <input
                        value={editForm.coverage_amount}
                        onChange={(e) => setEditForm({ ...editForm, coverage_amount: e.target.value })}
                        className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                      />
                    </div>
                  </div>

                  {/* Additional OCR Key-Value Chips */}
                  {Object.keys(selectedDoc.extracted_fields || {}).length > 0 && (
                    <div className="rounded-xl bg-slate-50 p-3 border border-slate-200">
                      <div className="text-[11px] font-bold uppercase text-slate-500 mb-2">
                        Additional OCR Metadata Detected
                      </div>
                      <div className="flex flex-wrap gap-2">
                        {Object.entries(selectedDoc.extracted_fields).map(([k, v]) => (
                          <span
                            key={k}
                            className="rounded-lg border border-slate-200 bg-white px-2.5 py-1 text-xs"
                          >
                            <span className="text-slate-500">{k.replace(/_/g, ' ')}:</span>{' '}
                            <strong className="font-mono text-slate-800">{String(v)}</strong>
                          </span>
                        ))}
                      </div>
                    </div>
                  )}

                  <div className="flex justify-end">
                    <button
                      type="submit"
                      disabled={saving}
                      className="inline-flex items-center gap-1.5 rounded-xl bg-sky-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-sky-700 transition cursor-pointer disabled:opacity-50"
                    >
                      <Save className="h-4 w-4" />
                      {saving ? 'Saving...' : 'Verify & Save Fields'}
                    </button>
                  </div>
                </form>

                {/* Raw OCR Output */}
                <div className="border-t border-slate-100 pt-4">
                  <div className="text-xs font-bold uppercase tracking-wider text-slate-500 mb-2">
                    Raw OCR Extracted Text
                  </div>
                  <pre className="max-h-44 overflow-y-auto rounded-xl bg-slate-950 p-3.5 text-[11px] leading-relaxed text-slate-200 whitespace-pre-wrap">
                    {selectedDoc.raw_ocr_text || 'No raw text extracted.'}
                  </pre>
                </div>
              </div>
            ) : (
              <div className="rounded-2xl border border-slate-200 bg-white p-10 text-center text-sm text-slate-500">
                Select a document on the left to inspect OCR extraction and edit fields.
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
