// ANCHOR: frontend.hooks.useChat
// PURPOSE: Chat conversation management hook
// Dependencies: React Query, api.messages
// CRITICAL: Handle message sending and history
// DO: Use React Query for caching
// DONT: Send messages without user confirmation

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { messagesApi, conversationsApi } from "../api/messages";
import type { MessageCreate } from "../types/message";

export const useConversations = (offset = 0, limit = 20) => {
  return useQuery({
    queryKey: ["conversations", offset, limit],
    queryFn: () => conversationsApi.listConversations(offset, limit),
  });
};

export const useMessages = (conversationId: string | null, offset = 0, limit = 50) => {
  return useQuery({
    queryKey: ["messages", conversationId, offset, limit],
    queryFn: () => {
      if (!conversationId) return Promise.resolve([]);
      return messagesApi.getConversationMessages(conversationId, offset, limit);
    },
    enabled: !!conversationId,
  });
};

export const useSendMessage = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (data: MessageCreate) => messagesApi.sendMessage(data),
    onSuccess: (_, variables) => {
      if (variables.conversation_id) {
        queryClient.invalidateQueries({
          queryKey: ["messages", variables.conversation_id],
        });
      }
      queryClient.invalidateQueries({
        queryKey: ["conversations"],
      });
    },
  });
};

export const useCreateConversation = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (title?: string) => conversationsApi.createConversation(title),
    onSuccess: () => {
      queryClient.invalidateQueries({
        queryKey: ["conversations"],
      });
    },
  });
};