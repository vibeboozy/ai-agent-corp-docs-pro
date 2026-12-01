// ANCHOR: frontend.hooks.useEscalations
// PURPOSE: Escalation management hook
// Dependencies: React Query, api.escalations
// CRITICAL: Expert answers update knowledge base
// DO: Track escalation status
// DONT: Close without proper answer

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { escalationsApi } from "../api/escalations";
import type { EscalationAnswerRequest } from "../types/escalation";

export const useEscalations = (offset = 0, limit = 20, status?: string) => {
  return useQuery({
    queryKey: ["escalations", offset, limit, status],
    queryFn: () => escalationsApi.listEscalations(offset, limit, status),
  });
};

export const useEscalation = (escalationId: string | null) => {
  return useQuery({
    queryKey: ["escalation", escalationId],
    queryFn: () => {
      if (!escalationId) return Promise.resolve(null);
      return escalationsApi.getEscalation(escalationId);
    },
    enabled: !!escalationId,
  });
};

export const useAnswerEscalation = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({
      escalationId,
      data,
    }: {
      escalationId: string;
      data: EscalationAnswerRequest;
    }) => escalationsApi.answerEscalation(escalationId, data),
    onSuccess: (_, variables) => {
      queryClient.invalidateQueries({
        queryKey: ["escalations"],
      });
      queryClient.invalidateQueries({
        queryKey: ["escalation", variables.escalationId],
      });
    },
  });
};

export const useCloseEscalation = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (escalationId: string) => escalationsApi.closeEscalation(escalationId),
    onSuccess: () => {
      queryClient.invalidateQueries({
        queryKey: ["escalations"],
      });
    },
  });
};