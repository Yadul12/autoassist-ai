import React, { useEffect, useState } from 'react';
import {
  AlertOctagon,
  ArrowUpRight,
  CheckCircle2,
  Clock,
  Headset,
  Send,
  Sparkles,
} from 'lucide-react';
import { api } from '../api';
import { SkeletonRows, StatusBadge } from '../components/ui';
import type { SupportTicket, VehicleSummary } from '../types';

interface Props {
  onToast: (msg: string) => void;
}

export default function SupportPage({ onToast }: Props) {
  const [tickets, setTickets] = useState<SupportTicket[]>([]);
  const [vehicles, setVehicles] = useState<VehicleSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);

  const [subject, setSubject] = useState('');
  const [description, setDescription] = useState('');
  const [vehicleId, setVehicleId] = useState('');
  const [autoEscalate, setAutoEscalate] = useState(false);

  const load = async () => {
    setLoading(true);
    try {
      const [t, v] = await Promise.all([api.listTickets(), api.listVehicles()]);
      setTickets(t);
      setVehicles(v);
      if (!vehicleId && v.length > 0) setVehicleId(v[0].id);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!subject.trim() || !description.trim()) return;
    setSubmitting(true);
    try {
      const created = await api.createTicket({
        subject,
        description,
        vehicle_id: vehicleId || null,
        auto_escalate: autoEscalate,
      });
      setSubject('');
      setDescription('');
      setAutoEscalate(false);
      onToast(`Ticket ${created.ticket_code} classified as ${created.category} (${created.priority})!`);
      await load();
    } catch (err: any) {
      onToast(err.message || 'Could not submit support query.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleEscalate = async (id: string) => {
    const updated = await api.escalateTicket(id);
    onToast(`Escalated ${updated.ticket_code} to ${updated.assigned_queue} (Simulated Queue).`);
    await load();
  };

  const handleResolve = async (id: string) => {
    const updated = await api.updateTicket(id, {
      status: 'resolved',
      resolution_notes: 'Resolved using AI-suggested automotive SOP and verified by owner.',
    });
    onToast(`Ticket ${updated.ticket_code} marked resolved!`);
    await load();
  };

  const fillQuickScenario = (subj: string, desc: string) => {
    setSubject(subj);
    setDescription(desc);
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold text-slate-900 flex items-center gap-2">
            <Headset className="h-6 w-6 text-sky-600" />
            Customer Support Intelligence & Simulated Queue
          </h1>
          <p className="text-sm text-slate-500">
            Automatic query classification, intent detection, P1–P4 SLA triage, AI suggested resolutions & human queue escalation
          </p>
        </div>
        <span className="rounded-full border border-amber-300 bg-amber-50 px-3 py-1 text-xs font-semibold text-amber-800">
          Simulated Human Support Queue • No Live Insurer/OEM Call Center Connected
        </span>
      </div>

      <div className="grid lg:grid-cols-12 gap-6">
        {/* Left AI Support Triage Composer */}
        <div className="lg:col-span-5 space-y-4">
          <form onSubmit={handleSubmit} className="rounded-2xl border border-slate-200 bg-white p-5 space-y-4">
            <div className="flex items-center gap-2">
              <Sparkles className="h-5 w-5 text-sky-600" />
              <h2 className="text-base font-bold text-slate-900">Submit Issue for AI Triage</h2>
            </div>

            <div>
              <label className="text-xs font-semibold text-slate-600">Related Vehicle</label>
              <select
                value={vehicleId}
                onChange={(e) => setVehicleId(e.target.value)}
                className="mt-1 w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm"
              >
                <option value="">General Account</option>
                {vehicles.map((v) => (
                  <option key={v.id} value={v.id}>
                    {v.nickname} ({v.registration_number})
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="text-xs font-semibold text-slate-600">Issue Subject</label>
              <input
                required
                value={subject}
                onChange={(e) => setSubject(e.target.value)}
                placeholder="e.g., Cashless accident claim surveyor delay"
                className="mt-1 w-full rounded-xl border border-slate-300 px-3.5 py-2 text-sm outline-none focus:border-sky-500"
              />
            </div>

            <div>
              <label className="text-xs font-semibold text-slate-600">Describe the Problem</label>
              <textarea
                required
                rows={4}
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                placeholder="Include warning lights, policy lapse duration, breakdown status, or paperwork question..."
                className="mt-1 w-full rounded-xl border border-slate-300 px-3.5 py-2 text-sm outline-none focus:border-sky-500"
              />
            </div>

            <label className="flex items-center gap-2 text-xs text-slate-700 cursor-pointer">
              <input
                type="checkbox"
                checked={autoEscalate}
                onChange={(e) => setAutoEscalate(e.target.checked)}
                className="rounded border-slate-300"
              />
              Immediately escalate to Simulated Human Specialist Queue
            </label>

            <button
              type="submit"
              disabled={submitting}
              className="w-full inline-flex items-center justify-center gap-2 rounded-xl bg-slate-900 px-4 py-2.5 text-sm font-semibold text-white hover:bg-sky-600 transition cursor-pointer disabled:opacity-50"
            >
              <Send className="h-4 w-4" />
              {submitting ? 'Classifying & Triaging...' : 'Run AI Triage & Create Ticket'}
            </button>

            <div className="border-t border-slate-100 pt-3">
              <div className="text-[11px] font-bold uppercase text-slate-400 mb-2">
                Try Quick Triage Scenarios
              </div>
              <div className="flex flex-wrap gap-1.5">
                <button
                  type="button"
                  onClick={() =>
                    fillQuickScenario(
                      'Red engine oil pressure light on highway — stranded',
                      'My automatic SUV just flashed a red oil pressure warning light on the expressway. Need urgent towing guidance and flatbed assistance.'
                    )
                  }
                  className="rounded-lg bg-red-50 border border-red-200 px-2.5 py-1 text-[11px] font-medium text-red-700 hover:bg-red-100 cursor-pointer"
                >
                  P1 Breakdown Emergency
                </button>
                <button
                  type="button"
                  onClick={() =>
                    fillQuickScenario(
                      'Minor bumper dent — cashless claim vs out of pocket',
                      'Someone scraped my rear bumper in parking. Repair quote is Rs 9,000 and I have 35% NCB. Should I file a claim?'
                    )
                  }
                  className="rounded-lg bg-amber-50 border border-amber-200 px-2.5 py-1 text-[11px] font-medium text-amber-800 hover:bg-amber-100 cursor-pointer"
                >
                  P2 Claim Advisory
                </button>
                <button
                  type="button"
                  onClick={() =>
                    fillQuickScenario(
                      'Hypothecation removal after loan closure',
                      'I received the bank NOC and Form 35 after paying off my auto loan. What steps update my RC?'
                    )
                  }
                  className="rounded-lg bg-sky-50 border border-sky-200 px-2.5 py-1 text-[11px] font-medium text-sky-800 hover:bg-sky-100 cursor-pointer"
                >
                  P3 RTO Paperwork
                </button>
              </div>
            </div>
          </form>
        </div>

        {/* Right Queue & Ticket Cards */}
        <div className="lg:col-span-7 space-y-4">
          {loading ? (
            <SkeletonRows count={3} />
          ) : (
            tickets.map((t) => (
              <div key={t.id} className="rounded-2xl border border-slate-200 bg-white p-5 space-y-3">
                <div className="flex flex-wrap items-start justify-between gap-2">
                  <div>
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-mono text-xs font-bold text-slate-800">{t.ticket_code}</span>
                      <StatusBadge status={t.priority} />
                      <StatusBadge status={t.status} />
                      <span className="rounded-md bg-slate-100 px-2 py-0.5 text-[11px] font-medium text-slate-700">
                        {t.category}
                      </span>
                    </div>
                    <h3 className="mt-2 text-base font-bold text-slate-900">{t.subject}</h3>
                    <p className="mt-1 text-xs text-slate-600">{t.description}</p>
                  </div>
                </div>

                {/* AI Triage Telemetry */}
                <div className="grid sm:grid-cols-3 gap-2 rounded-xl bg-slate-50 p-3 text-xs border border-slate-100">
                  <div>
                    <span className="text-slate-400 block text-[10px] uppercase font-bold">Detected Intent</span>
                    <span className="font-mono font-semibold text-slate-800">{t.intent}</span>
                  </div>
                  <div>
                    <span className="text-slate-400 block text-[10px] uppercase font-bold">Assigned Queue</span>
                    <span className="font-semibold text-slate-800">{t.assigned_queue}</span>
                  </div>
                  <div>
                    <span className="text-slate-400 block text-[10px] uppercase font-bold">Target SLA</span>
                    <span className="inline-flex items-center gap-1 font-mono font-semibold text-slate-800">
                      <Clock className="h-3 w-3 text-sky-600" />
                      {t.sla_target_hours}h response
                    </span>
                  </div>
                </div>

                {/* AI Suggested Resolution */}
                <div className="rounded-xl border border-sky-200 bg-sky-50/50 p-3.5 text-xs leading-relaxed text-slate-700">
                  <div className="font-bold text-sky-900 flex items-center gap-1.5 mb-1">
                    <Sparkles className="h-3.5 w-3.5 text-sky-600" />
                    AI Suggested Resolution
                  </div>
                  <p className="whitespace-pre-wrap">{t.ai_suggested_resolution}</p>
                </div>

                <div className="flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-3">
                  <span className="text-[11px] text-slate-500">
                    Vehicle: <strong className="text-slate-700">{t.vehicle_label}</strong>
                  </span>
                  <div className="flex items-center gap-2">
                    {t.status === 'triaged' && (
                      <button
                        onClick={() => handleEscalate(t.id)}
                        className="inline-flex items-center gap-1 rounded-lg border border-amber-300 bg-amber-50 px-3 py-1.5 text-xs font-semibold text-amber-800 hover:bg-amber-100 cursor-pointer"
                      >
                        <AlertOctagon className="h-3.5 w-3.5" />
                        Escalate to Sim Queue
                        <ArrowUpRight className="h-3.5 w-3.5" />
                      </button>
                    )}
                    {t.status !== 'resolved' && (
                      <button
                        onClick={() => handleResolve(t.id)}
                        className="inline-flex items-center gap-1 rounded-lg bg-emerald-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-emerald-700 cursor-pointer"
                      >
                        <CheckCircle2 className="h-3.5 w-3.5" />
                        Mark Resolved
                      </button>
                    )}
                  </div>
                </div>
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  );
}
