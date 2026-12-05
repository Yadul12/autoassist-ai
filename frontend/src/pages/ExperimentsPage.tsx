import { useEffect, useState } from 'react';
import {
  CheckCircle2,
  GitBranch,
  Scale,
  ShieldCheck,
  Sparkles,
  TrendingUp,
} from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { api } from '../api';
import { SkeletonRows } from '../components/ui';

export default function ExperimentsPage() {
  const [data, setData] = useState<any | null>(null);
  const [myBuckets, setMyBuckets] = useState<any | null>(null);
  const [activeKey, setActiveKey] = useState<string>('exp1_faq_vs_copilot');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([api.getExperimentsDashboard(), api.getMyExperimentAssignments()])
      .then(([dash, buckets]) => {
        setData(dash);
        setMyBuckets(buckets);
        if (dash.experiments?.length) setActiveKey(dash.experiments[0].key);
      })
      .finally(() => setLoading(false));
  }, []);

  if (loading || !data) return <SkeletonRows count={5} />;

  const active =
    (data.experiments || []).find((e: any) => e.key === activeKey) || data.experiments?.[0];

  const formatP = (p: number) => (p < 0.0001 ? '< 0.0001' : p.toFixed(4));

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-2xl font-extrabold text-slate-900 flex items-center gap-2">
              <GitBranch className="h-6 w-6 text-sky-600" />
              A/B Experimentation Platform
            </h1>
            <span className="rounded-full border border-amber-300 bg-amber-50 px-2.5 py-0.5 text-[11px] font-semibold text-amber-800">
              Synthetic Cohort Data • SciPy Statistical Engine
            </span>
          </div>
          <p className="text-sm text-slate-500 mt-0.5">{data.label}</p>
        </div>
      </div>

      {/* Experiment Selector Tabs */}
      <div className="grid md:grid-cols-3 gap-3.5">
        {(data.experiments || []).map((exp: any) => {
          const isSelected = exp.key === active?.key;
          return (
            <button
              key={exp.key}
              onClick={() => setActiveKey(exp.key)}
              className={`rounded-2xl border p-4 text-left transition cursor-pointer ${
                isSelected
                  ? 'border-sky-500 bg-sky-50/50 ring-2 ring-sky-500/20'
                  : 'border-slate-200 bg-white hover:border-slate-300'
              }`}
            >
              <div className="flex items-center justify-between">
                <span className="rounded-md bg-slate-900 px-2 py-0.5 font-mono text-[10px] font-bold text-white">
                  EXP #{exp.number}
                </span>
                <span className="inline-flex items-center gap-1 text-xs font-bold text-emerald-700">
                  <TrendingUp className="h-3.5 w-3.5" />
                  +{exp.primary_kpi.absolute_lift_pp}pp
                </span>
              </div>
              <div className="mt-2 text-sm font-bold text-slate-900 line-clamp-2">
                {exp.name.replace(/^Experiment \d+:\s*/, '')}
              </div>
              <div className="mt-2 flex items-center justify-between text-[11px] text-slate-500 font-mono">
                <span>N = {exp.sample_size.total}</span>
                <span>p {formatP(exp.primary_kpi.p_value)}</span>
              </div>
            </button>
          );
        })}
      </div>

      {active && (
        <div className="space-y-6">
          {/* Hypothesis, Segment & Statistical Verdict Card */}
          <div className="rounded-2xl border border-slate-200 bg-white p-6 space-y-4">
            <div className="flex flex-wrap items-start justify-between gap-4">
              <div>
                <h2 className="text-xl font-extrabold text-slate-900">{active.name}</h2>
                <p className="mt-1 text-xs text-slate-500">
                  <strong>Target Segment:</strong> {active.user_segment}
                </p>
              </div>
              <span className="inline-flex items-center gap-1.5 rounded-full bg-emerald-50 border border-emerald-200 px-3.5 py-1 text-xs font-bold text-emerald-800">
                <CheckCircle2 className="h-4 w-4" />
                {active.status}
              </span>
            </div>

            <div className="rounded-xl bg-slate-50 border border-slate-200 p-4 text-sm text-slate-700">
              <strong className="text-slate-900">Hypothesis: </strong>
              {active.hypothesis}
            </div>

            {/* Primary Statistical KPI Strip */}
            <div className="grid grid-cols-2 lg:grid-cols-5 gap-3.5">
              <div className="rounded-xl border border-slate-200 p-3.5">
                <div className="text-[11px] font-semibold text-slate-500">Control ({active.sample_size.control})</div>
                <div className="mt-1 font-mono text-2xl font-extrabold text-slate-700">
                  {active.primary_kpi.control_rate_pct}%
                </div>
                <div className="text-[11px] text-slate-400 truncate">{active.control_name}</div>
              </div>
              <div className="rounded-xl border border-sky-200 bg-sky-50/40 p-3.5">
                <div className="text-[11px] font-semibold text-sky-800">Treatment ({active.sample_size.treatment})</div>
                <div className="mt-1 font-mono text-2xl font-extrabold text-sky-700">
                  {active.primary_kpi.treatment_rate_pct}%
                </div>
                <div className="text-[11px] text-sky-700 truncate">{active.treatment_name}</div>
              </div>
              <div className="rounded-xl border border-emerald-200 bg-emerald-50/40 p-3.5">
                <div className="text-[11px] font-semibold text-emerald-800">Primary Lift</div>
                <div className="mt-1 font-mono text-2xl font-extrabold text-emerald-700">
                  +{active.primary_kpi.absolute_lift_pp}pp
                </div>
                <div className="text-[11px] font-mono text-emerald-700">
                  +{active.primary_kpi.relative_lift_pct}% relative
                </div>
              </div>
              <div className="rounded-xl border border-slate-200 p-3.5">
                <div className="text-[11px] font-semibold text-slate-500">Significance (2-Prop Z)</div>
                <div className="mt-1 font-mono text-xl font-extrabold text-slate-900">
                  p {formatP(active.primary_kpi.p_value)}
                </div>
                <div className="text-[11px] font-mono text-slate-500">
                  z = {active.primary_kpi.z_statistic} | 95% CI [{active.primary_kpi.ci_95_low_pp}, {active.primary_kpi.ci_95_high_pp}]pp
                </div>
              </div>
              <div className="rounded-xl border border-slate-200 p-3.5">
                <div className="text-[11px] font-semibold text-slate-500">SRM Health Check</div>
                <div className="mt-1 inline-flex items-center gap-1 font-mono text-lg font-extrabold text-emerald-700">
                  <ShieldCheck className="h-5 w-5" />
                  {active.primary_kpi.srm_passed ? 'PASSED' : 'WARN'}
                </div>
                <div className="text-[11px] font-mono text-slate-500">
                  SRM p = {active.primary_kpi.srm_p_value}
                </div>
              </div>
            </div>

            <div className="rounded-xl border border-emerald-200 bg-emerald-50/60 px-4 py-3 text-xs font-semibold text-emerald-900 flex items-center gap-2">
              <Scale className="h-4 w-4 text-emerald-700 shrink-0" />
              <span>Decision: {active.recommendation}</span>
            </div>
          </div>

          {/* Charts: Segment Breakdown + Secondary KPIs Table */}
          <div className="grid lg:grid-cols-12 gap-6">
            <div className="lg:col-span-6 rounded-2xl border border-slate-200 bg-white p-5">
              <h3 className="text-base font-bold text-slate-900">
                Primary KPI Lift by User Persona Segment
              </h3>
              <p className="text-xs text-slate-500 mb-4">{active.primary_kpi_name}</p>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={active.segment_breakdown || []}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                    <XAxis dataKey="segment" tick={{ fontSize: 11 }} />
                    <YAxis domain={[0, 100]} unit="%" tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Legend wrapperStyle={{ fontSize: 12 }} />
                    <Bar dataKey="control_rate_pct" name="Control %" fill="#94A3B8" radius={[6, 6, 0, 0]} />
                    <Bar dataKey="treatment_rate_pct" name="Treatment %" fill="#0284C7" radius={[6, 6, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="lg:col-span-6 rounded-2xl border border-slate-200 bg-white p-5">
              <h3 className="text-base font-bold text-slate-900 mb-3">
                Secondary & Guardrail KPIs (Welch&apos;s t-Test)
              </h3>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="border-b border-slate-200 text-slate-500">
                      <th className="py-2">KPI Metric</th>
                      <th className="py-2">Control</th>
                      <th className="py-2">Treatment</th>
                      <th className="py-2">Change</th>
                      <th className="py-2">p-value</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {(active.secondary_kpis || []).map((s: any) => (
                      <tr key={s.key}>
                        <td className="py-3 font-semibold text-slate-900">{s.label}</td>
                        <td className="py-3 font-mono text-slate-600">{s.control_mean}{s.unit}</td>
                        <td className="py-3 font-mono font-bold text-slate-900">{s.treatment_mean}{s.unit}</td>
                        <td className={`py-3 font-mono font-bold ${s.direction_favorable ? 'text-emerald-700' : 'text-red-600'}`}>
                          {s.delta > 0 ? '+' : ''}{s.delta}{s.unit} ({s.relative_change_pct > 0 ? '+' : ''}{s.relative_change_pct}%)
                        </td>
                        <td className="py-3 font-mono">
                          <span className={`rounded px-1.5 py-0.5 ${s.significant ? 'bg-emerald-50 text-emerald-700' : 'bg-slate-100 text-slate-600'}`}>
                            {formatP(s.p_value)}
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>

          {/* Live Deterministic Bucketing Simulator for Current User */}
          {myBuckets && (
            <div className="rounded-2xl border border-slate-200 bg-white p-5">
              <h3 className="text-sm font-bold text-slate-900 flex items-center gap-2 mb-3">
                <Sparkles className="h-4 w-4 text-sky-600" />
                Live Deterministic Hash Bucketing for Your Signed-In Account
              </h3>
              <div className="grid md:grid-cols-3 gap-3">
                {myBuckets.assignments.map((a: any) => (
                  <div key={a.experiment_key} className="rounded-xl border border-slate-200 bg-slate-50/70 p-3.5 text-xs">
                    <div className="font-semibold text-slate-800">{a.experiment_name}</div>
                    <div className="mt-2 flex items-center justify-between">
                      <span className="font-mono text-[11px] text-slate-500">Bucket #{a.bucket_0_99}/99</span>
                      <span
                        className={`rounded-full px-2.5 py-0.5 text-[10px] font-bold uppercase ${
                          a.assigned_variant === 'treatment'
                            ? 'bg-sky-100 text-sky-800'
                            : 'bg-slate-200 text-slate-700'
                        }`}
                      >
                        {a.assigned_variant}
                      </span>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
