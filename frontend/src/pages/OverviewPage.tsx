import React, { useEffect, useState } from 'react';
import {
  AlertTriangle,
  ArrowRight,
  Bell,
  Car,
  CheckCircle2,
  FileText,
  MessageSquareText,
  Sparkles,
  Wrench,
} from 'lucide-react';
import { api } from '../api';
import { ComplianceGauge, LicensePlate, SkeletonRows, StatusBadge } from '../components/ui';
import type { ReminderItem, User, VehicleDocument, VehicleInsightCard, VehicleSummary } from '../types';

interface Props {
  user: User;
  onNavigate: (tab: string, context?: any) => void;
  onToast: (msg: string) => void;
}

export default function OverviewPage({ user, onNavigate, onToast }: Props) {
  const [vehicles, setVehicles] = useState<VehicleSummary[]>([]);
  const [insights, setInsights] = useState<VehicleInsightCard[]>([]);
  const [reminders, setReminders] = useState<ReminderItem[]>([]);
  const [docs, setDocs] = useState<VehicleDocument[]>([]);
  const [loading, setLoading] = useState(true);
  const [quickPrompt, setQuickPrompt] = useState('');

  const load = async () => {
    setLoading(true);
    try {
      const [v, ins, rems, d] = await Promise.all([
        api.listVehicles(),
        api.getAllInsights(),
        api.listReminders('pending'),
        api.listDocuments(),
      ]);
      setVehicles(v);
      setInsights(ins);
      setReminders(rems);
      setDocs(d);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const avgCompliance = vehicles.length
    ? Math.round(vehicles.reduce((s, v) => s + v.compliance_score, 0) / vehicles.length)
    : 100;

  const urgentDocs = docs.filter((d) => ['expired', 'critical', 'expiring_soon'].includes(d.status));

  const handleInsightAction = async (card: VehicleInsightCard) => {
    if (card.action_type === 'ask_copilot') {
      onNavigate('copilot', {
        prompt: card.action_payload?.prompt,
        vehicleId: card.vehicle_id,
      });
    } else if (card.action_type === 'open_documents') {
      onNavigate('documents', { vehicleId: card.vehicle_id });
    } else if (card.action_type === 'create_reminder') {
      try {
        await api.createReminder(card.action_payload);
        onToast('Smart reminder created from AI insight!');
        load();
      } catch (e: any) {
        onToast(e.message || 'Failed to create reminder.');
      }
    } else {
      onNavigate('vehicles', { vehicleId: card.vehicle_id });
    }
  };

  const handleCompleteReminder = async (id: string) => {
    await api.updateReminder(id, { status: 'completed' });
    onToast('Reminder marked completed!');
    load();
  };

  const submitQuickAsk = (e: React.FormEvent) => {
    e.preventDefault();
    if (!quickPrompt.trim()) return;
    onNavigate('copilot', { prompt: quickPrompt.trim(), vehicleId: vehicles[0]?.id });
  };

  if (loading) {
    return (
      <div className="space-y-6">
        <div className="h-36 animate-pulse rounded-2xl bg-slate-200/70" />
        <SkeletonRows count={4} />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Hero Ownership Command Banner */}
      <div className="relative overflow-hidden rounded-2xl bg-gradient-to-br from-slate-950 via-slate-900 to-sky-950 p-6 lg:p-8 text-white shadow-lg">
        <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-6">
          <div className="max-w-2xl">
            <div className="inline-flex items-center gap-2 rounded-full border border-sky-400/30 bg-sky-500/15 px-3 py-1 text-xs font-semibold text-sky-300">
              <Sparkles className="h-3.5 w-3.5" />
              {user.persona.replace(/_/g, ' ').replace(/\b\w/g, (l) => l.toUpperCase())} • {user.city}
            </div>
            <h1 className="mt-3 text-2xl lg:text-3xl font-extrabold tracking-tight">
              Good day, {user.full_name.split(' ')[0]}. Your garage is synced.
            </h1>
            <p className="mt-1.5 text-sm text-slate-300">
              {urgentDocs.length > 0
                ? `${urgentDocs.length} vehicle document${urgentDocs.length > 1 ? 's require' : ' requires'} renewal attention across your ${vehicles.length} vehicle${vehicles.length !== 1 ? 's' : ''}.`
                : `All tracked documents across your ${vehicles.length} vehicle${vehicles.length !== 1 ? 's' : ''} are in good standing.`}
            </p>

            {/* Quick Ask Copilot Input */}
            <form onSubmit={submitQuickAsk} className="mt-5 flex max-w-xl gap-2">
              <input
                value={quickPrompt}
                onChange={(e) => setQuickPrompt(e.target.value)}
                placeholder="Ask AutoAssist Copilot anything (e.g., 'What expires next on my Creta?')"
                className="flex-1 rounded-xl border border-slate-700 bg-slate-900/90 px-4 py-2.5 text-sm text-white placeholder-slate-400 outline-none focus:border-sky-400"
              />
              <button
                type="submit"
                className="inline-flex items-center gap-1.5 rounded-xl bg-sky-500 px-4 py-2.5 text-sm font-semibold text-white hover:bg-sky-400 transition cursor-pointer"
              >
                Ask AI
                <ArrowRight className="h-4 w-4" />
              </button>
            </form>
          </div>

          <div className="flex items-center gap-5 rounded-2xl border border-slate-800 bg-slate-900/75 px-6 py-4 backdrop-blur-xs">
            <div className="bg-white rounded-full p-1">
              <ComplianceGauge score={avgCompliance} size={86} />
            </div>
            <div>
              <div className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                Fleet Compliance
              </div>
              <div className="mt-1 text-xl font-extrabold text-white">
                {avgCompliance >= 80 ? 'Strong' : avgCompliance >= 60 ? 'Needs Attention' : 'Action Urgent'}
              </div>
              <div className="mt-1 text-xs text-slate-400">
                {vehicles.length} vehicles • {docs.length} OCR docs
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* KPI Strip */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <div
          onClick={() => onNavigate('vehicles')}
          className="rounded-xl border border-slate-200 bg-white p-4 hover:border-sky-300 transition cursor-pointer"
        >
          <div className="flex items-center justify-between text-slate-500">
            <span className="text-xs font-semibold uppercase tracking-wider">Active Vehicles</span>
            <Car className="h-4 w-4 text-sky-600" />
          </div>
          <div className="mt-2 text-2xl font-extrabold text-slate-900">{vehicles.length}</div>
          <div className="mt-1 text-xs text-slate-500">Multi-car health synced</div>
        </div>

        <div
          onClick={() => onNavigate('documents')}
          className="rounded-xl border border-slate-200 bg-white p-4 hover:border-sky-300 transition cursor-pointer"
        >
          <div className="flex items-center justify-between text-slate-500">
            <span className="text-xs font-semibold uppercase tracking-wider">Expiring / Lapsed</span>
            <FileText className="h-4 w-4 text-amber-600" />
          </div>
          <div className="mt-2 text-2xl font-extrabold text-slate-900">{urgentDocs.length}</div>
          <div className="mt-1 text-xs text-slate-500">Out of {docs.length} tracked documents</div>
        </div>

        <div
          onClick={() => onNavigate('reminders')}
          className="rounded-xl border border-slate-200 bg-white p-4 hover:border-sky-300 transition cursor-pointer"
        >
          <div className="flex items-center justify-between text-slate-500">
            <span className="text-xs font-semibold uppercase tracking-wider">Pending Tasks</span>
            <Bell className="h-4 w-4 text-indigo-600" />
          </div>
          <div className="mt-2 text-2xl font-extrabold text-slate-900">{reminders.length}</div>
          <div className="mt-1 text-xs text-slate-500">
            {reminders.filter((r) => r.priority === 'critical').length} critical priority
          </div>
        </div>

        <div
          onClick={() => onNavigate('copilot')}
          className="rounded-xl border border-slate-200 bg-white p-4 hover:border-sky-300 transition cursor-pointer"
        >
          <div className="flex items-center justify-between text-slate-500">
            <span className="text-xs font-semibold uppercase tracking-wider">AI Insights Ready</span>
            <MessageSquareText className="h-4 w-4 text-emerald-600" />
          </div>
          <div className="mt-2 text-2xl font-extrabold text-slate-900">{insights.length}</div>
          <div className="mt-1 text-xs text-slate-500">Grounded in your garage</div>
        </div>
      </div>

      {/* Main Two-Column Grid */}
      <div className="grid lg:grid-cols-12 gap-6">
        {/* AI-Generated Insight Cards */}
        <div className="lg:col-span-7 space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-lg font-bold text-slate-900 flex items-center gap-2">
                <Sparkles className="h-5 w-5 text-sky-600" />
                AI-Generated Vehicle Insights
              </h2>
              <p className="text-xs text-slate-500">
                Proactive recommendations synthesized from OCR expiry dates, odometer logs & vehicle age
              </p>
            </div>
            <button
              onClick={() => onNavigate('copilot')}
              className="text-xs font-semibold text-sky-600 hover:text-sky-700 cursor-pointer"
            >
              Open Copilot →
            </button>
          </div>

          <div className="space-y-3">
            {insights.length === 0 ? (
              <div className="rounded-xl border border-slate-200 bg-white p-6 text-center text-sm text-slate-500">
                Add a vehicle and upload Insurance or PUC documents to unlock personalized AI insight cards.
              </div>
            ) : (
              insights.map((card) => {
                const borderAccent =
                  card.severity === 'critical'
                    ? 'border-l-red-500'
                    : card.severity === 'warning'
                      ? 'border-l-amber-500'
                      : card.severity === 'positive'
                        ? 'border-l-emerald-500'
                        : 'border-l-sky-500';
                return (
                  <div
                    key={card.id}
                    className={`rounded-xl border border-slate-200 border-l-4 ${borderAccent} bg-white p-4 shadow-2xs transition hover:shadow-sm`}
                  >
                    <div className="flex items-start justify-between gap-3">
                      <div>
                        <div className="flex items-center gap-2 text-xs font-semibold text-slate-500">
                          <span>{card.category}</span>
                          <span>•</span>
                          <span className="text-slate-700">{card.vehicle_name}</span>
                        </div>
                        <h3 className="mt-1 text-sm font-bold text-slate-900">{card.title}</h3>
                        <p className="mt-1 text-xs leading-relaxed text-slate-600">{card.summary}</p>
                      </div>
                      {card.severity === 'critical' && (
                        <AlertTriangle className="h-5 w-5 shrink-0 text-red-500" />
                      )}
                    </div>
                    <div className="mt-3 flex justify-end">
                      <button
                        onClick={() => handleInsightAction(card)}
                        className="inline-flex items-center gap-1.5 rounded-lg bg-slate-900 px-3 py-1.5 text-xs font-semibold text-white hover:bg-sky-600 transition cursor-pointer"
                      >
                        {card.recommended_action}
                        <ArrowRight className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  </div>
                );
              })
            )}
          </div>
        </div>

        {/* Right Column: Garage Snapshot + Upcoming Action Queue */}
        <div className="lg:col-span-5 space-y-6">
          {/* Garage Cards */}
          <div className="rounded-2xl border border-slate-200 bg-white p-5">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-base font-bold text-slate-900">Your Garage</h2>
              <button
                onClick={() => onNavigate('vehicles')}
                className="text-xs font-semibold text-sky-600 hover:text-sky-700 cursor-pointer"
              >
                Manage All →
              </button>
            </div>
            <div className="space-y-3">
              {vehicles.map((v) => (
                <div
                  key={v.id}
                  onClick={() => onNavigate('vehicles', { vehicleId: v.id })}
                  className="flex items-center justify-between gap-3 rounded-xl border border-slate-200 p-3.5 hover:border-sky-300 hover:bg-sky-50/30 transition cursor-pointer"
                >
                  <div className="min-w-0">
                    <div className="flex items-center gap-2">
                      <span
                        className="h-2.5 w-2.5 rounded-full shrink-0"
                        style={{ backgroundColor: v.color_hex }}
                      />
                      <span className="truncate text-sm font-bold text-slate-900">{v.nickname}</span>
                    </div>
                    <div className="mt-1 flex flex-wrap items-center gap-2">
                      <LicensePlate reg={v.registration_number} />
                      <span className="text-xs text-slate-500">{v.odometer_km.toLocaleString()} km</span>
                    </div>
                    <div className="mt-2 flex flex-wrap gap-1.5">
                      <span className="text-[11px] text-slate-500">Ins:</span>
                      <StatusBadge status={v.insurance_status} />
                      <span className="text-[11px] text-slate-500 ml-1">PUC:</span>
                      <StatusBadge status={v.puc_status} />
                    </div>
                  </div>
                  <ComplianceGauge score={v.compliance_score} size={58} />
                </div>
              ))}
            </div>
          </div>

          {/* Upcoming Renewal & Maintenance Tasks */}
          <div className="rounded-2xl border border-slate-200 bg-white p-5">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-base font-bold text-slate-900 flex items-center gap-2">
                <Wrench className="h-4 w-4 text-sky-600" />
                Next Up — Smart Reminders
              </h2>
              <button
                onClick={() => onNavigate('reminders')}
                className="text-xs font-semibold text-sky-600 hover:text-sky-700 cursor-pointer"
              >
                View All →
              </button>
            </div>
            <div className="space-y-2.5">
              {reminders.slice(0, 4).map((r) => (
                <div
                  key={r.id}
                  className="flex items-start justify-between gap-3 rounded-xl border border-slate-100 bg-slate-50/80 p-3"
                >
                  <div className="min-w-0">
                    <div className="text-xs font-bold text-slate-900">{r.title}</div>
                    <div className="mt-1 flex items-center gap-2 text-[11px] text-slate-500">
                      <StatusBadge status={r.priority} />
                      <span className="font-mono">Due {r.due_date}</span>
                    </div>
                  </div>
                  <button
                    onClick={() => handleCompleteReminder(r.id)}
                    title="Mark Completed"
                    className="rounded-lg border border-slate-200 bg-white p-1.5 text-slate-500 hover:border-emerald-500 hover:text-emerald-600 transition cursor-pointer"
                  >
                    <CheckCircle2 className="h-4 w-4" />
                  </button>
                </div>
              ))}
              {reminders.length === 0 && (
                <p className="text-xs text-slate-500">All reminders completed! Nice work.</p>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
