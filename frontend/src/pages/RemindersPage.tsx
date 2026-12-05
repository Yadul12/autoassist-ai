import React, { useEffect, useState } from 'react';
import {
  Bell,
  Calendar,
  CheckCircle2,
  Clock,
  Plus,
  RotateCcw,
  Sparkles,
  Trash2,
  X,
} from 'lucide-react';
import { api } from '../api';
import { SkeletonRows, StatusBadge } from '../components/ui';
import type { ReminderItem, VehicleSummary } from '../types';

interface Props {
  onToast: (msg: string) => void;
}

export default function RemindersPage({ onToast }: Props) {
  const [reminders, setReminders] = useState<ReminderItem[]>([]);
  const [vehicles, setVehicles] = useState<VehicleSummary[]>([]);
  const [tab, setTab] = useState<'pending' | 'completed' | 'snoozed' | 'all'>('pending');
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [showModal, setShowModal] = useState(false);
  const [form, setForm] = useState({
    vehicle_id: '',
    title: '',
    description: '',
    category: 'custom',
    due_date: new Date(Date.now() + 7 * 86400000).toISOString().slice(0, 10),
    recurrence: 'once',
    priority: 'medium',
  });

  const load = async () => {
    setLoading(true);
    try {
      const [rems, vList] = await Promise.all([api.listReminders('all'), api.listVehicles()]);
      setReminders(rems);
      setVehicles(vList);
      if (!form.vehicle_id && vList.length > 0) {
        setForm((f) => ({ ...f, vehicle_id: vList[0].id }));
      }
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const filtered = tab === 'all' ? reminders : reminders.filter((r) => r.status === tab);

  const handleGenerateAi = async () => {
    setGenerating(true);
    try {
      const res = await api.generateAiReminders();
      onToast(
        res.created_count > 0
          ? `AI generated ${res.created_count} new personalized reminder(s)!`
          : 'All smart AI reminders for your current documents & schedules are already active.'
      );
      await load();
    } finally {
      setGenerating(false);
    }
  };

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.createReminder({
        ...form,
        vehicle_id: form.vehicle_id || null,
      });
      setShowModal(false);
      setForm({ ...form, title: '', description: '' });
      onToast('Custom reminder created!');
      await load();
    } catch (err: any) {
      onToast(err.message || 'Failed to create reminder.');
    }
  };

  const handleStatusChange = async (id: string, status: 'pending' | 'completed' | 'snoozed') => {
    const patch: Record<string, any> = { status };
    if (status === 'snoozed') {
      const next = new Date(Date.now() + 3 * 86400000).toISOString().slice(0, 10);
      patch.due_date = next;
    }
    await api.updateReminder(id, patch);
    onToast(
      status === 'completed'
        ? 'Task marked completed! Analytics updated.'
        : status === 'snoozed'
          ? 'Snoozed for 3 days.'
          : 'Reminder reopened.'
    );
    await load();
  };

  const handleDelete = async (id: string) => {
    await api.deleteReminder(id);
    onToast('Reminder deleted.');
    await load();
  };

  const completedCount = reminders.filter((r) => r.status === 'completed').length;
  const completionRate = reminders.length ? Math.round((completedCount / reminders.length) * 100) : 0;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold text-slate-900 flex items-center gap-2">
            <Bell className="h-6 w-6 text-sky-600" />
            Smart Automation & Reminders
          </h1>
          <p className="text-sm text-slate-500">
            AI-generated renewal alerts, recurring maintenance schedules & task completion tracking
          </p>
        </div>
        <div className="flex items-center gap-2.5">
          <button
            onClick={handleGenerateAi}
            disabled={generating}
            className="inline-flex items-center gap-1.5 rounded-xl border border-sky-300 bg-sky-50 px-4 py-2.5 text-sm font-semibold text-sky-800 hover:bg-sky-100 transition cursor-pointer disabled:opacity-50"
          >
            <Sparkles className="h-4 w-4" />
            {generating ? 'Analyzing Garage...' : 'Generate AI Reminders'}
          </button>
          <button
            onClick={() => setShowModal(true)}
            className="inline-flex items-center gap-1.5 rounded-xl bg-slate-900 px-4 py-2.5 text-sm font-semibold text-white hover:bg-sky-600 transition cursor-pointer"
          >
            <Plus className="h-4 w-4" />
            Custom Reminder
          </button>
        </div>
      </div>

      {/* Completion Progress Strip */}
      <div className="rounded-2xl border border-slate-200 bg-white p-4 flex flex-wrap items-center justify-between gap-4">
        <div className="flex gap-1.5">
          {(['pending', 'completed', 'snoozed', 'all'] as const).map((t) => (
            <button
              key={t}
              onClick={() => setTab(t)}
              className={`rounded-lg px-3.5 py-1.5 text-xs font-semibold capitalize transition cursor-pointer ${
                tab === t ? 'bg-slate-900 text-white' : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
              }`}
            >
              {t} ({t === 'all' ? reminders.length : reminders.filter((r) => r.status === t).length})
            </button>
          ))}
        </div>
        <div className="flex items-center gap-3 text-xs">
          <span className="font-semibold text-slate-600">
            Task Completion Rate: <strong className="font-mono text-emerald-700">{completionRate}%</strong>
          </span>
          <div className="h-2 w-28 rounded-full bg-slate-100 overflow-hidden">
            <div className="h-full bg-emerald-500 transition-all" style={{ width: `${completionRate}%` }} />
          </div>
        </div>
      </div>

      {loading ? (
        <SkeletonRows count={4} />
      ) : (
        <div className="space-y-3">
          {filtered.map((r) => (
            <div
              key={r.id}
              className={`rounded-2xl border bg-white p-5 transition ${
                r.status === 'completed' ? 'border-slate-200 opacity-75' : 'border-slate-200 hover:border-sky-300'
              }`}
            >
              <div className="flex flex-wrap items-start justify-between gap-4">
                <div className="min-w-0 flex-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <StatusBadge status={r.priority} />
                    <StatusBadge status={r.status} />
                    <span className="rounded-md bg-slate-100 px-2 py-0.5 text-[11px] font-medium text-slate-600 capitalize">
                      {r.category.replace(/_/g, ' ')}
                    </span>
                    <span className="rounded-md bg-sky-50 px-2 py-0.5 text-[11px] font-medium text-sky-700 capitalize">
                      {r.source.replace(/_/g, ' ')}
                    </span>
                    {r.recurrence !== 'once' && (
                      <span className="rounded-md bg-indigo-50 px-2 py-0.5 text-[11px] font-medium text-indigo-700 capitalize">
                        Repeats {r.recurrence.replace('_', ' ')}
                      </span>
                    )}
                  </div>

                  <h3 className={`mt-2 text-base font-bold ${r.status === 'completed' ? 'line-through text-slate-500' : 'text-slate-900'}`}>
                    {r.title}
                  </h3>
                  <p className="mt-1 text-xs text-slate-600">{r.description}</p>

                  <div className="mt-2.5 flex flex-wrap items-center gap-4 text-xs text-slate-500">
                    <span className="font-medium text-slate-700">{r.vehicle_label}</span>
                    <span className="inline-flex items-center gap-1 font-mono">
                      <Calendar className="h-3.5 w-3.5" />
                      Due: {r.due_date}
                      {r.status === 'pending' && (
                        <span
                          className={`ml-1 font-semibold ${
                            r.days_remaining < 0
                              ? 'text-red-600'
                              : r.days_remaining <= 7
                                ? 'text-amber-600'
                                : 'text-slate-500'
                          }`}
                        >
                          ({r.days_remaining < 0 ? `${Math.abs(r.days_remaining)}d overdue` : `${r.days_remaining}d left`})
                        </span>
                      )}
                    </span>
                  </div>

                  {r.ai_rationale && (
                    <div className="mt-2.5 inline-flex items-center gap-1.5 rounded-lg bg-sky-50/70 border border-sky-100 px-2.5 py-1 text-[11px] text-sky-900">
                      <Sparkles className="h-3 w-3 text-sky-600 shrink-0" />
                      <span>{r.ai_rationale}</span>
                    </div>
                  )}
                </div>

                <div className="flex items-center gap-2">
                  {r.status !== 'completed' ? (
                    <>
                      <button
                        onClick={() => handleStatusChange(r.id, 'completed')}
                        className="inline-flex items-center gap-1 rounded-xl bg-emerald-600 px-3.5 py-2 text-xs font-semibold text-white hover:bg-emerald-700 cursor-pointer"
                      >
                        <CheckCircle2 className="h-3.5 w-3.5" />
                        Complete
                      </button>
                      <button
                        onClick={() => handleStatusChange(r.id, 'snoozed')}
                        className="inline-flex items-center gap-1 rounded-xl border border-slate-200 px-3 py-2 text-xs font-semibold text-slate-600 hover:bg-slate-50 cursor-pointer"
                      >
                        <Clock className="h-3.5 w-3.5" />
                        +3d
                      </button>
                    </>
                  ) : (
                    <button
                      onClick={() => handleStatusChange(r.id, 'pending')}
                      className="inline-flex items-center gap-1 rounded-xl border border-slate-200 px-3 py-2 text-xs font-semibold text-slate-600 hover:bg-slate-50 cursor-pointer"
                    >
                      <RotateCcw className="h-3.5 w-3.5" />
                      Reopen
                    </button>
                  )}
                  <button
                    onClick={() => handleDelete(r.id)}
                    className="rounded-xl border border-slate-200 p-2 text-slate-400 hover:border-red-300 hover:text-red-600 cursor-pointer"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>
              </div>
            </div>
          ))}
          {filtered.length === 0 && (
            <div className="rounded-2xl border border-dashed border-slate-300 bg-white p-10 text-center text-sm text-slate-500">
              No reminders in this view.
            </div>
          )}
        </div>
      )}

      {/* Create Custom Reminder Modal */}
      {showModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/60 p-4">
          <form onSubmit={handleCreate} className="w-full max-w-lg rounded-2xl bg-white p-6 shadow-2xl space-y-4">
            <div className="flex items-center justify-between">
              <h3 className="text-lg font-bold text-slate-900">Create Custom Reminder</h3>
              <button type="button" onClick={() => setShowModal(false)} className="text-slate-400 hover:text-slate-700 cursor-pointer">
                <X className="h-5 w-5" />
              </button>
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div className="col-span-2">
                <label className="text-xs font-semibold text-slate-600">Title</label>
                <input
                  required
                  placeholder="e.g., Renew FASTag & check tire PSI before road trip"
                  value={form.title}
                  onChange={(e) => setForm({ ...form, title: e.target.value })}
                  className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="text-xs font-semibold text-slate-600">Vehicle</label>
                <select value={form.vehicle_id} onChange={(e) => setForm({ ...form, vehicle_id: e.target.value })} className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm">
                  <option value="">All Vehicles</option>
                  {vehicles.map((v) => (
                    <option key={v.id} value={v.id}>{v.nickname}</option>
                  ))}
                </select>
              </div>
              <div>
                <label className="text-xs font-semibold text-slate-600">Category</label>
                <select value={form.category} onChange={(e) => setForm({ ...form, category: e.target.value })} className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm">
                  <option value="insurance_renewal">Insurance Renewal</option>
                  <option value="puc_renewal">PUC Renewal</option>
                  <option value="maintenance">Maintenance</option>
                  <option value="registration">Registration / RC</option>
                  <option value="custom">Custom</option>
                </select>
              </div>
              <div>
                <label className="text-xs font-semibold text-slate-600">Due Date</label>
                <input type="date" required value={form.due_date} onChange={(e) => setForm({ ...form, due_date: e.target.value })} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
              </div>
              <div>
                <label className="text-xs font-semibold text-slate-600">Recurrence</label>
                <select value={form.recurrence} onChange={(e) => setForm({ ...form, recurrence: e.target.value })} className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm">
                  <option value="once">One-time</option>
                  <option value="quarterly">Quarterly</option>
                  <option value="semi_annual">Semi-Annual</option>
                  <option value="annual">Annual</option>
                </select>
              </div>
              <div>
                <label className="text-xs font-semibold text-slate-600">Priority</label>
                <select value={form.priority} onChange={(e) => setForm({ ...form, priority: e.target.value })} className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm">
                  <option value="critical">Critical</option>
                  <option value="high">High</option>
                  <option value="medium">Medium</option>
                  <option value="low">Low</option>
                </select>
              </div>
              <div className="col-span-2">
                <label className="text-xs font-semibold text-slate-600">Notes</label>
                <textarea rows={2} value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
              </div>
            </div>
            <div className="flex justify-end gap-2 pt-2">
              <button type="button" onClick={() => setShowModal(false)} className="rounded-xl px-4 py-2 text-sm text-slate-600 hover:bg-slate-100 cursor-pointer">
                Cancel
              </button>
              <button type="submit" className="rounded-xl bg-slate-900 px-5 py-2 text-sm font-semibold text-white hover:bg-sky-600 cursor-pointer">
                Schedule Reminder
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
