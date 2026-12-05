export type PersonaType = 'first_time_owner' | 'regular_owner' | 'multi_vehicle_household';

export interface User {
  id: string;
  email: string;
  full_name: string;
  persona: PersonaType;
  ownership_goals: string[];
  city: string;
  onboarding_completed: boolean;
  onboarding_step: number;
  onboarding_variant: string;
  created_at: string;
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  user: User;
}

export interface VehicleSummary {
  id: string;
  nickname: string;
  make: string;
  model: string;
  variant: string;
  year: number;
  fuel_type: string;
  transmission: string;
  registration_number: string;
  vin_masked: string;
  odometer_km: number;
  purchase_date: string | null;
  primary_driver: string;
  usage_pattern: string;
  color_hex: string;
  compliance_score: number;
  insurance_status: string;
  puc_status: string;
  rc_status: string;
  pending_reminders_count: number;
  documents_count: number;
  last_service_date: string | null;
  created_at: string;
}

export interface MaintenanceRecord {
  id: string;
  vehicle_id: string;
  service_date: string;
  service_type: string;
  workshop_name: string;
  odometer_km: number;
  cost_inr: number;
  notes: string;
  next_service_km: number | null;
  next_service_date: string | null;
  created_at: string;
}

export interface VehicleInsightCard {
  id: string;
  vehicle_id: string;
  vehicle_name: string;
  severity: 'critical' | 'warning' | 'info' | 'positive';
  category: string;
  title: string;
  summary: string;
  recommended_action: string;
  action_type: 'create_reminder' | 'open_documents' | 'ask_copilot' | 'view_maintenance';
  action_payload: Record<string, any>;
}

export interface VehicleDocument {
  id: string;
  vehicle_id: string;
  vehicle_label: string;
  doc_type: 'insurance' | 'puc' | 'rc' | 'service_invoice' | 'warranty' | 'driving_license';
  title: string;
  original_filename: string;
  mime_type: string;
  file_size_bytes: number;
  policy_or_cert_number: string;
  provider_name: string;
  issue_date: string | null;
  expiry_date: string | null;
  days_until_expiry: number | null;
  coverage_amount: string;
  extracted_fields: Record<string, any>;
  raw_ocr_text: string;
  ocr_confidence: number;
  extraction_engine: string;
  user_verified: boolean;
  status: 'valid' | 'expiring_soon' | 'critical' | 'expired' | 'needs_review';
  is_synthetic: boolean;
  created_at: string;
}

export interface ReminderItem {
  id: string;
  vehicle_id: string | null;
  vehicle_label: string;
  document_id: string | null;
  title: string;
  description: string;
  category: string;
  due_date: string;
  days_remaining: number;
  recurrence: string;
  priority: 'critical' | 'high' | 'medium' | 'low';
  status: 'pending' | 'completed' | 'snoozed';
  source: string;
  ai_rationale: string;
  completed_at: string | null;
  created_at: string;
}

export interface ChatSource {
  source_id: string;
  source_type: string;
  title: string;
  reference_label?: string;
  relevance_score?: number;
  excerpt: string;
}

export interface SuggestedAction {
  type: 'create_reminder' | 'navigate' | 'escalate_support';
  label: string;
  payload: Record<string, any>;
}

export interface ChatMessage {
  id: string;
  conversation_id: string;
  role: 'user' | 'assistant';
  content: string;
  intent: string;
  category: string;
  confidence: number;
  groundedness_score: number;
  latency_ms: number;
  sources: ChatSource[];
  suggested_actions: SuggestedAction[];
  guardrail_flags: string[];
  provider_used: string;
  feedback_rating: number | null;
  feedback_helpful: boolean | null;
  resolved: boolean | null;
  created_at: string;
}

export interface ConversationSummary {
  id: string;
  vehicle_id: string | null;
  title: string;
  mode: string;
  message_count: number;
  last_message_preview: string;
  updated_at: string;
}

export interface ConversationDetail {
  id: string;
  vehicle_id: string | null;
  title: string;
  mode: string;
  messages: ChatMessage[];
  updated_at: string;
}

export interface SupportTicket {
  id: string;
  ticket_code: string;
  vehicle_id: string | null;
  vehicle_label: string;
  conversation_id: string | null;
  subject: string;
  description: string;
  category: string;
  intent: string;
  priority: 'P1' | 'P2' | 'P3' | 'P4';
  sla_target_hours: number;
  status: 'triaged' | 'escalated_simulated_queue' | 'in_progress' | 'resolved';
  ai_suggested_resolution: string;
  ai_sources: ChatSource[];
  assigned_queue: string;
  is_simulated_queue: boolean;
  escalated_at: string | null;
  resolved_at: string | null;
  resolution_notes: string;
  created_at: string;
}

export interface NotificationItem {
  id: string;
  type: string;
  severity: 'critical' | 'warning' | 'info';
  title: string;
  subtitle: string;
  route: string;
}

export interface AIStatus {
  mode: string;
  label: string;
  is_demo_fallback: boolean;
  rag_enabled: boolean;
  guardrails_enabled: boolean;
}
