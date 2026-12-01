// ANCHOR: frontend.components.chat.ChatWindow
// PURPOSE: Main chat window component with expert escalation sync
// Dependencies: React, useChat, MessageBubble, MessageInput, escalationsApi
// CRITICAL: Poll for expert answers and sync messages
// DO: Auto-scroll to latest message, refresh on new expert messages
// DONT: Skip loading states

import React, { useEffect, useRef, useCallback } from "react";
import { useMessages, useSendMessage, useCreateConversation } from "../../hooks/useChat";
import { MessageBubble } from "./MessageBubble";
import { MessageInput } from "./MessageInput";
import { escalationsApi } from "../../api/escalations";
import type { Message } from "../../types/message";

interface ChatWindowProps {
  conversationId: string | null;
  onConversationChange?: (id: string) => void;
  onRefreshConversations?: () => void;
}

const POLL_INTERVAL = 30000;

export const ChatWindow: React.FC<ChatWindowProps> = ({
  conversationId,
  onConversationChange,
  onRefreshConversations,
}) => {
  const { data: messages, isLoading, error, refetch: refetchMessages } = useMessages(conversationId);
  const sendMessageMutation = useSendMessage();
  const createConversationMutation = useCreateConversation();
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const [optimisticMessagesMap, setOptimisticMessagesMap] = React.useState<Record<string, Message[]>>({});
  const lastMessageCountRef = useRef<number>(0);
  const pollIntervalRef = useRef<NodeJS.Timeout | null>(null);
  const hasReceivedResponseRef = useRef<boolean>(false);
  const pendingConversationIdRef = useRef<string | null>(null);

  const displayMessages = React.useMemo(() => {
    return [...(messages || []), ...(optimisticMessagesMap[conversationId || ""] || [])];
  }, [messages, optimisticMessagesMap, conversationId]);

  const checkForExpertAnswers = useCallback(async () => {
    if (!conversationId) return;

    try {
      const response = await escalationsApi.getConversationEscalations(conversationId);
      const hasNewAnswers = response.escalations.some(
        (e) => e.status === "answered" || e.status === "closed"
      );

      if (hasNewAnswers) {
        refetchMessages();
        onRefreshConversations?.();
      }
    } catch (err) {
      console.error("Error checking for expert answers:", err);
    }
  }, [conversationId, refetchMessages, onRefreshConversations]);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [displayMessages]);

  useEffect(() => {
    if (!sendMessageMutation.isPending) {
      setOptimisticMessagesMap({});
      hasReceivedResponseRef.current = false;
      pendingConversationIdRef.current = null;
    }
  }, [conversationId, sendMessageMutation.isPending]);

  useEffect(() => {
    if (hasReceivedResponseRef.current && conversationId) {
      setOptimisticMessagesMap((prev) => {
        const updated = { ...prev };
        delete updated[conversationId];
        return updated;
      });
      hasReceivedResponseRef.current = false;
      pendingConversationIdRef.current = null;
    }
    lastMessageCountRef.current = (messages || []).length;
  }, [messages, conversationId]);

  useEffect(() => {
    if (!sendMessageMutation.isPending) {
      pendingConversationIdRef.current = null;
    }
  }, [sendMessageMutation.isPending]);

  useEffect(() => {
    if (conversationId) {
      checkForExpertAnswers();
      pollIntervalRef.current = setInterval(checkForExpertAnswers, POLL_INTERVAL);
    }

    return () => {
      if (pollIntervalRef.current) {
        clearInterval(pollIntervalRef.current);
        pollIntervalRef.current = null;
      }
    };
  }, [conversationId, checkForExpertAnswers]);

  useEffect(() => {
    const currentMessages = messages || [];
    if (currentMessages.length > lastMessageCountRef.current) {
      const hasNewExpertMessage = currentMessages.some(
        (msg, idx) => idx >= lastMessageCountRef.current && msg.role === "expert"
      );
      if (hasNewExpertMessage) {
        onRefreshConversations?.();
      }
    }
    lastMessageCountRef.current = currentMessages.length;
  }, [messages, onRefreshConversations]);

  const handleSendMessage = async (content: string) => {
    let convId = conversationId;

    if (!convId) {
      const newConv = await createConversationMutation.mutateAsync("Новый чат");
      convId = newConv.id;
      onConversationChange?.(convId);
    }

    const tempId = `temp-${Date.now()}`;
    const optimisticMsg: Message = {
      id: tempId,
      conversation_id: convId,
      role: "user",
      content,
      citations: null,
      created_at: new Date().toISOString(),
    };
    setOptimisticMessagesMap((prev) => ({
      ...prev,
      [convId]: [...(prev[convId] || []), optimisticMsg],
    }));
    pendingConversationIdRef.current = convId;

    await sendMessageMutation.mutateAsync({
        content,
        conversation_id: convId,
      });
      hasReceivedResponseRef.current = true;
  };

  if (!conversationId) {
    return (
      <div className="flex-1 flex flex-col bg-gray-50">
        <div className="flex-1 flex items-center justify-center">
          <div className="text-center text-gray-500 mb-4">
            <h2 className="text-xl font-semibold mb-2">Добро пожаловать!</h2>
            <p>Выберите чат или создайте новый</p>
          </div>
        </div>
        <MessageInput
          onSendMessage={handleSendMessage}
          isLoading={sendMessageMutation.isPending}
          disabled={sendMessageMutation.isPending}
        />
      </div>
    );
  }

  if (isLoading && !(optimisticMessagesMap[conversationId || ""]?.length > 0)) {
    return (
      <div className="flex-1 flex items-center justify-center bg-gray-50">
        <div className="text-gray-500">Загрузка сообщений...</div>
      </div>
    );
  }

  if (error && !(optimisticMessagesMap[conversationId || ""]?.length > 0)) {
    return (
      <div className="flex-1 flex items-center justify-center bg-gray-50">
        <div className="text-red-500">Ошибка загрузки сообщений</div>
      </div>
    );
  }

  return (
    <div className="flex-1 flex flex-col bg-gray-50">
      <div className="flex-1 overflow-y-auto p-4">
        {displayMessages?.length === 0 ? (
          <div className="text-center text-gray-500 mt-10">
            <p>Нет сообщений. Начните беседу!</p>
          </div>
        ) : (
          displayMessages?.map((msg: Message) => (
            <MessageBubble key={msg.id} message={msg} />
          ))
        )}
        {sendMessageMutation.isPending && pendingConversationIdRef.current === conversationId && (
          <div className="flex justify-start mb-4">
            <div className="bg-gray-100 rounded-lg px-4 py-3">
              <div className="flex gap-1">
                <span className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: "0ms" }} />
                <span className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: "150ms" }} />
                <span className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: "300ms" }} />
              </div>
            </div>
          </div>
        )}
        <div ref={messagesEndRef} />
      </div>

      <MessageInput
        onSendMessage={handleSendMessage}
        isLoading={sendMessageMutation.isPending}
        disabled={sendMessageMutation.isPending}
      />
    </div>
  );
};