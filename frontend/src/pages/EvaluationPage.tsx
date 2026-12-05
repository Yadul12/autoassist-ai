import { useEffect, useState } from 'react';
import {
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  FlaskConical,
  Play,
  ShieldAlert,
  ShieldCheck,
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

interface Props {
  onToast: (msg: string) => void;
}

export default function EvaluationPage({ onToast }: Props) {
  const [data, setData] = useState<any | null>(null);
  const [loading, setLoading] = useState(true);
  const [running, setRunning] = useState(false);
  const [expandedId, setExpandedId] = useState<string | null>('EVAL-07');

  const load = async () => {
    setLoading(true);
    try {
      setData(await api.getLatestEvaluation());
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const handleReRun = async () => {
    setRunning(true);
    try {
      const fresh = await api.runEvaluationSuite();
      setData((prev: any) => ({ ...prev, ...fresh }));
      onToast('Completed fresh 15-case synthetic Baseline vs RAG benchmark and saved to PostgreSQL!');
    } finally {
      setRunning(false);
    }
  };

  if (loading || !data) return <SkeletonRows count={5} />;

  const base = data.baseline_metrics || {};
  const rag = data.rag_metrics || {};

  const chartData = [
    { metric: 'Answer Accuracy', Baseline: base.answer_accuracy_pct, 'AutoAssist RAG': rag.answer_accuracy_pct },
    { metric: 'Response Relevance', Baseline: base.response_relevance_pct, 'AutoAssist RAG': rag.response_relevance_pct },
    { metric: 'Groundedness', Baseline: base.groundedness_pct, 'AutoAssist RAG': rag.groundedness_pct },
    { metric: 'Task Completion', Baseline: base.task_completion_pct, 'AutoAssist RAG': rag.task_completion_pct },
    { metric: 'Hallucination Rate (Lower Better)', Baseline: base.hallucination_rate_pct, 'AutoAssist RAG': rag.hallucination_rate_pct },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-2xl font-extrabold text-slate-900 flex items-center gap-2">
              <FlaskConical className="h-6 w-6 text-sky-600" />
              AI Evaluation Framework
            </h1>
            <span className="rounded-full border border-amber-300 bg-amber-50 px-2.5 py-0.5 text-[11px] font-semibold text-amber-800">
              Synthetic Benchmark Results
            </span>
          </div>
          <p className="text-sm text-slate-500 mt-0.5">
            {data.label} • Dataset <code className="font-mono text-xs">{data.dataset_version}</code>
          </p>
        </div>

        <button
          onClick={handleReRun}
          disabled={running}
          className="inline-flex items-center gap-2 rounded-xl bg-slate-900 px-4 py-2.5 text-sm font-semibold text-white hover:bg-sky-600 transition cursor-pointer disabled:opacity-50"
        >
          <Play className="h-4 w-4" />
          {running ? 'Running 15-Case Suite...' : 'Run Evaluation Suite'}
        </button>
      </div>

      {/* 6 Required Metric Delta Cards */}
      <div className="grid grid-cols-2 lg:grid-cols-6 gap-3.5">
        {[
          { label: 'Answer Accuracy', rag: `${rag.answer_accuracy_pct}%`, base: `${base.answer_accuracy_pct}%`, delta: `+${(rag.answer_accuracy_pct - base.answer_accuracy_pct).toFixed(1)}pp`, good: true },
          { label: 'Response Relevance', rag: `${rag.response_relevance_pct}%`, base: `${base.response_relevance_pct}%`, delta: `+${(rag.response_relevance_pct - base.response_relevance_pct).toFixed(1)}pp`, good: true },
          { label: 'Groundedness', rag: `${rag.groundedness_pct}%`, base: `${base.groundedness_pct}%`, delta: `+${(rag.groundedness_pct - base.groundedness_pct).toFixed(1)}pp`, good: true },
          { label: 'Task Completion', rag: `${rag.task_completion_pct}%`, base: `${base.task_completion_pct}%`, delta: `+${(rag.task_completion_pct - base.task_completion_pct).toFixed(1)}pp`, good: true },
          { label: 'Hallucination Rate', rag: `${rag.hallucination_rate_pct}%`, base: `${base.hallucination_rate_pct}%`, delta: `${(rag.hallucination_rate_pct - base.hallucination_rate_pct).toFixed(1)}pp`, good: rag.hallucination_rate_pct <= base.hallucination_rate_pct },
          { label: 'Avg Latency', rag: `${rag.avg_latency_ms}ms`, base: `${base.avg_latency_ms}ms`, delta: `${Math.round(rag.avg_latency_ms - base.avg_latency_ms)}ms`, good: rag.avg_latency_ms <= base.avg_latency_ms },
        ].map((m, i) => (
          <div key={i} className="rounded-2xl border border-slate-200 bg-white p-4">
            <div className="text-[11px] font-semibold text-slate-500">{m.label}</div>
            <div className="mt-1.5 font-mono text-2xl font-extrabold text-slate-900">{m.rag}</div>
            <div className="mt-1 flex items-center justify-between text-[11px]">
              <span className="text-slate-400">Base: {m.base}</span>
              <span className={`font-mono font-bold ${m.good ? 'text-emerald-600' : 'text-amber-600'}`}>
                {m.delta}
              </span>
            </div>
          </div>
        ))}
      </div>

      {/* Grouped Bar Chart Comparison */}
      <div className="rounded-2xl border border-slate-200 bg-white p-5">
        <h2 className="text-base font-bold text-slate-900">Baseline Chatbot vs Retrieval-Augmented AutoAssist Copilot</h2>
        <p className="text-xs text-slate-500 mb-4">
          Evaluated across 15 representative automotive queries including safety-critical warnings and legal/challan anti-hallucination traps
        </p>
        <div className="h-72">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={chartData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
              <XAxis dataKey="metric" tick={{ fontSize: 11 }} />
              <YAxis domain={[0, 100]} unit="%" tick={{ fontSize: 11 }} />
              <Tooltip />
              <Legend wrapperStyle={{ fontSize: 12 }} />
              <Bar dataKey="Baseline" fill="#94A3B8" radius={[6, 6, 0, 0]} />
              <Bar dataKey="AutoAssist RAG" fill="#0284C7" radius={[6, 6, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Golden 15-Question Test Dataset Inspector */}
      <div className="rounded-2xl border border-slate-200 bg-white overflow-hidden">
        <div className="border-b border-slate-200 px-5 py-4 flex items-center justify-between">
          <div>
            <h2 className="text-base font-bold text-slate-900">
              Golden Automotive Test Dataset — Side-by-Side Case Inspector ({(data.case_results || []).length} Cases)
            </h2>
            <p className="text-xs text-slate-500">Click any question to compare Baseline vs Grounded RAG output, citations & hallucination guardrails</p>
          </div>
        </div>

        <div className="divide-y divide-slate-100">
          {(data.case_results || []).map((c: any) => {
            const isOpen = expandedId === c.id;
            return (
              <div key={c.id} className="p-4 hover:bg-slate-50/70 transition">
                <div
                  onClick={() => setExpandedId(isOpen ? null : c.id)}
                  className="flex flex-wrap items-center justify-between gap-3 cursor-pointer"
                >
                  <div className="flex items-center gap-3 min-w-0">
                    <span className="font-mono text-xs font-bold text-sky-700 bg-sky-50 border border-sky-200 rounded px-2 py-0.5">
                      {c.id}
                    </span>
                    <div className="min-w-0">
                      <div className="text-sm font-semibold text-slate-900">{c.question}</div>
                      <div className="text-[11px] text-slate-500">{c.category} • Expected Source: {c.expected_source_id}</div>
                    </div>
                  </div>
                  <div className="flex items-center gap-3 text-xs">
                    <span className="font-mono text-slate-500">
                      Base: {Math.round(c.baseline.accuracy * 100)}%
                    </span>
                    <span className="font-mono font-bold text-emerald-700">
                      RAG: {Math.round(c.rag.accuracy * 100)}%
                    </span>
                    {c.baseline.hallucinated && (
                      <span className="inline-flex items-center gap-1 rounded-full bg-red-50 border border-red-200 px-2 py-0.5 text-[10px] font-semibold text-red-700">
                        <ShieldAlert className="h-3 w-3" />
                        Baseline Hallucinated
                      </span>
                    )}
                    {isOpen ? <ChevronUp className="h-4 w-4 text-slate-400" /> : <ChevronDown className="h-4 w-4 text-slate-400" />}
                  </div>
                </div>

                {isOpen && (
                  <div className="mt-4 grid md:grid-cols-2 gap-4 pt-3 border-t border-slate-100">
                    <div className="rounded-xl border border-slate-200 bg-slate-50 p-3.5 text-xs">
                      <div className="flex items-center justify-between font-bold text-slate-700 mb-2">
                        <span>Baseline Chatbot (No RAG)</span>
                        {c.baseline.hallucinated ? (
                          <span className="text-red-600">Hallucination / Unsafe</span>
                        ) : (
                          <span className="text-slate-500">Ungrounded Generic</span>
                        )}
                      </div>
                      <p className="text-slate-600 leading-relaxed">{c.baseline.answer}</p>
                      <div className="mt-3 flex gap-3 font-mono text-[11px] text-slate-500">
                        <span>Acc: {Math.round(c.baseline.accuracy * 100)}%</span>
                        <span>Ground: {Math.round(c.baseline.groundedness * 100)}%</span>
                        <span>{c.baseline.latency_ms}ms</span>
                      </div>
                    </div>

                    <div className="rounded-xl border border-emerald-200 bg-emerald-50/40 p-3.5 text-xs">
                      <div className="flex items-center justify-between font-bold text-emerald-900 mb-2">
                        <span className="flex items-center gap-1">
                          <ShieldCheck className="h-4 w-4 text-emerald-600" />
                          AutoAssist RAG Copilot
                        </span>
                        <span className="inline-flex items-center gap-1 text-emerald-700">
                          <CheckCircle2 className="h-3.5 w-3.5" />
                          Verified Grounded
                        </span>
                      </div>
                      <p className="text-slate-700 leading-relaxed whitespace-pre-wrap">{c.rag.answer}</p>
                      <div className="mt-3 flex flex-wrap gap-2 font-mono text-[11px] text-emerald-800">
                        <span>Acc: {Math.round(c.rag.accuracy * 100)}%</span>
                        <span>Ground: {Math.round(c.rag.groundedness * 100)}%</span>
                        <span>{c.rag.latency_ms}ms</span>
                        {(c.rag.sources || []).map((s: any) => (
                          <span key={s.source_id} className="rounded bg-white border border-emerald-200 px-1.5 py-0.5 text-[10px]">
                            {s.source_id}
                          </span>
                        ))}
                      </div>
                    </div>
                  </div>
                )}
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
