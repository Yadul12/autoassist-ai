import React from 'react';
import {
  AlertTriangle,
  CheckCircle2,
  Clock,
  ShieldAlert,
  Sparkles,
  Info,
} from 'lucide-react';

export function LicensePlate({ reg }: { reg: string }) {
  return (
    <span className="license-plate inline-flex items-center gap-1.5 rounded-md border border-slate-300 bg-slate-100 px-2 py-0.5 text-xs font-semibold text-slate-800 shadow-2xs">
      <span className="inline-block h-2.5 w-1 rounded-xs bg-sky-600" />
      {reg}
    </span>
  );
}

export function StatusBadge({ status }: { status: string }) {
  const map: Record<string, { label: string; cls: string; icon?: React.ReactNode }> = {
    valid: {
      label: 'Valid',
      cls: 'bg-emerald-50 text-emerald-700 border-emerald-200',
      icon: <CheckCircle2 className="h-3 w-3" />,
    },
    exempt_ev: {
      label: 'EV Exempt',
      cls: 'bg-teal-50 text-teal-700 border-teal-200',
      icon: <Sparkles className="h-3 w-3" />,
    },
    expiring_soon: {
      label: 'Expiring Soon',
      cls: 'bg-amber-50 text-amber-700 border-amber-200',
      icon: <Clock className="h-3 w-3" />,
    },
    critical: {
      label: 'Critical',
      cls: 'bg-rose-50 text-rose-700 border-rose-200',
      icon: <AlertTriangle className="h-3 w-3" />,
    },
    expired: {
      label: 'Expired',
      cls: 'bg-red-100 text-red-800 border-red-300',
      icon: <ShieldAlert className="h-3 w-3" />,
    },
    missing: {
      label: 'Missing',
      cls: 'bg-slate-100 text-slate-600 border-slate-200',
    },
    needs_review: {
      label: 'Needs Review',
      cls: 'bg-violet-50 text-violet-700 border-violet-200',
      icon: <Info className="h-3 w-3" />,
    },
    pending: {
      label: 'Pending',
      cls: 'bg-amber-50 text-amber-700 border-amber-200',
    },
    completed: {
      label: 'Completed',
      cls: 'bg-emerald-50 text-emerald-700 border-emerald-200',
    },
    snoozed: {
      label: 'Snoozed',
      cls: 'bg-slate-100 text-slate-600 border-slate-200',
    },
    triaged: {
      label: 'AI Triaged',
      cls: 'bg-sky-50 text-sky-700 border-sky-200',
    },
    escalated_simulated_queue: {
      label: 'Escalated (Sim Queue)',
      cls: 'bg-amber-50 text-amber-800 border-amber-300',
    },
    in_progress: {
      label: 'In Progress',
      cls: 'bg-indigo-50 text-indigo-700 border-indigo-200',
    },
    resolved: {
      label: 'Resolved',
      cls: 'bg-emerald-50 text-emerald-700 border-emerald-200',
    },
    P1: { label: 'P1 Critical', cls: 'bg-red-100 text-red-800 border-red-300 font-semibold' },
    P2: { label: 'P2 High', cls: 'bg-amber-100 text-amber-800 border-amber-300 font-semibold' },
    P3: { label: 'P3 Medium', cls: 'bg-sky-50 text-sky-700 border-sky-200 font-semibold' },
    P4: { label: 'P4 Low', cls: 'bg-slate-100 text-slate-600 border-slate-200 font-semibold' },
    high: { label: 'High', cls: 'bg-amber-50 text-amber-700 border-amber-200' },
    medium: { label: 'Medium', cls: 'bg-sky-50 text-sky-700 border-sky-200' },
    low: { label: 'Low', cls: 'bg-slate-100 text-slate-600 border-slate-200' },
  };
  const cfg = map[status] || {
    label: status.replace(/_/g, ' '),
    cls: 'bg-slate-100 text-slate-700 border-slate-200',
  };
  return (
    <span
      className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-xs font-medium capitalize ${cfg.cls}`}
    >
      {cfg.icon}
      {cfg.label}
    </span>
  );
}

export function ComplianceGauge({ score, size = 72 }: { score: number; size?: number }) {
  const stroke = 6;
  const radius = (size - stroke) / 2;
  const circumference = 2 * Math.PI * radius;
  const clamped = Math.max(0, Math.min(100, score));
  const offset = circumference - (clamped / 100) * circumference;
  const color =
    clamped >= 80 ? '#10B981' : clamped >= 55 ? '#F59E0B' : '#EF4444';

  return (
    <div className="relative inline-flex items-center justify-center" style={{ width: size, height: size }}>
      <svg width={size} height={size} className="-rotate-90">
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke="#E2E8F0"
          strokeWidth={stroke}
        />
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke={color}
          strokeWidth={stroke}
          strokeLinecap="round"
          strokeDasharray={circumference}
          strokeDashoffset={offset}
          className="transition-all duration-500"
        />
      </svg>
      <div className="absolute flex flex-col items-center">
        <span className="font-mono text-sm font-bold text-slate-900">{clamped}</span>
        {size >= 84 && <span className="text-[10px] font-medium text-slate-500">SCORE</span>}
      </div>
    </div>
  );
}

export function SkeletonRows({ count = 3 }: { count?: number }) {
  return (
    <div className="space-y-3">
      {Array.from({ length: count }).map((_, i) => (
        <div key={i} className="h-20 animate-pulse rounded-xl border border-slate-200 bg-white p-4">
          <div className="h-3.5 w-1/3 rounded bg-slate-200" />
          <div className="mt-3 h-3 w-2/3 rounded bg-slate-100" />
        </div>
      ))}
    </div>
  );
}

/** Lightweight safe Markdown renderer tailored for AI copilot responses (headings, bullets, bold, inline code, blockquotes). */
export function MarkdownLite({ text }: { text: string }) {
  const lines = text.split('\n');

  const renderInline = (line: string) => {
    const parts = line.split(/(\*\*[^*]+\*\*|`[^`]+`)/g);
    return parts.map((part, idx) => {
      if (part.startsWith('**') && part.endsWith('**')) {
        return (
          <strong key={idx} className="font-semibold text-slate-900">
            {part.slice(2, -2)}
          </strong>
        );
      }
      if (part.startsWith('`') && part.endsWith('`')) {
        const inner = part.slice(1, -1);
        const isCitation = inner.startsWith('[KB-') || inner.startsWith('[DOC-') || inner.startsWith('KB-') || inner.startsWith('DOC-');
        return (
          <code
            key={idx}
            className={
              isCitation
                ? 'mx-0.5 rounded bg-sky-50 px-1.5 py-0.5 text-[11px] font-semibold text-sky-700 border border-sky-200'
                : 'rounded bg-slate-100 px-1.5 py-0.5 text-xs text-slate-800'
            }
          >
            {inner}
          </code>
        );
      }
      return <React.Fragment key={idx}>{part}</React.Fragment>;
    });
  };

  return (
    <div className="space-y-1.5 text-sm leading-relaxed text-slate-700">
      {lines.map((raw, idx) => {
        const line = raw.trimEnd();
        if (!line.trim()) return <div key={idx} className="h-1" />;
        if (line.trim() === '---') return <hr key={idx} className="my-2 border-slate-200" />;
        if (line.startsWith('### ')) {
          return (
            <h4 key={idx} className="pt-1.5 text-sm font-bold text-slate-900">
              {renderInline(line.slice(4))}
            </h4>
          );
        }
        if (line.startsWith('## ')) {
          return (
            <h3 key={idx} className="pt-2 text-base font-bold text-slate-900">
              {renderInline(line.slice(3))}
            </h3>
          );
        }
        if (line.startsWith('> ')) {
          return (
            <div
              key={idx}
              className="mt-2 rounded-lg border-l-3 border-amber-400 bg-amber-50/70 px-3 py-2 text-xs text-amber-900"
            >
              {renderInline(line.slice(2))}
            </div>
          );
        }
        if (line.trimStart().startsWith('- ')) {
          const indent = line.startsWith('  ') ? 'pl-5' : 'pl-2';
          return (
            <div key={idx} className={`flex gap-2 ${indent}`}>
              <span className="mt-2 h-1.5 w-1.5 shrink-0 rounded-full bg-sky-500" />
              <span>{renderInline(line.trimStart().slice(2))}</span>
            </div>
          );
        }
        if (/^\d+\.\s/.test(line.trimStart())) {
          const m = line.trimStart().match(/^(\d+\.)\s(.*)$/);
          if (m) {
            return (
              <div key={idx} className="flex gap-2 pl-1">
                <span className="font-mono text-xs font-semibold text-sky-700 pt-0.5">{m[1]}</span>
                <span>{renderInline(m[2])}</span>
              </div>
            );
          }
        }
        return <p key={idx}>{renderInline(line)}</p>;
      })}
    </div>
  );
}
