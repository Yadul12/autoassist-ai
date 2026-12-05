import React, { useEffect, useRef, useState } from 'react';
import {
  BookOpen,
  Bot,
  Car,
  CheckCircle2,
  Clock,
  Headset,
  Plus,
  Send,
  ShieldCheck,
  Sparkles,
  ThumbsDown,
  ThumbsUp,
  Trash2,
  User as UserIcon,
} from 'lucide-react';
import { api } from '../api';
import { MarkdownLite } from '../components/ui';
import type {
  AIStatus,
  ChatMessage,
  ConversationDetail,
  ConversationSummary,
  SuggestedAction,
  VehicleSummary,
} from '../types';

interface Props {
  initialPrompt?: string;
  initialVehicleId?: string;
  onConsumeInitial?: () => void;
  onNavigate: (tab: string, ctx?: any) => void;
  onToast: (msg: string) => void;
}

export default function CopilotPage({
  initialPrompt,
  initialVehicleId,
  onConsumeInitial,
  onNavigate,
  onToast,
}: Props) {
  const [aiStatus, setAiStatus] = useState<AIStatus | null>(null);
  const [vehicles, setVehicles] = useState<VehicleSummary[]>([]);
  const [selectedVehicleId, setSelectedVehicleId] = useState<string>(initialVehicleId || '');
  const [conversations, setConversations] = useState<ConversationSummary[]>([]);
  const [activeConv, setActiveConv] = useState<ConversationDetail | null>(null);
  const [prompts, setPrompts] = useState<string[]>([]);
  const [input, setInput] = useState('');
  const [sending, setSending] = useState(false);
  const [loading, setLoading] = useState(true);
  const bottomRef = useRef<HTMLDivElement | null>(null);

  const loadInitial = async () => {
    setLoading(true);
    try {
      const [status, vList, convs] = await Promise.all([
        api.getAiStatus(),
        api.listVehicles(),
        api.listConversations(),
      ]);
      setAiStatus(status);
      setVehicles(vList);
      setConversations(convs);

      const vid = initialVehicleId || vList[0]?.id || '';
      setSelectedVehicleId(vid);
      const sp = await api.getSuggestedPrompts(vid || undefined);
      setPrompts(sp.prompts);

      if (initialPrompt) {
        const created = await api.createConversation(vid || null, initialPrompt.slice(0, 60));
        setActiveConv(created);
        onConsumeInitial?.();
        await sendPromptToConv(created.id, initialPrompt, vid || null);
      } else if (convs.length > 0) {
        const detail = await api.getConversation(convs[0].id);
        setActiveConv(detail);
      }
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadInitial();
  }, []);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [activeConv?.messages.length, sending]);

  const handleVehicleChange = async (vid: string) => {
    setSelectedVehicleId(vid);
    const sp = await api.getSuggestedPrompts(vid || undefined);
    setPrompts(sp.prompts);
  };

  const handleNewChat = async () => {
    const created = await api.createConversation(selectedVehicleId || null);
    setActiveConv(created);
    const convs = await api.listConversations();
    setConversations(convs);
  };

  const handleSelectConv = async (id: string) => {
    const detail = await api.getConversation(id);
    setActiveConv(detail);
    if (detail.vehicle_id) setSelectedVehicleId(detail.vehicle_id);
  };

  const handleDeleteConv = async (id: string, e: React.MouseEvent) => {
    e.stopPropagation();
    await api.deleteConversation(id);
    const convs = await api.listConversations();
    setConversations(convs);
    if (activeConv?.id === id) {
      if (convs.length > 0) {
        setActiveConv(await api.getConversation(convs[0].id));
      } else {
        setActiveConv(null);
      }
    }
  };

  const sendPromptToConv = async (convId: string, text: string, vid: string | null) => {
    setSending(true);
    try {
      const res = await api.sendMessage(convId, text, vid);
      setActiveConv((prev) =>
        prev && prev.id === convId
          ? {
              ...prev,
              title: res.conversation_title,
              messages: [...prev.messages, res.user_message, res.assistant_message],
            }
          : prev
      );
      const convs = await api.listConversations();
      setConversations(convs);
    } catch (e: any) {
      onToast(e.message || 'Failed to send message.');
    } finally {
      setSending(false);
    }
  };

  const handleSend = async (textOverride?: string) => {
    const text = (textOverride ?? input).trim();
    if (!text || sending) return;
    setInput('');
    let convId = activeConv?.id;
    if (!convId) {
      const created = await api.createConversation(selectedVehicleId || null, text.slice(0, 60));
      setActiveConv(created);
      convId = created.id;
    }
    await sendPromptToConv(convId, text, selectedVehicleId || null);
  };

  const handleAction = async (action: SuggestedAction) => {
    try {
      if (action.type === 'create_reminder') {
        await api.createReminder(action.payload);
        onToast(`Reminder created: ${action.payload.title}`);
      } else if (action.type === 'navigate') {
        const route = String(action.payload?.route || '/documents').replace('/', '');
        onNavigate(route);
      } else if (action.type === 'escalate_support') {
        const ticket = await api.createTicket({
          subject: action.payload?.subject || 'Copilot Escalated Support Case',
          description: `Escalated directly from AutoAssist Copilot conversation (${activeConv?.title || 'Chat'}).`,
          vehicle_id: action.payload?.vehicle_id || selectedVehicleId || null,
          conversation_id: activeConv?.id || null,
          auto_escalate: true,
        });
        onToast(`Escalated to Simulated Support Queue (${ticket.ticket_code})`);
        onNavigate('support');
      }
    } catch (e: any) {
      onToast(e.message || 'Action failed.');
    }
  };

  const handleFeedback = async (msg: ChatMessage, helpful: boolean) => {
    try {
      const updated = await api.submitFeedback(msg.id, helpful, helpful ? 5 : 2, helpful);
      setActiveConv((prev) =>
        prev
          ? { ...prev, messages: prev.messages.map((m) => (m.id === msg.id ? updated : m)) }
          : prev
      );
      onToast(helpful ? 'Thanks! Logged positive CSAT & query resolution.' : 'Feedback captured to improve RAG quality.');
    } catch (e: any) {
      onToast(e.message || 'Could not submit feedback.');
    }
  };

  return (
    <div className="grid lg:grid-cols-12 gap-5 h-[calc(100vh-8.5rem)] min-h-[600px]">
      {/* Left Conversation History Rail */}
      <div className="lg:col-span-3 flex flex-col rounded-2xl border border-slate-200 bg-white overflow-hidden">
        <div className="p-4 border-b border-slate-100 flex items-center justify-between">
          <div>
            <h2 className="text-sm font-bold text-slate-900">Conversations</h2>
            <p className="text-[11px] text-slate-500">Persistent vehicle threads</p>
          </div>
          <button
            onClick={handleNewChat}
            className="inline-flex items-center gap-1 rounded-lg bg-slate-900 px-2.5 py-1.5 text-xs font-semibold text-white hover:bg-sky-600 transition cursor-pointer"
          >
            <Plus className="h-3.5 w-3.5" />
            New
          </button>
        </div>

        <div className="flex-1 overflow-y-auto p-2.5 space-y-1.5">
          {conversations.map((c) => {
            const active = activeConv?.id === c.id;
            return (
              <div
                key={c.id}
                onClick={() => handleSelectConv(c.id)}
                className={`group flex items-start justify-between gap-2 rounded-xl p-3 transition cursor-pointer ${
                  active ? 'bg-sky-50 border border-sky-200' : 'hover:bg-slate-50 border border-transparent'
                }`}
              >
                <div className="min-w-0">
                  <div className={`truncate text-xs font-bold ${active ? 'text-sky-900' : 'text-slate-800'}`}>
                    {c.title}
                  </div>
                  <div className="mt-0.5 truncate text-[11px] text-slate-500">{c.last_message_preview}</div>
                  <div className="mt-1 text-[10px] font-mono text-slate-400">{c.message_count} msgs</div>
                </div>
                <button
                  onClick={(e) => handleDeleteConv(c.id, e)}
                  className="opacity-0 group-hover:opacity-100 rounded p-1 text-slate-400 hover:text-red-600 cursor-pointer"
                >
                  <Trash2 className="h-3.5 w-3.5" />
                </button>
              </div>
            );
          })}
          {!loading && conversations.length === 0 && (
            <div className="p-4 text-center text-xs text-slate-500">No threads yet. Ask a question to begin.</div>
          )}
        </div>
      </div>

      {/* Main Conversational Copilot Workspace */}
      <div className="lg:col-span-9 flex flex-col rounded-2xl border border-slate-200 bg-white overflow-hidden">
        {/* Copilot Header Bar */}
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 bg-slate-50/70 px-5 py-3.5">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-slate-900 text-sky-400">
              <Bot className="h-5 w-5" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h1 className="text-sm font-bold text-slate-900">AutoAssist RAG Copilot</h1>
                {aiStatus && (
                  <span
                    className={`rounded-full px-2.5 py-0.5 text-[10px] font-semibold border ${
                      aiStatus.is_demo_fallback
                        ? 'bg-amber-50 text-amber-800 border-amber-200'
                        : 'bg-emerald-50 text-emerald-700 border-emerald-200'
                    }`}
                  >
                    {aiStatus.is_demo_fallback ? 'Demo AI Mode (Grounded RAG)' : aiStatus.label}
                  </span>
                )}
              </div>
              <p className="text-[11px] text-slate-500">
                Grounded in your vehicle docs + curated automotive KB with legal & regulatory guardrails
              </p>
            </div>
          </div>

          {/* Active Vehicle Context Selector */}
          <div className="flex items-center gap-2">
            <Car className="h-4 w-4 text-slate-500" />
            <select
              value={selectedVehicleId}
              onChange={(e) => handleVehicleChange(e.target.value)}
              className="rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs font-semibold text-slate-700 outline-none focus:border-sky-500"
            >
              <option value="">All Garage Vehicles</option>
              {vehicles.map((v) => (
                <option key={v.id} value={v.id}>
                  {v.nickname} ({v.registration_number})
                </option>
              ))}
            </select>
          </div>
        </div>

        {/* Message Stream */}
        <div className="flex-1 overflow-y-auto p-5 space-y-5 bg-slate-50/40">
          {(!activeConv || activeConv.messages.length === 0) && (
            <div className="mx-auto max-w-2xl py-6 text-center">
              <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-2xl bg-sky-100 text-sky-600">
                <Sparkles className="h-6 w-6" />
              </div>
              <h3 className="mt-3 text-lg font-bold text-slate-900">
                Ask your car ownership copilot anything
              </h3>
              <p className="mt-1 text-xs text-slate-500">
                I automatically inspect your uploaded documents, expiry dates, service history, and verified ownership procedures.
              </p>
              <div className="mt-5 grid sm:grid-cols-2 gap-2.5 text-left">
                {prompts.map((p, idx) => (
                  <button
                    key={idx}
                    onClick={() => handleSend(p)}
                    className="rounded-xl border border-slate-200 bg-white p-3.5 text-xs font-medium text-slate-700 hover:border-sky-400 hover:bg-sky-50/40 transition cursor-pointer"
                  >
                    {p}
                  </button>
                ))}
              </div>
            </div>
          )}

          {activeConv?.messages.map((m) => (
            <div key={m.id} className={`flex gap-3 ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}>
              {m.role === 'assistant' && (
                <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-slate-900 text-sky-400 mt-1">
                  <Bot className="h-4 w-4" />
                </div>
              )}

              <div
                className={`max-w-3xl rounded-2xl px-4 py-3.5 ${
                  m.role === 'user'
                    ? 'bg-slate-900 text-white text-sm'
                    : 'bg-white border border-slate-200 shadow-2xs w-full'
                }`}
              >
                {m.role === 'user' ? (
                  <p className="whitespace-pre-wrap">{m.content}</p>
                ) : (
                  <div>
                    {/* Telemetry Metadata Strip */}
                    <div className="mb-2.5 flex flex-wrap items-center gap-2 border-b border-slate-100 pb-2 text-[11px]">
                      <span className="rounded-md bg-slate-100 px-2 py-0.5 font-semibold text-slate-700">
                        {m.category || 'Automotive Copilot'}
                      </span>
                      <span className="inline-flex items-center gap-1 rounded-md bg-emerald-50 px-2 py-0.5 font-mono text-emerald-700 border border-emerald-200">
                        <ShieldCheck className="h-3 w-3" />
                        Grounded {Math.round((m.groundedness_score || 0) * 100)}%
                      </span>
                      <span className="inline-flex items-center gap-1 font-mono text-slate-500">
                        <Clock className="h-3 w-3" />
                        {m.latency_ms}ms
                      </span>
                      <span className="ml-auto rounded bg-slate-50 px-1.5 py-0.5 font-mono text-[10px] text-slate-500">
                        {m.provider_used === 'demo_fallback' ? 'demo_rag' : m.provider_used}
                      </span>
                    </div>

                    <MarkdownLite text={m.content} />

                    {/* Grounding Sources */}
                    {m.sources && m.sources.length > 0 && (
                      <div className="mt-3.5 rounded-xl border border-slate-200 bg-slate-50/80 p-3">
                        <div className="flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-wider text-slate-500">
                          <BookOpen className="h-3.5 w-3.5 text-sky-600" />
                          Verified Source References ({m.sources.length})
                        </div>
                        <div className="mt-2 grid sm:grid-cols-2 gap-2">
                          {m.sources.map((s, idx) => (
                            <div key={idx} className="rounded-lg border border-slate-200 bg-white px-2.5 py-2 text-xs">
                              <div className="flex items-center justify-between gap-2">
                                <span className="font-mono text-[10px] font-bold text-sky-700">{s.source_id}</span>
                                <span className="text-[10px] uppercase text-slate-400">
                                  {s.source_type === 'user_document' ? 'Your Doc' : 'KB Article'}
                                </span>
                              </div>
                              <div className="mt-0.5 font-semibold text-slate-800 line-clamp-1">{s.title}</div>
                              <div className="mt-0.5 text-[11px] text-slate-500 line-clamp-2">{s.excerpt}</div>
                            </div>
                          ))}
                        </div>
                      </div>
                    )}

                    {/* Actionable Recommendations */}
                    {m.suggested_actions && m.suggested_actions.length > 0 && (
                      <div className="mt-3 flex flex-wrap gap-2">
                        {m.suggested_actions.map((act, idx) => (
                          <button
                            key={idx}
                            onClick={() => handleAction(act)}
                            className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold transition cursor-pointer ${
                              act.type === 'escalate_support'
                                ? 'border border-amber-300 bg-amber-50 text-amber-800 hover:bg-amber-100'
                                : 'bg-sky-600 text-white hover:bg-sky-700'
                            }`}
                          >
                            {act.type === 'escalate_support' ? (
                              <Headset className="h-3.5 w-3.5" />
                            ) : (
                              <Sparkles className="h-3.5 w-3.5" />
                            )}
                            {act.label}
                          </button>
                        ))}
                      </div>
                    )}

                    {/* Resolution & CSAT Feedback */}
                    <div className="mt-3 flex items-center justify-between border-t border-slate-100 pt-2.5 text-xs text-slate-500">
                      <span>Did this resolve your question?</span>
                      {m.feedback_helpful !== null ? (
                        <span className="inline-flex items-center gap-1 font-semibold text-emerald-700">
                          <CheckCircle2 className="h-3.5 w-3.5" />
                          Feedback recorded ({m.feedback_rating}/5)
                        </span>
                      ) : (
                        <div className="flex items-center gap-1.5">
                          <button
                            onClick={() => handleFeedback(m, true)}
                            className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-2.5 py-1 text-xs hover:border-emerald-400 hover:bg-emerald-50 hover:text-emerald-700 cursor-pointer"
                          >
                            <ThumbsUp className="h-3.5 w-3.5" />
                            Resolved
                          </button>
                          <button
                            onClick={() => handleFeedback(m, false)}
                            className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-2.5 py-1 text-xs hover:border-rose-400 hover:bg-rose-50 hover:text-rose-700 cursor-pointer"
                          >
                            <ThumbsDown className="h-3.5 w-3.5" />
                            Needs Help
                          </button>
                        </div>
                      )}
                    </div>
                  </div>
                )}
              </div>

              {m.role === 'user' && (
                <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-sky-100 text-sky-700 mt-1">
                  <UserIcon className="h-4 w-4" />
                </div>
              )}
            </div>
          ))}

          {sending && (
            <div className="flex items-center gap-3">
              <div className="flex h-8 w-8 items-center justify-center rounded-xl bg-slate-900 text-sky-400">
                <Bot className="h-4 w-4 animate-pulse" />
              </div>
              <div className="rounded-2xl border border-slate-200 bg-white px-4 py-3 text-xs text-slate-500">
                Retrieving vehicle documents & checking automotive knowledge base...
              </div>
            </div>
          )}
          <div ref={bottomRef} />
        </div>

        {/* Suggested Prompts Strip & Composer */}
        <div className="border-t border-slate-200 bg-white p-3.5">
          {activeConv && activeConv.messages.length > 0 && (
            <div className="mb-2.5 flex gap-2 overflow-x-auto pb-1">
              {prompts.slice(0, 3).map((p, i) => (
                <button
                  key={i}
                  onClick={() => handleSend(p)}
                  className="shrink-0 rounded-full border border-slate-200 bg-slate-50 px-3 py-1 text-[11px] font-medium text-slate-600 hover:border-sky-400 hover:text-sky-700 transition cursor-pointer"
                >
                  {p}
                </button>
              ))}
            </div>
          )}
          <form
            onSubmit={(e) => {
              e.preventDefault();
              handleSend();
            }}
            className="flex gap-2"
          >
            <input
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask about policy renewals, PUC validity, warning lights, RTO forms, or service schedules..."
              className="flex-1 rounded-xl border border-slate-300 px-4 py-2.5 text-sm outline-none focus:border-sky-500 focus:ring-2 focus:ring-sky-500/20"
            />
            <button
              type="submit"
              disabled={!input.trim() || sending}
              className="inline-flex items-center gap-1.5 rounded-xl bg-slate-900 px-5 py-2.5 text-sm font-semibold text-white hover:bg-sky-600 transition disabled:opacity-50 cursor-pointer"
            >
              <Send className="h-4 w-4" />
              Send
            </button>
          </form>
        </div>
      </div>
    </div>
  );
}
