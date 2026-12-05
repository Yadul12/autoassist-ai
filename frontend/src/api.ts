import type {
  AIStatus,
  AuthResponse,
  ChatMessage,
  ConversationDetail,
  ConversationSummary,
  MaintenanceRecord,
  NotificationItem,
  PersonaType,
  ReminderItem,
  SupportTicket,
  User,
  VehicleDocument,
  VehicleInsightCard,
  VehicleSummary,
} from './types';

const TOKEN_KEY = 'autoassist_jwt_token';

export function getStoredToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}

export function setStoredToken(token: string | null): void {
  if (token) {
    localStorage.setItem(TOKEN_KEY, token);
  } else {
    localStorage.removeItem(TOKEN_KEY);
  }
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getStoredToken();
  const headers = new Headers(options.headers || {});
  if (token) {
    headers.set('Authorization', `Bearer ${token}`);
  }
  if (!(options.body instanceof FormData) && !headers.has('Content-Type') && options.body) {
    headers.set('Content-Type', 'application/json');
  }

  const res = await fetch(path, { ...options, headers });
  if (res.status === 204) {
    return undefined as unknown as T;
  }
  const text = await res.text();
  let data: any = {};
  try {
    data = text ? JSON.parse(text) : {};
  } catch {
    data = { detail: text };
  }
  if (!res.ok) {
    const msg =
      typeof data?.detail === 'string'
        ? data.detail
        : Array.isArray(data?.detail)
          ? data.detail.map((d: any) => d.msg).join(', ')
          : `Request failed (${res.status})`;
    throw new Error(msg);
  }
  return data as T;
}

export const api = {
  // Auth
  register: (payload: {
    email: string;
    password: string;
    full_name: string;
    persona: PersonaType;
    city: string;
    ownership_goals: string[];
  }) => request<AuthResponse>('/api/auth/register', { method: 'POST', body: JSON.stringify(payload) }),

  login: (payload: { email: string; password: string }) =>
    request<AuthResponse>('/api/auth/login', { method: 'POST', body: JSON.stringify(payload) }),

  demoLogin: (persona: PersonaType) =>
    request<AuthResponse>('/api/auth/demo-login', {
      method: 'POST',
      body: JSON.stringify({ persona }),
    }),

  me: () => request<User>('/api/auth/me'),

  updateOnboarding: (payload: {
    persona: PersonaType;
    city: string;
    ownership_goals: string[];
    onboarding_completed: boolean;
    onboarding_step: number;
    vehicle?: Record<string, any> | null;
  }) => request<User>('/api/auth/onboarding', { method: 'PUT', body: JSON.stringify(payload) }),

  // Vehicles
  listVehicles: () => request<VehicleSummary[]>('/api/vehicles'),
  getVehicleDetail: (id: string) => request<any>(`/api/vehicles/${id}`),
  createVehicle: (payload: Record<string, any>) =>
    request<VehicleSummary>('/api/vehicles', { method: 'POST', body: JSON.stringify(payload) }),
  updateVehicle: (id: string, payload: Record<string, any>) =>
    request<VehicleSummary>(`/api/vehicles/${id}`, { method: 'PATCH', body: JSON.stringify(payload) }),
  deleteVehicle: (id: string) => request<void>(`/api/vehicles/${id}`, { method: 'DELETE' }),
  addMaintenance: (vehicleId: string, payload: Record<string, any>) =>
    request<MaintenanceRecord>(`/api/vehicles/${vehicleId}/maintenance`, {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  getAllInsights: () => request<VehicleInsightCard[]>('/api/vehicles/insights/all'),

  // Documents
  listDocuments: (vehicleId?: string) =>
    request<VehicleDocument[]>(vehicleId ? `/api/documents?vehicle_id=${vehicleId}` : '/api/documents'),
  uploadDocument: (formData: FormData) =>
    request<VehicleDocument>('/api/documents/upload', { method: 'POST', body: formData }),
  generateSampleDocument: (vehicle_id: string, doc_type: 'insurance' | 'puc' | 'rc' | 'service_invoice') =>
    request<VehicleDocument>('/api/documents/generate-sample', {
      method: 'POST',
      body: JSON.stringify({ vehicle_id, doc_type }),
    }),
  updateDocument: (id: string, payload: Record<string, any>) =>
    request<VehicleDocument>(`/api/documents/${id}`, { method: 'PATCH', body: JSON.stringify(payload) }),
  deleteDocument: (id: string) => request<void>(`/api/documents/${id}`, { method: 'DELETE' }),
  downloadDocumentBlob: async (id: string) => {
    const token = getStoredToken();
    const res = await fetch(`/api/documents/${id}/file`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    });
    if (!res.ok) throw new Error('Could not download document file.');
    return res.blob();
  },

  // Chat
  getAiStatus: () => request<AIStatus>('/api/chat/status'),
  getSuggestedPrompts: (vehicleId?: string) =>
    request<{ prompts: string[] }>(
      vehicleId ? `/api/chat/suggested-prompts?vehicle_id=${vehicleId}` : '/api/chat/suggested-prompts'
    ),
  listConversations: () => request<ConversationSummary[]>('/api/chat/conversations'),
  createConversation: (vehicle_id?: string | null, title = 'New Vehicle Consultation') =>
    request<ConversationDetail>('/api/chat/conversations', {
      method: 'POST',
      body: JSON.stringify({ vehicle_id: vehicle_id || null, title }),
    }),
  getConversation: (id: string) => request<ConversationDetail>(`/api/chat/conversations/${id}`),
  deleteConversation: (id: string) => request<void>(`/api/chat/conversations/${id}`, { method: 'DELETE' }),
  sendMessage: (conversationId: string, content: string, vehicle_id?: string | null) =>
    request<{
      conversation_id: string;
      conversation_title: string;
      user_message: ChatMessage;
      assistant_message: ChatMessage;
    }>(`/api/chat/conversations/${conversationId}/messages`, {
      method: 'POST',
      body: JSON.stringify({ content, vehicle_id: vehicle_id || null }),
    }),
  submitFeedback: (messageId: string, helpful: boolean, rating: number, resolved = true) =>
    request<ChatMessage>(`/api/chat/messages/${messageId}/feedback`, {
      method: 'POST',
      body: JSON.stringify({ helpful, rating, resolved }),
    }),

  // Reminders
  listReminders: (statusFilter = 'all') =>
    request<ReminderItem[]>(`/api/reminders?status_filter=${statusFilter}`),
  createReminder: (payload: Record<string, any>) =>
    request<ReminderItem>('/api/reminders', { method: 'POST', body: JSON.stringify(payload) }),
  generateAiReminders: () =>
    request<{ created_count: number; reminders: ReminderItem[] }>('/api/reminders/generate-ai', {
      method: 'POST',
    }),
  updateReminder: (id: string, payload: Record<string, any>) =>
    request<ReminderItem>(`/api/reminders/${id}`, { method: 'PATCH', body: JSON.stringify(payload) }),
  deleteReminder: (id: string) => request<void>(`/api/reminders/${id}`, { method: 'DELETE' }),
  getNotifications: () => request<{ unread_count: number; alerts: NotificationItem[] }>('/api/reminders/notifications'),

  // Support
  listTickets: () => request<SupportTicket[]>('/api/support/tickets'),
  createTicket: (payload: {
    subject: string;
    description: string;
    vehicle_id?: string | null;
    conversation_id?: string | null;
    auto_escalate?: boolean;
  }) => request<SupportTicket>('/api/support/tickets', { method: 'POST', body: JSON.stringify(payload) }),
  escalateTicket: (id: string) =>
    request<SupportTicket>(`/api/support/tickets/${id}/escalate`, { method: 'POST' }),
  updateTicket: (id: string, payload: { status?: string; resolution_notes?: string }) =>
    request<SupportTicket>(`/api/support/tickets/${id}`, { method: 'PATCH', body: JSON.stringify(payload) }),

  // Analytics, Evaluation, Experiments
  getAnalyticsDashboard: (includeSynthetic = true) =>
    request<any>(`/api/analytics/dashboard?include_synthetic=${includeSynthetic}`),
  getLatestEvaluation: () => request<any>('/api/evaluation/latest'),
  runEvaluationSuite: () => request<any>('/api/evaluation/run', { method: 'POST' }),
  getExperimentsDashboard: () => request<any>('/api/experiments/dashboard'),
  getMyExperimentAssignments: () => request<any>('/api/experiments/my-assignments'),
};
