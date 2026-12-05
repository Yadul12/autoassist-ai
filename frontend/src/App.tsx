import React, { useEffect, useState } from 'react';
import {
  BarChart3,
  Bell,
  Car,
  FileScan,
  FlaskConical,
  GitBranch,
  Headset,
  LayoutDashboard,
  LogOut,
  Menu,
  MessageSquareText,
  SlidersHorizontal,
  Sparkles,
  X,
} from 'lucide-react';
import { api, getStoredToken, setStoredToken } from './api';
import AuthPage from './pages/AuthPage';
import OnboardingModal from './pages/OnboardingModal';
import OverviewPage from './pages/OverviewPage';
import CopilotPage from './pages/CopilotPage';
import VehiclesPage from './pages/VehiclesPage';
import DocumentsPage from './pages/DocumentsPage';
import RemindersPage from './pages/RemindersPage';
import SupportPage from './pages/SupportPage';
import AnalyticsPage from './pages/AnalyticsPage';
import EvaluationPage from './pages/EvaluationPage';
import ExperimentsPage from './pages/ExperimentsPage';
import type { AIStatus, AuthResponse, NotificationItem, User } from './types';

type TabKey =
  | 'overview'
  | 'copilot'
  | 'vehicles'
  | 'documents'
  | 'reminders'
  | 'support'
  | 'analytics'
  | 'evaluation'
  | 'experiments';

const NAV_GROUPS: {
  label: string;
  items: { key: TabKey; label: string; icon: React.ReactNode }[];
}[] = [
  {
    label: 'Car Ownership Copilot',
    items: [
      { key: 'overview', label: 'Overview', icon: <LayoutDashboard className="h-4 w-4" /> },
      { key: 'copilot', label: 'AI Copilot', icon: <MessageSquareText className="h-4 w-4" /> },
      { key: 'vehicles', label: 'My Vehicles', icon: <Car className="h-4 w-4" /> },
      { key: 'documents', label: 'Documents & OCR', icon: <FileScan className="h-4 w-4" /> },
      { key: 'reminders', label: 'Smart Reminders', icon: <Bell className="h-4 w-4" /> },
      { key: 'support', label: 'Support Desk', icon: <Headset className="h-4 w-4" /> },
    ],
  },
  {
    label: 'AI Product & Science',
    items: [
      { key: 'analytics', label: 'Product Analytics', icon: <BarChart3 className="h-4 w-4" /> },
      { key: 'evaluation', label: 'AI Evaluation', icon: <FlaskConical className="h-4 w-4" /> },
      { key: 'experiments', label: 'A/B Experiments', icon: <GitBranch className="h-4 w-4" /> },
    ],
  },
];

export default function App() {
  const [user, setUser] = useState<User | null>(null);
  const [authChecked, setAuthChecked] = useState(false);
  const [activeTab, setActiveTab] = useState<TabKey>('overview');
  const [navContext, setNavContext] = useState<any>({});
  const [showOnboarding, setShowOnboarding] = useState(false);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [notifOpen, setNotifOpen] = useState(false);
  const [notifications, setNotifications] = useState<NotificationItem[]>([]);
  const [aiStatus, setAiStatus] = useState<AIStatus | null>(null);
  const [toast, setToast] = useState<string | null>(null);

  const showToast = (msg: string) => {
    setToast(msg);
    setTimeout(() => {
      setToast((curr) => (curr === msg ? null : curr));
    }, 4200);
  };

  const refreshHeaderData = async () => {
    try {
      const [notifs, status] = await Promise.all([api.getNotifications(), api.getAiStatus()]);
      setNotifications(notifs.alerts || []);
      setAiStatus(status);
    } catch {
      // ignore if logged out
    }
  };

  useEffect(() => {
    const token = getStoredToken();
    if (!token) {
      setAuthChecked(true);
      return;
    }
    api
      .me()
      .then((u) => {
        setUser(u);
        if (!u.onboarding_completed) setShowOnboarding(true);
        refreshHeaderData();
      })
      .catch(() => {
        setStoredToken(null);
      })
      .finally(() => setAuthChecked(true));
  }, []);

  const handleAuthSuccess = (auth: AuthResponse) => {
    setStoredToken(auth.access_token);
    setUser(auth.user);
    setActiveTab('overview');
    if (!auth.user.onboarding_completed) {
      setShowOnboarding(true);
    }
    refreshHeaderData();
  };

  const handleLogout = () => {
    setStoredToken(null);
    setUser(null);
    setNotifications([]);
    setShowOnboarding(false);
  };

  const navigate = (tab: string, context: any = {}) => {
    setNavContext(context);
    setActiveTab(tab as TabKey);
    setMobileMenuOpen(false);
    setNotifOpen(false);
    refreshHeaderData();
  };

  if (!authChecked) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-slate-950 text-white">
        <div className="flex items-center gap-3 text-sm font-semibold">
          <Car className="h-5 w-5 text-sky-400 animate-pulse" />
          Loading AutoAssist AI...
        </div>
      </div>
    );
  }

  if (!user) {
    return <AuthPage onAuthSuccess={handleAuthSuccess} />;
  }

  return (
    <div className="min-h-screen flex bg-slate-50 text-slate-900">
      {/* Desktop Left Carbon Navigation Rail */}
      <aside className="hidden lg:flex lg:w-64 lg:flex-col lg:fixed lg:inset-y-0 bg-slate-950 text-slate-200 border-r border-slate-800">
        <div className="flex items-center gap-2.5 px-5 py-5 border-b border-slate-800/80">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-sky-500 text-white shadow-md shadow-sky-500/20">
            <Car className="h-5 w-5" />
          </div>
          <div>
            <div className="text-base font-extrabold text-white tracking-tight">AutoAssist AI</div>
            <div className="text-[10px] font-semibold uppercase tracking-wider text-sky-400">
              Car Ownership Copilot
            </div>
          </div>
        </div>

        <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-6">
          {NAV_GROUPS.map((group) => (
            <div key={group.label}>
              <div className="px-3 mb-2 text-[10px] font-bold uppercase tracking-wider text-slate-500">
                {group.label}
              </div>
              <div className="space-y-1">
                {group.items.map((item) => {
                  const active = activeTab === item.key;
                  return (
                    <button
                      key={item.key}
                      onClick={() => navigate(item.key)}
                      className={`w-full flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition cursor-pointer ${
                        active
                          ? 'bg-sky-500/15 text-sky-300 border border-sky-500/30'
                          : 'text-slate-300 hover:bg-slate-900 hover:text-white border border-transparent'
                      }`}
                    >
                      {item.icon}
                      <span>{item.label}</span>
                    </button>
                  );
                })}
              </div>
            </div>
          ))}
        </nav>

        {/* Signed-in User Footer */}
        <div className="border-t border-slate-800 p-4 space-y-2.5">
          <div className="flex items-center justify-between">
            <div className="min-w-0">
              <div className="truncate text-xs font-bold text-white">{user.full_name}</div>
              <div className="truncate text-[11px] text-slate-400 capitalize">
                {user.persona.replace(/_/g, ' ')}
              </div>
            </div>
            <button
              onClick={() => setShowOnboarding(true)}
              title="Edit Persona & Onboarding Preferences"
              className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-800 hover:text-sky-400 cursor-pointer"
            >
              <SlidersHorizontal className="h-4 w-4" />
            </button>
          </div>
          <button
            onClick={handleLogout}
            className="w-full inline-flex items-center justify-center gap-2 rounded-xl border border-slate-800 bg-slate-900 px-3 py-2 text-xs font-semibold text-slate-300 hover:bg-slate-800 hover:text-white transition cursor-pointer"
          >
            <LogOut className="h-3.5 w-3.5" />
            Sign Out / Switch Persona
          </button>
        </div>
      </aside>

      {/* Mobile Drawer */}
      {mobileMenuOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div className="w-72 bg-slate-950 text-white p-4 flex flex-col justify-between">
            <div>
              <div className="flex items-center justify-between pb-4 border-b border-slate-800">
                <span className="font-extrabold text-base">AutoAssist AI</span>
                <button onClick={() => setMobileMenuOpen(false)} className="p-1 text-slate-400">
                  <X className="h-5 w-5" />
                </button>
              </div>
              <div className="mt-4 space-y-5">
                {NAV_GROUPS.map((g) => (
                  <div key={g.label}>
                    <div className="text-[10px] uppercase font-bold text-slate-500 px-2 mb-1.5">{g.label}</div>
                    {g.items.map((item) => (
                      <button
                        key={item.key}
                        onClick={() => navigate(item.key)}
                        className={`w-full flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm ${
                          activeTab === item.key ? 'bg-sky-500/20 text-sky-300' : 'text-slate-300'
                        }`}
                      >
                        {item.icon}
                        {item.label}
                      </button>
                    ))}
                  </div>
                ))}
              </div>
            </div>
            <button
              onClick={handleLogout}
              className="rounded-xl border border-slate-800 py-2 text-xs font-semibold text-slate-300"
            >
              Sign Out
            </button>
          </div>
          <div className="flex-1 bg-slate-950/60" onClick={() => setMobileMenuOpen(false)} />
        </div>
      )}

      {/* Main Content Area */}
      <div className="flex-1 lg:pl-64 flex flex-col min-w-0">
        {/* Top Bar */}
        <header className="sticky top-0 z-30 flex items-center justify-between gap-4 border-b border-slate-200 bg-white/90 backdrop-blur-md px-4 lg:px-8 py-3">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setMobileMenuOpen(true)}
              className="lg:hidden rounded-lg p-2 text-slate-600 hover:bg-slate-100"
            >
              <Menu className="h-5 w-5" />
            </button>
            {aiStatus && (
              <div
                className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-semibold ${
                  aiStatus.is_demo_fallback
                    ? 'border-amber-200 bg-amber-50 text-amber-800'
                    : 'border-emerald-200 bg-emerald-50 text-emerald-800'
                }`}
              >
                <Sparkles className="h-3.5 w-3.5" />
                <span className="hidden sm:inline">
                  {aiStatus.is_demo_fallback ? 'Demo AI Fallback Mode • Grounded RAG Active' : aiStatus.label}
                </span>
                <span className="sm:hidden">{aiStatus.is_demo_fallback ? 'Demo AI Mode' : 'Live AI'}</span>
              </div>
            )}
          </div>

          <div className="flex items-center gap-3">
            {/* Notification Center Bell */}
            <div className="relative">
              <button
                onClick={() => {
                  setNotifOpen((o) => !o);
                  refreshHeaderData();
                }}
                className="relative rounded-xl border border-slate-200 bg-white p-2 text-slate-600 hover:border-sky-400 hover:text-sky-600 transition cursor-pointer"
                aria-label="Notification Center"
              >
                <Bell className="h-4 w-4" />
                {notifications.length > 0 && (
                  <span className="absolute -top-1 -right-1 flex h-4 min-w-4 items-center justify-center rounded-full bg-red-500 px-1 font-mono text-[10px] font-bold text-white">
                    {notifications.length}
                  </span>
                )}
              </button>

              {notifOpen && (
                <div className="absolute right-0 mt-2 w-80 sm:w-96 rounded-2xl border border-slate-200 bg-white shadow-xl p-4 z-50">
                  <div className="flex items-center justify-between pb-2.5 border-b border-slate-100">
                    <h3 className="text-sm font-bold text-slate-900">Notification Center</h3>
                    <span className="text-[11px] font-mono text-slate-500">{notifications.length} alerts</span>
                  </div>
                  <div className="mt-2.5 max-h-72 overflow-y-auto space-y-2">
                    {notifications.map((n) => (
                      <div
                        key={n.id}
                        onClick={() => navigate(n.route.replace('/', ''))}
                        className="rounded-xl border border-slate-100 bg-slate-50/80 p-3 hover:border-sky-300 cursor-pointer"
                      >
                        <div className="flex items-center gap-2">
                          <span
                            className={`h-2 w-2 rounded-full ${
                              n.severity === 'critical'
                                ? 'bg-red-500'
                                : n.severity === 'warning'
                                  ? 'bg-amber-500'
                                  : 'bg-sky-500'
                            }`}
                          />
                          <span className="text-xs font-bold text-slate-900">{n.title}</span>
                        </div>
                        <div className="mt-0.5 pl-4 text-[11px] text-slate-500">{n.subtitle}</div>
                      </div>
                    ))}
                    {notifications.length === 0 && (
                      <p className="py-4 text-center text-xs text-slate-500">No urgent alerts right now.</p>
                    )}
                  </div>
                </div>
              )}
            </div>

            <button
              onClick={() => navigate('copilot')}
              className="hidden sm:inline-flex items-center gap-1.5 rounded-xl bg-slate-900 px-3.5 py-2 text-xs font-semibold text-white hover:bg-sky-600 transition cursor-pointer"
            >
              <MessageSquareText className="h-3.5 w-3.5" />
              Ask Copilot
            </button>
          </div>
        </header>

        {/* Page Outlet */}
        <main className="flex-1 p-4 lg:p-8 max-w-7xl w-full mx-auto">
          {activeTab === 'overview' && (
            <OverviewPage user={user} onNavigate={navigate} onToast={showToast} />
          )}
          {activeTab === 'copilot' && (
            <CopilotPage
              initialPrompt={navContext?.prompt}
              initialVehicleId={navContext?.vehicleId}
              onConsumeInitial={() => setNavContext({})}
              onNavigate={navigate}
              onToast={showToast}
            />
          )}
          {activeTab === 'vehicles' && (
            <VehiclesPage
              initialVehicleId={navContext?.vehicleId}
              onNavigate={navigate}
              onToast={showToast}
            />
          )}
          {activeTab === 'documents' && (
            <DocumentsPage initialVehicleId={navContext?.vehicleId} onToast={showToast} />
          )}
          {activeTab === 'reminders' && <RemindersPage onToast={showToast} />}
          {activeTab === 'support' && <SupportPage onToast={showToast} />}
          {activeTab === 'analytics' && <AnalyticsPage />}
          {activeTab === 'evaluation' && <EvaluationPage onToast={showToast} />}
          {activeTab === 'experiments' && <ExperimentsPage />}
        </main>
      </div>

      {/* Personalized Onboarding Modal */}
      {showOnboarding && (
        <OnboardingModal
          user={user}
          onComplete={(updated) => {
            setUser(updated);
            setShowOnboarding(false);
            showToast('Personalized ownership profile saved!');
            refreshHeaderData();
          }}
          onClose={user.onboarding_completed ? () => setShowOnboarding(false) : undefined}
        />
      )}

      {/* Toast Banner */}
      {toast && (
        <div className="fixed bottom-5 right-5 z-50 max-w-md rounded-xl bg-slate-900 px-4 py-3 text-xs font-semibold text-white shadow-2xl border border-slate-700 flex items-center gap-2.5">
          <Sparkles className="h-4 w-4 text-sky-400 shrink-0" />
          <span>{toast}</span>
        </div>
      )}
    </div>
  );
}
