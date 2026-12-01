// ANCHOR: frontend.pages.ChatPage
// PURPOSE: Main chat page with multiple conversations support
// Dependencies: React, ChatWindow, useConversations, localStorage
// CRITICAL: Store active conversation in localStorage
// DO: Allow conversation switching and creation
// DONT: Mix conversations

import React, { useState, useEffect, useCallback } from "react";
import { Link, useLocation } from "react-router-dom";
import { ChatWindow } from "../components/chat/ChatWindow";
import { useConversations, useCreateConversation } from "../hooks/useChat";
import { formatDate, truncateText } from "../utils/format";
import type { Conversation } from "../types/message";

const STORAGE_KEY = "active_conversation_id";

export const ChatPage: React.FC = () => {
  const location = useLocation();
  const [activeConversation, setActiveConversation] = useState<string | null>(() => {
    return localStorage.getItem(STORAGE_KEY);
  });
  const { data: conversationsData, refetch: refetchConversations } = useConversations();
  const createConversation = useCreateConversation();
  const [showConversationList, setShowConversationList] = useState(true);

  useEffect(() => {
    if (conversationsData?.conversations) {
      const validIds = conversationsData.conversations.map((c) => c.id);
      if (activeConversation && !validIds.includes(activeConversation)) {
        const stored = localStorage.getItem(STORAGE_KEY);
        if (stored !== activeConversation) {
          localStorage.removeItem(STORAGE_KEY);
          setActiveConversation(null);
        }
      }
    }
  }, [conversationsData, activeConversation]);

  useEffect(() => {
    if (activeConversation) {
      localStorage.setItem(STORAGE_KEY, activeConversation);
    } else {
      localStorage.removeItem(STORAGE_KEY);
    }
  }, [activeConversation]);

  const handleConversationChange = useCallback((id: string) => {
    setActiveConversation(id);
    localStorage.setItem(STORAGE_KEY, id);
  }, []);

  const handleNewConversation = async () => {
    const newConv = await createConversation.mutateAsync("Новый чат");
    handleConversationChange(newConv.id);
  };

  const handleSelectConversation = (conv: Conversation) => {
    handleConversationChange(conv.id);
  };

  const conversations = conversationsData?.conversations || [];

  return (
    <div className="flex h-screen">
      <aside className="w-64 bg-gray-100 border-r flex flex-col">
        <div className="p-4 border-b">
          <h1 className="font-bold text-lg">AI Корпоративные документы</h1>
        </div>

        <div className="p-2 border-b">
          <button
            onClick={handleNewConversation}
            className="w-full flex items-center gap-2 px-3 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700"
          >
            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4" />
            </svg>
            Новый чат
          </button>
        </div>

        <div className="flex-1 overflow-y-auto p-2">
          <div className="text-xs font-semibold text-gray-500 uppercase px-3 py-2">
            Чаты
          </div>
          {conversations.map((conv) => (
            <button
              key={conv.id}
              onClick={() => handleSelectConversation(conv)}
              className={`w-full text-left px-3 py-2 rounded-lg mb-1 truncate ${
                activeConversation === conv.id
                  ? "bg-blue-100 text-blue-700"
                  : "hover:bg-gray-200"
              }`}
            >
              <div className="truncate font-medium">
                {conv.last_message ? truncateText(conv.last_message, 40) : "Новый чат"}
              </div>
              <div className="text-xs text-gray-500 truncate">
                {formatDate(conv.updated_at)}
              </div>
            </button>
          ))}
          {conversations.length === 0 && (
            <div className="text-sm text-gray-500 px-3 py-2">
              Нет чатов. Создайте новый!
            </div>
          )}
        </div>

        <nav className="border-t p-2">
          <Link
            to="/documents"
            className={`flex items-center gap-2 px-3 py-2 rounded-lg mb-1 ${
              location.pathname === "/documents" ? "bg-blue-100 text-blue-700" : "hover:bg-gray-200"
            }`}
          >
            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"
              />
            </svg>
            Документы
          </Link>

          <Link
            to="/escalations"
            className={`flex items-center gap-2 px-3 py-2 rounded-lg mb-1 ${
              location.pathname === "/escalations" ? "bg-blue-100 text-blue-700" : "hover:bg-gray-200"
            }`}
          >
            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z"
              />
            </svg>
            Эскалации
          </Link>
        </nav>

        <div className="p-4 border-t text-xs text-gray-500">
          v1.0.0
        </div>
      </aside>

      <main className="flex-1 flex flex-col">
        <ChatWindow
          conversationId={activeConversation}
          onConversationChange={handleConversationChange}
          onRefreshConversations={refetchConversations}
        />
      </main>
    </div>
  );
};