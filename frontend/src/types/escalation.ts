// ANCHOR: frontend.types.escalation
// PURPOSE: Escalation types
// Dependencies: None
// CRITICAL: Match backend Pydantic schemas

export interface Escalation {
  id: string;
  conversation_id: string | null;
  user_question: string;
  status: "pending" | "answered" | "closed";
  expert_answer: string | null;
  expert_name: string | null;
  created_at: string;
  answered_at: string | null;
  closed_at: string | null;
  notes: string | null;
}

export interface EscalationAnswerRequest {
  expert_answer: string;
  expert_name?: string;
}

export interface EscalationListResponse {
  escalations: Escalation[];
  total: number;
  offset: number;
  limit: number;
}