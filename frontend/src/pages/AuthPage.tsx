import React, { useState } from 'react';
import {
  ArrowRight,
  Car,
  CheckCircle2,
  FileScan,
  ShieldCheck,
  Sparkles,
  Users,
  UserCheck,
  UserPlus,
} from 'lucide-react';
import { api } from '../api';
import type { AuthResponse, PersonaType } from '../types';

interface Props {
  onAuthSuccess: (auth: AuthResponse) => void;
}

const PERSONA_DEMOS: {
  persona: PersonaType;
  name: string;
  role: string;
  cars: string;
  highlight: string;
  icon: React.ReactNode;
}[] = [
  {
    persona: 'multi_vehicle_household',
    name: 'Priya Sharma',
    role: 'Multi-Vehicle Household',
    cars: '3 Cars (Creta, Nexon.ev, Honda City)',
    highlight: 'Expired insurance alert, 6d PUC expiry, EV exemption & family fleet view',
    icon: <Users className="h-5 w-5 text-sky-400" />,
  },
  {
    persona: 'first_time_owner',
    name: 'Aarav Mehta',
    role: 'First-Time Car Owner',
    cars: '1 Car (2025 Maruti Baleno AGS)',
    highlight: 'Guided 30-day checklists, plain-English insurance tips & 5k inspection',
    icon: <UserPlus className="h-5 w-5 text-emerald-400" />,
  },
  {
    persona: 'regular_owner',
    name: 'Rohan Kulkarni',
    role: 'Regular Vehicle Owner',
    cars: '1 Car (2023 VW Virtus GT DSG)',
    highlight: 'Upcoming PUC & insurance renewal, DSG maintenance log & claim ROI',
    icon: <UserCheck className="h-5 w-5 text-indigo-400" />,
  },
];

export default function AuthPage({ onAuthSuccess }: Props) {
  const [mode, setMode] = useState<'login' | 'register'>('login');
  const [email, setEmail] = useState('priya.sharma@demo.autoassist.ai');
  const [password, setPassword] = useState('AutoAssist@2026');
  const [fullName, setFullName] = useState('');
  const [city, setCity] = useState('Bengaluru');
  const [persona, setPersona] = useState<PersonaType>('first_time_owner');
  const [loading, setLoading] = useState(false);
  const [demoLoading, setDemoLoading] = useState<string | null>(null);
  const [error, setError] = useState('');

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      const auth =
        mode === 'login'
          ? await api.login({ email, password })
          : await api.register({
              email,
              password,
              full_name: fullName,
              persona,
              city,
              ownership_goals: ['track_insurance_puc', 'maintenance_budgeting'],
            });
      onAuthSuccess(auth);
    } catch (err: any) {
      setError(err.message || 'Authentication failed.');
    } finally {
      setLoading(false);
    }
  };

  const handleDemo = async (p: PersonaType) => {
    setError('');
    setDemoLoading(p);
    try {
      const auth = await api.demoLogin(p);
      onAuthSuccess(auth);
    } catch (err: any) {
      setError(err.message || 'Demo login failed.');
    } finally {
      setDemoLoading(null);
    }
  };

  return (
    <div className="min-h-screen grid lg:grid-cols-12 bg-slate-950">
      {/* Left Brand Showcase */}
      <div className="lg:col-span-7 relative flex flex-col justify-between p-8 lg:p-14 text-white overflow-hidden">
        <div
          className="pointer-events-none absolute inset-0 opacity-35"
          style={{
            background:
              'radial-gradient(circle at 18% 20%, rgba(14,165,233,0.45), transparent 45%), radial-gradient(circle at 82% 80%, rgba(16,185,129,0.28), transparent 45%)',
          }}
        />
        <div className="relative z-10">
          <div className="inline-flex items-center gap-2.5">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-sky-500 text-white shadow-lg shadow-sky-500/30">
              <Car className="h-5 w-5" />
            </div>
            <div>
              <span className="text-xl font-extrabold tracking-tight">AutoAssist AI</span>
              <span className="ml-2 rounded-full border border-sky-400/30 bg-sky-500/15 px-2.5 py-0.5 text-[11px] font-semibold text-sky-300">
                Ownership Copilot
              </span>
            </div>
          </div>

          <h1 className="mt-10 max-w-xl text-4xl font-extrabold leading-tight tracking-tight lg:text-5xl">
            Every vehicle document, renewal, and answer—in one{' '}
            <span className="text-sky-400">intelligent copilot.</span>
          </h1>
          <p className="mt-4 max-w-lg text-base leading-relaxed text-slate-300">
            Track insurance & PUC expiries via automated OCR, ask grounded questions about your own
            vehicles, automate renewal schedules, and inspect live Product Analytics, AI Evals, and A/B Experiments.
          </p>

          <div className="mt-8 grid sm:grid-cols-3 gap-3 max-w-2xl">
            <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
              <Sparkles className="h-5 w-5 text-sky-400" />
              <div className="mt-2 text-sm font-bold">Grounded RAG Copilot</div>
              <div className="mt-1 text-xs text-slate-400">
                Cites your uploaded PDFs & curated automotive SOPs with strict legal guardrails.
              </div>
            </div>
            <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
              <FileScan className="h-5 w-5 text-emerald-400" />
              <div className="mt-2 text-sm font-bold">OCR Vault & Auto-Alerts</div>
              <div className="mt-1 text-xs text-slate-400">
                Extracts policy numbers, IDV, and expiry dates to schedule proactive reminders.
              </div>
            </div>
            <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
              <ShieldCheck className="h-5 w-5 text-amber-400" />
              <div className="mt-2 text-sm font-bold">Analytics, Evals & A/B</div>
              <div className="mt-1 text-xs text-slate-400">
                PostgreSQL + Pandas + SciPy KPIs, Baseline vs RAG evals, and 3 statistical experiments.
              </div>
            </div>
          </div>

          {/* One-Click Persona Explorer */}
          <div className="mt-10">
            <div className="text-xs font-semibold uppercase tracking-wider text-slate-400">
              Instant One-Click Persona Demos (Pre-seeded PostgreSQL Profiles)
            </div>
            <div className="mt-3 grid sm:grid-cols-3 gap-3">
              {PERSONA_DEMOS.map((d) => (
                <button
                  key={d.persona}
                  type="button"
                  disabled={demoLoading !== null}
                  onClick={() => handleDemo(d.persona)}
                  className="group text-left rounded-xl border border-slate-800 bg-slate-900/80 p-4 transition hover:border-sky-500/60 hover:bg-slate-900 cursor-pointer disabled:opacity-60"
                >
                  <div className="flex items-center justify-between">
                    {d.icon}
                    <span className="text-[11px] font-semibold text-sky-400 group-hover:translate-x-0.5 transition">
                      {demoLoading === d.persona ? 'Entering...' : 'Launch →'}
                    </span>
                  </div>
                  <div className="mt-2.5 text-sm font-bold text-white">{d.role}</div>
                  <div className="text-xs font-medium text-slate-300">{d.name}</div>
                  <div className="mt-1 text-[11px] text-sky-300/90">{d.cars}</div>
                  <div className="mt-1.5 text-[11px] leading-snug text-slate-400">{d.highlight}</div>
                </button>
              ))}
            </div>
          </div>
        </div>

        <div className="relative z-10 mt-8 rounded-lg border border-slate-800 bg-slate-900/60 px-4 py-2.5 text-xs text-slate-400">
          <strong className="text-slate-200">Transparency Notice:</strong> Government Vahan/Parivahan checks,
          insurer feeds, and human support queues are clearly labelled simulated workflows. Without API keys,
          the Copilot runs in labelled Grounded Demo AI Mode.
        </div>
      </div>

      {/* Right Auth Card */}
      <div className="lg:col-span-5 flex items-center justify-center bg-slate-50 p-6 lg:p-12">
        <div className="w-full max-w-md rounded-2xl border border-slate-200 bg-white p-8 shadow-xl shadow-slate-900/5">
          <div className="flex rounded-xl bg-slate-100 p-1">
            <button
              type="button"
              onClick={() => {
                setMode('login');
                setError('');
              }}
              className={`flex-1 rounded-lg py-2 text-sm font-semibold transition cursor-pointer ${
                mode === 'login' ? 'bg-white text-slate-900 shadow-xs' : 'text-slate-500 hover:text-slate-800'
              }`}
            >
              Sign In
            </button>
            <button
              type="button"
              onClick={() => {
                setMode('register');
                setError('');
              }}
              className={`flex-1 rounded-lg py-2 text-sm font-semibold transition cursor-pointer ${
                mode === 'register' ? 'bg-white text-slate-900 shadow-xs' : 'text-slate-500 hover:text-slate-800'
              }`}
            >
              Create Account
            </button>
          </div>

          <h2 className="mt-6 text-2xl font-bold text-slate-900">
            {mode === 'login' ? 'Welcome back' : 'Start your personalized garage'}
          </h2>
          <p className="mt-1 text-sm text-slate-500">
            {mode === 'login'
              ? 'Sign in with a demo account or your registered email.'
              : 'Register to experience the Vehicle-Personalized Onboarding wizard.'}
          </p>

          {error && (
            <div className="mt-4 rounded-xl border border-red-200 bg-red-50 px-3.5 py-2.5 text-xs font-medium text-red-700">
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="mt-6 space-y-4">
            {mode === 'register' && (
              <>
                <div>
                  <label className="block text-xs font-semibold text-slate-700">Full Name</label>
                  <input
                    required
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                    placeholder="e.g., Ananya Verma"
                    className="mt-1 w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm outline-none focus:border-sky-500 focus:ring-2 focus:ring-sky-500/20"
                  />
                </div>
                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="block text-xs font-semibold text-slate-700">Owner Persona</label>
                    <select
                      value={persona}
                      onChange={(e) => setPersona(e.target.value as PersonaType)}
                      className="mt-1 w-full rounded-xl border border-slate-300 bg-white px-3 py-2.5 text-sm outline-none focus:border-sky-500"
                    >
                      <option value="first_time_owner">First-Time Owner</option>
                      <option value="regular_owner">Regular Owner</option>
                      <option value="multi_vehicle_household">Multi-Vehicle Household</option>
                    </select>
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-slate-700">City</label>
                    <input
                      value={city}
                      onChange={(e) => setCity(e.target.value)}
                      className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2.5 text-sm outline-none focus:border-sky-500"
                    />
                  </div>
                </div>
              </>
            )}

            <div>
              <label className="block text-xs font-semibold text-slate-700">Email Address</label>
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@example.com"
                className="mt-1 w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm outline-none focus:border-sky-500 focus:ring-2 focus:ring-sky-500/20"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700">Password</label>
              <input
                type="password"
                required
                minLength={6}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="mt-1 w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm outline-none focus:border-sky-500 focus:ring-2 focus:ring-sky-500/20"
              />
            </div>

            <button
              type="submit"
              disabled={loading}
              className="w-full inline-flex items-center justify-center gap-2 rounded-xl bg-slate-900 px-4 py-3 text-sm font-semibold text-white transition hover:bg-sky-600 cursor-pointer disabled:opacity-60"
            >
              {loading ? 'Please wait...' : mode === 'login' ? 'Sign In to Copilot' : 'Create Account & Personalize'}
              <ArrowRight className="h-4 w-4" />
            </button>
          </form>

          {mode === 'login' && (
            <div className="mt-5 rounded-xl border border-slate-200 bg-slate-50 p-3.5 text-xs text-slate-600">
              <div className="flex items-center gap-1.5 font-semibold text-slate-800">
                <CheckCircle2 className="h-3.5 w-3.5 text-emerald-600" />
                Default Demo Credentials
              </div>
              <div className="mt-1 font-mono text-[11px]">
                priya.sharma@demo.autoassist.ai / AutoAssist@2026
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
