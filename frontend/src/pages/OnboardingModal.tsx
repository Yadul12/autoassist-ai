import { useState } from 'react';
import { Car, Check, Sparkles, X } from 'lucide-react';
import { api } from '../api';
import type { PersonaType, User } from '../types';

interface Props {
  user: User;
  onComplete: (updatedUser: User) => void;
  onClose?: () => void;
}

const GOALS = [
  { id: 'track_insurance_puc', label: 'Never miss Insurance or PUC renewals' },
  { id: 'learn_car_basics', label: 'Plain-English guidance on car documents & terms' },
  { id: 'maintenance_budgeting', label: 'Preventive maintenance & service cost tracking' },
  { id: 'multi_car_calendar', label: 'Consolidated multi-vehicle family calendar' },
  { id: 'claim_readiness', label: 'Step-by-step insurance claim & roadside readiness' },
];

export default function OnboardingModal({ user, onComplete, onClose }: Props) {
  const [step, setStep] = useState(1);
  const [persona, setPersona] = useState<PersonaType>(user.persona);
  const [city, setCity] = useState(user.city || 'Bengaluru');
  const [goals, setGoals] = useState<string[]>(
    user.ownership_goals?.length ? user.ownership_goals : ['track_insurance_puc', 'maintenance_budgeting']
  );
  const [addVehicle, setAddVehicle] = useState(!user.onboarding_completed);
  const [vMake, setVMake] = useState('Hyundai');
  const [vModel, setVModel] = useState('i20');
  const [vYear, setVYear] = useState(2024);
  const [vFuel, setVFuel] = useState('Petrol');
  const [vReg, setVReg] = useState('KA 01 AB 4321');
  const [vOdo, setVOdo] = useState(8500);
  const [saving, setSaving] = useState(false);

  const toggleGoal = (id: string) => {
    setGoals((prev) => (prev.includes(id) ? prev.filter((g) => g !== id) : [...prev, id]));
  };

  const handleFinish = async () => {
    setSaving(true);
    try {
      const updated = await api.updateOnboarding({
        persona,
        city,
        ownership_goals: goals,
        onboarding_completed: true,
        onboarding_step: 3,
        vehicle: addVehicle
          ? {
              nickname: `${vMake} ${vModel}`,
              make: vMake,
              model: vModel,
              year: vYear,
              fuel_type: vFuel,
              registration_number: vReg,
              odometer_km: vOdo,
            }
          : null,
      });
      onComplete(updated);
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/60 backdrop-blur-xs p-4">
      <div className="w-full max-w-xl rounded-2xl border border-slate-200 bg-white shadow-2xl overflow-hidden">
        <div className="flex items-center justify-between bg-slate-900 px-6 py-4 text-white">
          <div className="flex items-center gap-2.5">
            <Sparkles className="h-5 w-5 text-sky-400" />
            <div>
              <h3 className="text-base font-bold">Vehicle-Personalized Onboarding</h3>
              <p className="text-xs text-slate-400">
                Step {step} of 3 • Adapts AI prompts, alerts & compliance workflows
              </p>
            </div>
          </div>
          {onClose && (
            <button onClick={onClose} className="rounded-lg p-1 text-slate-400 hover:bg-slate-800 hover:text-white cursor-pointer">
              <X className="h-5 w-5" />
            </button>
          )}
        </div>

        <div className="p-6">
          {/* Progress Bar */}
          <div className="mb-6 flex gap-2">
            {[1, 2, 3].map((s) => (
              <div
                key={s}
                className={`h-1.5 flex-1 rounded-full transition ${s <= step ? 'bg-sky-500' : 'bg-slate-200'}`}
              />
            ))}
          </div>

          {step === 1 && (
            <div className="space-y-4">
              <h4 className="text-lg font-bold text-slate-900">Which ownership profile fits you best?</h4>
              <div className="grid gap-3">
                {(
                  [
                    ['first_time_owner', 'First-Time Car Owner', 'Guided jargon-free checklists, warranty milestones & simple document setup.'],
                    ['regular_owner', 'Regular Vehicle Owner', 'Fast renewal automation, service cost tracking & quick claim decisions.'],
                    ['multi_vehicle_household', 'Multi-Vehicle Household', 'Manage 2–4 family vehicles, primary drivers & consolidated renewal deadlines.'],
                  ] as const
                ).map(([val, title, desc]) => (
                  <button
                    key={val}
                    type="button"
                    onClick={() => setPersona(val)}
                    className={`rounded-xl border p-4 text-left transition cursor-pointer ${
                      persona === val
                        ? 'border-sky-500 bg-sky-50/70 ring-2 ring-sky-500/20'
                        : 'border-slate-200 hover:border-slate-300'
                    }`}
                  >
                    <div className="font-semibold text-slate-900">{title}</div>
                    <div className="mt-0.5 text-xs text-slate-600">{desc}</div>
                  </button>
                ))}
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-700">Primary City</label>
                <input
                  value={city}
                  onChange={(e) => setCity(e.target.value)}
                  className="mt-1 w-full rounded-xl border border-slate-300 px-3.5 py-2 text-sm"
                />
              </div>
            </div>
          )}

          {step === 2 && (
            <div className="space-y-4">
              <h4 className="text-lg font-bold text-slate-900">What should AutoAssist prioritize for you?</h4>
              <div className="space-y-2.5">
                {GOALS.map((g) => {
                  const active = goals.includes(g.id);
                  return (
                    <button
                      key={g.id}
                      type="button"
                      onClick={() => toggleGoal(g.id)}
                      className={`w-full flex items-center justify-between rounded-xl border px-4 py-3 text-left text-sm transition cursor-pointer ${
                        active ? 'border-sky-500 bg-sky-50/70 font-medium text-slate-900' : 'border-slate-200 text-slate-700'
                      }`}
                    >
                      <span>{g.label}</span>
                      <span
                        className={`flex h-5 w-5 items-center justify-center rounded-md border ${
                          active ? 'border-sky-500 bg-sky-500 text-white' : 'border-slate-300'
                        }`}
                      >
                        {active && <Check className="h-3.5 w-3.5" />}
                      </span>
                    </button>
                  );
                })}
              </div>
            </div>
          )}

          {step === 3 && (
            <div className="space-y-4">
              <div className="flex items-center justify-between">
                <h4 className="text-lg font-bold text-slate-900 flex items-center gap-2">
                  <Car className="h-5 w-5 text-sky-600" />
                  Personalize with a Vehicle
                </h4>
                <label className="inline-flex items-center gap-2 text-xs font-semibold text-slate-700 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={addVehicle}
                    onChange={(e) => setAddVehicle(e.target.checked)}
                    className="rounded border-slate-300 text-sky-600"
                  />
                  Add a vehicle now
                </label>
              </div>
              {addVehicle ? (
                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="text-xs font-semibold text-slate-600">Make</label>
                    <input value={vMake} onChange={(e) => setVMake(e.target.value)} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
                  </div>
                  <div>
                    <label className="text-xs font-semibold text-slate-600">Model</label>
                    <input value={vModel} onChange={(e) => setVModel(e.target.value)} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
                  </div>
                  <div>
                    <label className="text-xs font-semibold text-slate-600">Year</label>
                    <input type="number" value={vYear} onChange={(e) => setVYear(Number(e.target.value))} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
                  </div>
                  <div>
                    <label className="text-xs font-semibold text-slate-600">Fuel Type</label>
                    <select value={vFuel} onChange={(e) => setVFuel(e.target.value)} className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm">
                      <option>Petrol</option>
                      <option>Diesel</option>
                      <option>Electric</option>
                      <option>Hybrid</option>
                      <option>CNG</option>
                    </select>
                  </div>
                  <div>
                    <label className="text-xs font-semibold text-slate-600">Registration No.</label>
                    <input value={vReg} onChange={(e) => setVReg(e.target.value)} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 font-mono text-sm uppercase" />
                  </div>
                  <div>
                    <label className="text-xs font-semibold text-slate-600">Odometer (km)</label>
                    <input type="number" value={vOdo} onChange={(e) => setVOdo(Number(e.target.value))} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
                  </div>
                </div>
              ) : (
                <div className="rounded-xl border border-slate-200 bg-slate-50 p-4 text-sm text-slate-600">
                  Your existing garage vehicles will remain intact. AutoAssist will tailor your AI Copilot
                  tone, starter checklists, and renewal reminders to your updated profile.
                </div>
              )}
            </div>
          )}

          <div className="mt-8 flex items-center justify-between border-t border-slate-100 pt-4">
            <button
              type="button"
              disabled={step === 1}
              onClick={() => setStep((s) => s - 1)}
              className="rounded-xl px-4 py-2 text-sm font-semibold text-slate-600 hover:bg-slate-100 disabled:opacity-40 cursor-pointer"
            >
              Back
            </button>
            {step < 3 ? (
              <button
                type="button"
                onClick={() => setStep((s) => s + 1)}
                className="rounded-xl bg-slate-900 px-5 py-2.5 text-sm font-semibold text-white hover:bg-sky-600 cursor-pointer"
              >
                Continue →
              </button>
            ) : (
              <button
                type="button"
                disabled={saving}
                onClick={handleFinish}
                className="rounded-xl bg-sky-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-sky-700 disabled:opacity-50 cursor-pointer"
              >
                {saving ? 'Personalizing...' : 'Save & Launch Dashboard'}
              </button>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
