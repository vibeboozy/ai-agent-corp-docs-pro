// ANCHOR: frontend.api.escalations
// PURPOSE: Escalation API functions
// Dependencies: apiClient, types
// CRITICAL: Expert answers update knowledge base
// DO: Track escalation status
// DONT: close without knowledge base update

import { apiClient } from "./client";
import type {
  Escalation,
  EscalationAnswerRequest,
  EscalationListResponse,
} from "../types/escalation";

export const escalationsApi = {
  async listEscalations(
    offset = 0,
    limit = 20,
    status?: string
  ): Promise<EscalationListResponse> {
    const response = await apiClient.get<EscalationListResponse>("/escalations", {
      params: { offset, limit, status },
    });
    return response.data;
  },

  async getEscalation(escalationId: string): Promise<Escalation> {
    const response = await apiClient.get<Escalation>(
      `/escalations/${escalationId}`
    );
    return response.data;
  },

  async getConversationEscalations(
    conversationId: string,
    status?: string
  ): Promise<EscalationListResponse> {
    const response = await apiClient.get<EscalationListResponse>(
      `/escalations/conversation/${conversationId}`,
      { params: status ? { status } : undefined }
    );
    return response.data;
  },

  async answerEscalation(
    escalationId: string,
    data: EscalationAnswerRequest
  ): Promise<Escalation> {
    const response = await apiClient.post<Escalation>(
      `/escalations/${escalationId}/answer`,
      data
    );
    return response.data;
  },

  async closeEscalation(escalationId: string): Promise<Escalation> {
    const response = await apiClient.post<Escalation>(
      `/escalations/close/${escalationId}`
    );
    return response.data;
  },
};