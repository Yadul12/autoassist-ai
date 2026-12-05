import React, { useEffect, useState } from 'react';
import {
  Car,
  FileText,
  Gauge,
  Plus,
  Sparkles,
  Trash2,
  Wrench,
  X,
} from 'lucide-react';
import { api } from '../api';
import { ComplianceGauge, LicensePlate, SkeletonRows, StatusBadge } from '../components/ui';
import type { VehicleSummary } from '../types';

interface Props {
  initialVehicleId?: string;
  onNavigate: (tab: string, ctx?: any) => void;
  onToast: (msg: string) => void;
}

export default function VehiclesPage({ initialVehicleId, onNavigate, onToast }: Props) {
  const [vehicles, setVehicles] = useState<VehicleSummary[]>([]);
  const [selectedId, setSelectedId] = useState<string>(initialVehicleId || '');
  const [detail, setDetail] = useState<any | null>(null);
  const [loading, setLoading] = useState(true);
  const [showAddCar, setShowAddCar] = useState(false);
  const [showAddMaint, setShowAddMaint] = useState(false);

  const [carForm, setCarForm] = useState({
    nickname: '',
    make: 'Toyota',
    model: 'Hyryder',
    variant: 'Strong Hybrid V',
    year: 2024,
    fuel_type: 'Hybrid',
    transmission: 'e-CVT Automatic',
    registration_number: 'KA 02 ZT 8810',
    vin_masked: 'MBJTY2024HY***810',
    odometer_km: 12400,
    primary_driver: 'Self',
    usage_pattern: 'mixed',
    color_hex: '#0EA5E9',
  });

  const [maintForm, setMaintForm] = useState({
    service_date: new Date().toISOString().slice(0, 10),
    service_type: '10,000 km Periodic Service',
    workshop_name: 'Authorized OEM Service Center',
    odometer_km: 15000,
    cost_inr: 7500,
    notes: 'Synthetic oil change, filters, brake inspection, alignment & balancing.',
    next_service_km: 25000,
  });

  const loadVehicles = async (selectId?: string) => {
    setLoading(true);
    try {
      const list = await api.listVehicles();
      setVehicles(list);
      const targetId = selectId || selectedId || list[0]?.id || '';
      setSelectedId(targetId);
      if (targetId) {
        const d = await api.getVehicleDetail(targetId);
        setDetail(d);
      } else {
        setDetail(null);
      }
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadVehicles(initialVehicleId);
  }, []);

  const selectVehicle = async (id: string) => {
    setSelectedId(id);
    const d = await api.getVehicleDetail(id);
    setDetail(d);
  };

  const handleAddVehicle = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const created = await api.createVehicle({
        ...carForm,
        nickname: carForm.nickname.trim() || `${carForm.make} ${carForm.model}`,
      });
      setShowAddCar(false);
      onToast(`Added ${created.nickname} to your garage!`);
      await loadVehicles(created.id);
    } catch (err: any) {
      onToast(err.message || 'Could not add vehicle.');
    }
  };

  const handleDeleteVehicle = async (id: string) => {
    await api.deleteVehicle(id);
    onToast('Vehicle removed from garage.');
    setSelectedId('');
    await loadVehicles();
  };

  const handleAddMaintenance = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedId) return;
    try {
      await api.addMaintenance(selectedId, maintForm);
      setShowAddMaint(false);
      onToast('Maintenance service record logged!');
      await loadVehicles(selectedId);
    } catch (err: any) {
      onToast(err.message || 'Could not add maintenance record.');
    }
  };

  if (loading) return <SkeletonRows count={4} />;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold text-slate-900">Vehicle Garage & Profiles</h1>
          <p className="text-sm text-slate-500">
            Manage multiple vehicles, registration records, compliance health, and maintenance history
          </p>
        </div>
        <button
          onClick={() => setShowAddCar(true)}
          className="inline-flex items-center gap-2 rounded-xl bg-slate-900 px-4 py-2.5 text-sm font-semibold text-white hover:bg-sky-600 transition cursor-pointer"
        >
          <Plus className="h-4 w-4" />
          Add Vehicle
        </button>
      </div>

      <div className="grid lg:grid-cols-12 gap-6">
        {/* Vehicle List Column */}
        <div className="lg:col-span-4 space-y-3">
          {vehicles.map((v) => {
            const active = v.id === selectedId;
            return (
              <div
                key={v.id}
                onClick={() => selectVehicle(v.id)}
                className={`rounded-2xl border p-4 transition cursor-pointer ${
                  active
                    ? 'border-sky-500 bg-sky-50/50 ring-2 ring-sky-500/15'
                    : 'border-slate-200 bg-white hover:border-slate-300'
                }`}
              >
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <div className="flex items-center gap-2">
                      <span className="h-2.5 w-2.5 rounded-full" style={{ backgroundColor: v.color_hex }} />
                      <h3 className="text-sm font-bold text-slate-900">{v.nickname}</h3>
                    </div>
                    <p className="mt-0.5 text-xs text-slate-500">
                      {v.year} {v.make} {v.model} {v.variant}
                    </p>
                    <div className="mt-2 flex items-center gap-2">
                      <LicensePlate reg={v.registration_number} />
                      <span className="text-xs text-slate-500">{v.fuel_type}</span>
                    </div>
                  </div>
                  <ComplianceGauge score={v.compliance_score} size={56} />
                </div>
                <div className="mt-3 flex items-center justify-between border-t border-slate-100 pt-2.5 text-[11px] text-slate-500">
                  <span>{v.odometer_km.toLocaleString()} km</span>
                  <span>{v.documents_count} docs • {v.pending_reminders_count} tasks</span>
                </div>
              </div>
            );
          })}
          {vehicles.length === 0 && (
            <div className="rounded-2xl border border-dashed border-slate-300 bg-white p-8 text-center text-sm text-slate-500">
              No vehicles added yet. Click <strong>Add Vehicle</strong> to set up your garage.
            </div>
          )}
        </div>

        {/* Selected Vehicle Profile Dashboard */}
        <div className="lg:col-span-8">
          {detail ? (
            <div className="space-y-5">
              {/* Specs Card */}
              <div className="rounded-2xl border border-slate-200 bg-white p-6">
                <div className="flex flex-wrap items-start justify-between gap-4">
                  <div>
                    <div className="flex items-center gap-2.5">
                      <Car className="h-5 w-5 text-sky-600" />
                      <h2 className="text-xl font-extrabold text-slate-900">{detail.vehicle.nickname}</h2>
                      <LicensePlate reg={detail.vehicle.registration_number} />
                    </div>
                    <p className="mt-1 text-sm text-slate-600">
                      {detail.vehicle.year} {detail.vehicle.make} {detail.vehicle.model} {detail.vehicle.variant}
                    </p>
                  </div>
                  <div className="flex items-center gap-2">
                    <button
                      onClick={() =>
                        onNavigate('copilot', {
                          vehicleId: detail.vehicle.id,
                          prompt: `Give me a complete compliance and maintenance health check for my ${detail.vehicle.nickname}.`,
                        })
                      }
                      className="inline-flex items-center gap-1.5 rounded-xl bg-sky-600 px-3.5 py-2 text-xs font-semibold text-white hover:bg-sky-700 cursor-pointer"
                    >
                      <Sparkles className="h-3.5 w-3.5" />
                      Ask AI About Car
                    </button>
                    <button
                      onClick={() => handleDeleteVehicle(detail.vehicle.id)}
                      title="Delete Vehicle"
                      className="rounded-xl border border-slate-200 p-2 text-slate-400 hover:border-red-300 hover:text-red-600 cursor-pointer"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>
                </div>

                <div className="mt-5 grid grid-cols-2 sm:grid-cols-4 gap-3">
                  <div className="rounded-xl bg-slate-50 p-3">
                    <div className="text-[11px] font-semibold text-slate-500">Odometer</div>
                    <div className="mt-1 font-mono text-sm font-bold text-slate-900 flex items-center gap-1">
                      <Gauge className="h-3.5 w-3.5 text-sky-600" />
                      {detail.vehicle.odometer_km.toLocaleString()} km
                    </div>
                  </div>
                  <div className="rounded-xl bg-slate-50 p-3">
                    <div className="text-[11px] font-semibold text-slate-500">Powertrain</div>
                    <div className="mt-1 text-sm font-bold text-slate-900">
                      {detail.vehicle.fuel_type} • {detail.vehicle.transmission}
                    </div>
                  </div>
                  <div className="rounded-xl bg-slate-50 p-3">
                    <div className="text-[11px] font-semibold text-slate-500">Primary Driver</div>
                    <div className="mt-1 text-sm font-bold text-slate-900">{detail.vehicle.primary_driver}</div>
                  </div>
                  <div className="rounded-xl bg-slate-50 p-3">
                    <div className="text-[11px] font-semibold text-slate-500">VIN / Chassis (Masked)</div>
                    <div className="mt-1 font-mono text-xs font-bold text-slate-800">
                      {detail.vehicle.vin_masked || 'Not recorded'}
                    </div>
                  </div>
                </div>

                {/* Document Compliance Matrix */}
                <div className="mt-5 border-t border-slate-100 pt-4">
                  <div className="flex items-center justify-between mb-3">
                    <h3 className="text-sm font-bold text-slate-900 flex items-center gap-1.5">
                      <FileText className="h-4 w-4 text-sky-600" />
                      Document Status Matrix
                    </h3>
                    <button
                      onClick={() => onNavigate('documents', { vehicleId: detail.vehicle.id })}
                      className="text-xs font-semibold text-sky-600 hover:underline cursor-pointer"
                    >
                      Open Document Vault →
                    </button>
                  </div>
                  <div className="grid sm:grid-cols-3 gap-3">
                    <div className="rounded-xl border border-slate-200 p-3 flex items-center justify-between">
                      <span className="text-xs font-semibold text-slate-700">Motor Insurance</span>
                      <StatusBadge status={detail.vehicle.insurance_status} />
                    </div>
                    <div className="rounded-xl border border-slate-200 p-3 flex items-center justify-between">
                      <span className="text-xs font-semibold text-slate-700">PUC Emission</span>
                      <StatusBadge status={detail.vehicle.puc_status} />
                    </div>
                    <div className="rounded-xl border border-slate-200 p-3 flex items-center justify-between">
                      <span className="text-xs font-semibold text-slate-700">RC Certificate</span>
                      <StatusBadge status={detail.vehicle.rc_status} />
                    </div>
                  </div>
                </div>
              </div>

              {/* Maintenance History */}
              <div className="rounded-2xl border border-slate-200 bg-white p-6">
                <div className="flex items-center justify-between mb-4">
                  <h3 className="text-base font-bold text-slate-900 flex items-center gap-2">
                    <Wrench className="h-4 w-4 text-sky-600" />
                    Maintenance & Service History
                  </h3>
                  <button
                    onClick={() => {
                      setMaintForm((f) => ({
                        ...f,
                        odometer_km: detail.vehicle.odometer_km + 500,
                        next_service_km: detail.vehicle.odometer_km + 10000,
                      }));
                      setShowAddMaint(true);
                    }}
                    className="inline-flex items-center gap-1 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 hover:border-sky-500 hover:text-sky-700 cursor-pointer"
                  >
                    <Plus className="h-3.5 w-3.5" />
                    Log Service
                  </button>
                </div>

                <div className="space-y-3">
                  {detail.maintenance_records.map((m: any) => (
                    <div key={m.id} className="rounded-xl border border-slate-200 p-4 bg-slate-50/60">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <div className="text-sm font-bold text-slate-900">{m.service_type}</div>
                        <div className="font-mono text-xs font-bold text-emerald-700">
                          ₹{Number(m.cost_inr).toLocaleString()}
                        </div>
                      </div>
                      <div className="mt-1 flex flex-wrap gap-3 text-xs text-slate-500">
                        <span>Date: {m.service_date}</span>
                        <span>Odometer: {m.odometer_km.toLocaleString()} km</span>
                        {m.workshop_name && <span>Workshop: {m.workshop_name}</span>}
                        {m.next_service_km && (
                          <span className="text-sky-700 font-medium">
                            Next due: {m.next_service_km.toLocaleString()} km
                          </span>
                        )}
                      </div>
                      {m.notes && <p className="mt-2 text-xs text-slate-600">{m.notes}</p>}
                    </div>
                  ))}
                  {detail.maintenance_records.length === 0 && (
                    <p className="text-xs text-slate-500">No service records logged yet.</p>
                  )}
                </div>
              </div>
            </div>
          ) : (
            <div className="rounded-2xl border border-slate-200 bg-white p-10 text-center text-sm text-slate-500">
              Select a vehicle to view its detailed profile dashboard.
            </div>
          )}
        </div>
      </div>

      {/* Add Vehicle Modal */}
      {showAddCar && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/60 p-4">
          <form onSubmit={handleAddVehicle} className="w-full max-w-lg rounded-2xl bg-white p-6 shadow-2xl space-y-4">
            <div className="flex items-center justify-between">
              <h3 className="text-lg font-bold text-slate-900">Add New Vehicle</h3>
              <button type="button" onClick={() => setShowAddCar(false)} className="text-slate-400 hover:text-slate-700 cursor-pointer">
                <X className="h-5 w-5" />
              </button>
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div className="col-span-2">
                <label className="text-xs font-semibold text-slate-600">Nickname</label>
                <input
                  required
                  placeholder="e.g., Weekend Hyryder"
                  value={carForm.nickname}
                  onChange={(e) => setCarForm({ ...carForm, nickname: e.target.value })}
                  className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="text-xs font-semibold text-slate-600">Make</label>
                <input required value={carForm.make} onChange={(e) => setCarForm({ ...carForm, make: e.target.value })} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
              </div>
              <div>
                <label className="text-xs font-semibold text-slate-600">Model</label>
                <input required value={carForm.model} onChange={(e) => setCarForm({ ...carForm, model: e.target.value })} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
              </div>
              <div>
                <label className="text-xs font-semibold text-slate-600">Year</label>
                <input type="number" required value={carForm.year} onChange={(e) => setCarForm({ ...carForm, year: Number(e.target.value) })} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
              </div>
              <div>
                <label className="text-xs font-semibold text-slate-600">Fuel Type</label>
                <select value={carForm.fuel_type} onChange={(e) => setCarForm({ ...carForm, fuel_type: e.target.value })} className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm">
                  <option>Petrol</option>
                  <option>Diesel</option>
                  <option>Electric</option>
                  <option>Hybrid</option>
                  <option>CNG</option>
                </select>
              </div>
              <div>
                <label className="text-xs font-semibold text-slate-600">Registration Number</label>
                <input required value={carForm.registration_number} onChange={(e) => setCarForm({ ...carForm, registration_number: e.target.value })} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 font-mono text-sm uppercase" />
              </div>
              <div>
                <label className="text-xs font-semibold text-slate-600">Odometer (km)</label>
                <input type="number" value={carForm.odometer_km} onChange={(e) => setCarForm({ ...carForm, odometer_km: Number(e.target.value) })} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
              </div>
            </div>
            <div className="flex justify-end gap-2 pt-2">
              <button type="button" onClick={() => setShowAddCar(false)} className="rounded-xl px-4 py-2 text-sm text-slate-600 hover:bg-slate-100 cursor-pointer">
                Cancel
              </button>
              <button type="submit" className="rounded-xl bg-slate-900 px-5 py-2 text-sm font-semibold text-white hover:bg-sky-600 cursor-pointer">
                Save Vehicle
              </button>
            </div>
          </form>
        </div>
      )}

      {/* Add Maintenance Modal */}
      {showAddMaint && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/60 p-4">
          <form onSubmit={handleAddMaintenance} className="w-full max-w-lg rounded-2xl bg-white p-6 shadow-2xl space-y-4">
            <div className="flex items-center justify-between">
              <h3 className="text-lg font-bold text-slate-900">Log Maintenance Record</h3>
              <button type="button" onClick={() => setShowAddMaint(false)} className="text-slate-400 hover:text-slate-700 cursor-pointer">
                <X className="h-5 w-5" />
              </button>
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div className="col-span-2">
                <label className="text-xs font-semibold text-slate-600">Service Type</label>
                <input required value={maintForm.service_type} onChange={(e) => setMaintForm({ ...maintForm, service_type: e.target.value })} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
              </div>
              <div>
                <label className="text-xs font-semibold text-slate-600">Service Date</label>
                <input type="date" required value={maintForm.service_date} onChange={(e) => setMaintForm({ ...maintForm, service_date: e.target.value })} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
              </div>
              <div>
                <label className="text-xs font-semibold text-slate-600">Total Cost (INR)</label>
                <input type="number" value={maintForm.cost_inr} onChange={(e) => setMaintForm({ ...maintForm, cost_inr: Number(e.target.value) })} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
              </div>
              <div>
                <label className="text-xs font-semibold text-slate-600">Odometer (km)</label>
                <input type="number" value={maintForm.odometer_km} onChange={(e) => setMaintForm({ ...maintForm, odometer_km: Number(e.target.value) })} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
              </div>
              <div>
                <label className="text-xs font-semibold text-slate-600">Next Service (km)</label>
                <input type="number" value={maintForm.next_service_km} onChange={(e) => setMaintForm({ ...maintForm, next_service_km: Number(e.target.value) })} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
              </div>
              <div className="col-span-2">
                <label className="text-xs font-semibold text-slate-600">Workshop Name</label>
                <input value={maintForm.workshop_name} onChange={(e) => setMaintForm({ ...maintForm, workshop_name: e.target.value })} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
              </div>
              <div className="col-span-2">
                <label className="text-xs font-semibold text-slate-600">Notes</label>
                <textarea rows={2} value={maintForm.notes} onChange={(e) => setMaintForm({ ...maintForm, notes: e.target.value })} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
              </div>
            </div>
            <div className="flex justify-end gap-2 pt-2">
              <button type="button" onClick={() => setShowAddMaint(false)} className="rounded-xl px-4 py-2 text-sm text-slate-600 hover:bg-slate-100 cursor-pointer">
                Cancel
              </button>
              <button type="submit" className="rounded-xl bg-sky-600 px-5 py-2 text-sm font-semibold text-white hover:bg-sky-700 cursor-pointer">
                Save Record
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
