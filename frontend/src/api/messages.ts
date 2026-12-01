// ANCHOR: frontend.api.messages
// PURPOSE: Message and conversation API functions
// Dependencies: apiClient, types
// CRITICAL: Handle all API errors
// DO: Return typed responses
// DONT: Expose raw Axios errors

import { apiClient } from "./client";
import type {
  Message,
  Conversation,
  MessageCreate,
  SendMessageResponse,
  ConversationListResponse,
} from "../types/message";

export const messagesApi = {
  async sendMessage(data: MessageCreate): Promise<SendMessageResponse> {
    const response = await apiClient.post<SendMessageResponse>("/messages", data);
    return response.data;
  },

  async getConversationMessages(
    conversationId: string,
    offset = 0,
    limit = 50
  ): Promise<Message[]> {
    const response = await apiClient.get<Message[]>(
      `/conversations/${conversationId}/messages`,
      { params: { offset, limit } }
    );
    return response.data;
  },
};

export const conversationsApi = {
  async listConversations(
    offset = 0,
    limit = 20
  ): Promise<ConversationListResponse> {
    const response = await apiClient.get<ConversationListResponse>("/conversations", {
      params: { offset, limit },
    });
    return response.data;
  },

  async getConversation(conversationId: string): Promise<Conversation> {
    const response = await apiClient.get<Conversation>(
      `/conversations/${conversationId}`
    );
    return response.data;
  },

  async createConversation(
    title?: string
  ): Promise<Conversation> {
    const response = await apiClient.post<Conversation>("/conversations", {
      title,
    });
    return response.data;
  },
};