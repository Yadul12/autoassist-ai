import { useEffect, useState } from 'react';
import {
  Activity,
  BarChart3,
  Clock,
  Database,
  RefreshCw,
  Smile,
  Sparkles,
  Users,
} from 'lucide-react';
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { api } from '../api';
import { SkeletonRows } from '../components/ui';

export default function AnalyticsPage() {
  const [data, setData] = useState<any | null>(null);
  const [includeSynthetic, setIncludeSynthetic] = useState(true);
  const [loading, setLoading] = useState(true);

  const load = async (inc: boolean) => {
    setLoading(true);
    try {
      const res = await api.getAnalyticsDashboard(inc);
      setData(res);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load(includeSynthetic);
  }, [includeSynthetic]);

  if (loading || !data) return <SkeletonRows count={5} />;

  const k = data.kpis || {};

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold text-slate-900 flex items-center gap-2">
            <BarChart3 className="h-6 w-6 text-sky-600" />
            Product Analytics Dashboard
          </h1>
          <p className="text-sm text-slate-500 flex items-center gap-1.5 mt-0.5">
            <Database className="h-3.5 w-3.5 text-slate-400" />
            {data.data_source_label}
          </p>
        </div>

        <div className="flex items-center gap-2.5">
          <label className="inline-flex items-center gap-2 rounded-xl border border-slate-200 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700 cursor-pointer">
            <input
              type="checkbox"
              checked={includeSynthetic}
              onChange={(e) => setIncludeSynthetic(e.target.checked)}
              className="rounded border-slate-300 text-sky-600"
            />
            Include Synthetic 45-Day Cohort
          </label>
          <button
            onClick={() => load(includeSynthetic)}
            className="inline-flex items-center gap-1.5 rounded-xl bg-slate-900 px-3.5 py-2 text-xs font-semibold text-white hover:bg-sky-600 cursor-pointer"
          >
            <RefreshCw className="h-3.5 w-3.5" />
            Refresh SQL
          </button>
        </div>
      </div>

      {/* 8 Core KPI Cards */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {[
          { label: 'Onboarding Completion', value: `${k.onboarding_completion_pct ?? 0}%`, sub: `${k.total_tracked_users ?? 0} tracked users`, icon: <Users className="h-4 w-4 text-sky-600" /> },
          { label: 'AI Feature Adoption', value: `${k.ai_feature_adoption_pct ?? 0}%`, sub: 'Users active in Copilot', icon: <Sparkles className="h-4 w-4 text-indigo-600" /> },
          { label: 'Query Resolution Rate', value: `${k.query_resolution_rate_pct ?? 0}%`, sub: `Escalation: ${k.support_escalation_rate_pct ?? 0}%`, icon: <Activity className="h-4 w-4 text-emerald-600" /> },
          { label: 'Task Completion Rate', value: `${k.task_completion_rate_pct ?? 0}%`, sub: 'Reminders completed on time', icon: <BarChart3 className="h-4 w-4 text-teal-600" /> },
          { label: 'Avg AI Response Time', value: `${k.avg_response_time_ms ?? 0} ms`, sub: `p95: ${k.p95_response_time_ms ?? 0} ms`, icon: <Clock className="h-4 w-4 text-amber-600" /> },
          { label: 'Repeat Usage Rate', value: `${k.repeat_usage_rate_pct ?? 0}%`, sub: 'Active across >=2 days', icon: <RefreshCw className="h-4 w-4 text-sky-600" /> },
          { label: '7-Day / 30-Day Retention', value: `${k.retention_7d_pct ?? 0}% / ${k.retention_30d_pct ?? 0}%`, sub: 'Cohort-eligible active users', icon: <Users className="h-4 w-4 text-violet-600" /> },
          { label: 'Customer Satisfaction (CSAT)', value: `${k.csat_score ?? 0} / 5.0`, sub: `${k.csat_positive_pct ?? 0}% rated >= 4★`, icon: <Smile className="h-4 w-4 text-emerald-600" /> },
        ].map((card, i) => (
          <div key={i} className="rounded-2xl border border-slate-200 bg-white p-4">
            <div className="flex items-center justify-between text-xs font-semibold text-slate-500">
              <span>{card.label}</span>
              {card.icon}
            </div>
            <div className="mt-2 font-mono text-2xl font-extrabold text-slate-900">{card.value}</div>
            <div className="mt-1 text-[11px] text-slate-500">{card.sub}</div>
          </div>
        ))}
      </div>

      {/* Charts Row 1: Daily Activity & Retention Curve */}
      <div className="grid lg:grid-cols-12 gap-6">
        <div className="lg:col-span-7 rounded-2xl border border-slate-200 bg-white p-5">
          <h2 className="text-base font-bold text-slate-900">Daily AI Engagement & Task Completion (21-Day Window)</h2>
          <p className="text-xs text-slate-500 mb-4">Computed from PostgreSQL `analytics_events` via Pandas pivot</p>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={data.daily_trends || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Legend wrapperStyle={{ fontSize: 12 }} />
                <Area type="monotone" dataKey="conversations" name="AI Chats" stroke="#0284C7" fill="#BAE6FD" fillOpacity={0.5} />
                <Area type="monotone" dataKey="resolved" name="Queries Resolved" stroke="#10B981" fill="#A7F3D0" fillOpacity={0.5} />
                <Area type="monotone" dataKey="reminders_completed" name="Reminders Done" stroke="#6366F1" fill="#C7D2FE" fillOpacity={0.4} />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="lg:col-span-5 rounded-2xl border border-slate-200 bg-white p-5">
          <h2 className="text-base font-bold text-slate-900">Cohort Retention Curve (Day 0 → Day 30)</h2>
          <p className="text-xs text-slate-500 mb-4">Percentage of eligible users returning at key retention intervals</p>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={data.retention_curve || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis dataKey="day" tick={{ fontSize: 11 }} />
                <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} unit="%" />
                <Tooltip />
                <Line type="monotone" dataKey="retention_pct" name="Retention %" stroke="#0EA5E9" strokeWidth={3} dot={{ r: 4 }} connectNulls isAnimationActive={false} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Charts Row 2: Activation Funnel & Core Tracked Events */}
      <div className="grid lg:grid-cols-12 gap-6">
        <div className="lg:col-span-6 rounded-2xl border border-slate-200 bg-white p-5">
          <h2 className="text-base font-bold text-slate-900">Car Ownership Activation Funnel</h2>
          <p className="text-xs text-slate-500 mb-4">Unique users progressing from signup through reminder completion</p>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.funnel || []} layout="vertical" margin={{ left: 24 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis type="number" domain={[0, 100]} unit="%" tick={{ fontSize: 11 }} />
                <YAxis dataKey="stage" type="category" width={120} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="conversion_pct" name="Conversion %" fill="#0F172A" radius={[0, 6, 6, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="lg:col-span-6 rounded-2xl border border-slate-200 bg-white p-5">
          <h2 className="text-base font-bold text-slate-900">Tracked Product Event Volume (All 8 Core Events)</h2>
          <p className="text-xs text-slate-500 mb-4">
            Live app events ({data.live_events_count}) + Synthetic seed ({data.synthetic_events_count})
          </p>
          <div className="grid grid-cols-2 gap-2.5">
            {(data.event_counts || []).map((ev: any) => (
              <div key={ev.event_name} className="rounded-xl border border-slate-200 bg-slate-50/70 p-3 flex items-center justify-between">
                <div>
                  <div className="text-xs font-bold text-slate-800">{ev.label}</div>
                  <div className="font-mono text-[10px] text-slate-400">{ev.event_name}</div>
                </div>
                <span className="font-mono text-base font-extrabold text-sky-700">{ev.count}</span>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Persona Segmentation Table + Live Event Stream */}
      <div className="grid lg:grid-cols-12 gap-6">
        <div className="lg:col-span-6 rounded-2xl border border-slate-200 bg-white p-5">
          <h2 className="text-base font-bold text-slate-900 mb-3">Persona Segment Performance</h2>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-200 text-slate-500">
                  <th className="py-2">Persona</th>
                  <th className="py-2">Users</th>
                  <th className="py-2">AI Adoption</th>
                  <th className="py-2">Resolution</th>
                  <th className="py-2">Avg CSAT</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {(data.persona_breakdown || []).map((p: any) => (
                  <tr key={p.persona}>
                    <td className="py-2.5 font-semibold text-slate-900">{p.label}</td>
                    <td className="py-2.5 font-mono">{p.users}</td>
                    <td className="py-2.5 font-mono text-sky-700">{p.ai_adoption_pct}%</td>
                    <td className="py-2.5 font-mono text-emerald-700">{p.resolution_rate_pct}%</td>
                    <td className="py-2.5 font-mono font-bold">{p.avg_csat} / 5</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        <div className="lg:col-span-6 rounded-2xl border border-slate-200 bg-white p-5">
          <h2 className="text-base font-bold text-slate-900 mb-3">Recent Live Telemetry Events</h2>
          <div className="max-h-52 overflow-y-auto space-y-1.5">
            {(data.recent_live_events || []).length === 0 ? (
              <p className="text-xs text-slate-500">
                Perform actions in the app (chat, upload a doc, complete a reminder, escalate support) to watch live SQL events stream here!
              </p>
            ) : (
              data.recent_live_events.map((e: any) => (
                <div key={e.id} className="flex items-center justify-between rounded-lg bg-slate-50 px-3 py-2 text-xs">
                  <span className="font-mono font-semibold text-sky-800">{e.event_name}</span>
                  <span className="text-slate-500">{e.persona}</span>
                  <span className="font-mono text-[11px] text-slate-400">
                    {new Date(e.created_at).toLocaleTimeString()}
                  </span>
                </div>
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
