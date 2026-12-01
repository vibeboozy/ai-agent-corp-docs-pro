// ANCHOR: frontend.types.message
// PURPOSE: Message and conversation types
// Dependencies: None
// CRITICAL: Match backend Pydantic schemas

export interface Message {
  id: string;
  conversation_id: string;
  role: "user" | "assistant" | "expert";
  content: string;
  citations: string | null;
  created_at: string;
}

export interface Conversation {
  id: string;
  title: string | null;
  created_at: string;
  updated_at: string;
  last_message: string | null;
}

export interface MessageCreate {
  content: string;
  conversation_id?: string;
}

export interface ConversationListResponse {
  conversations: Conversation[];
  total: number;
  offset: number;
  limit: number;
}

export interface SendMessageResponse {
  id: string;
  conversation_id: string;
  role: "user" | "assistant";
  content: string;
  citations: string | null;
  created_at: string;
}