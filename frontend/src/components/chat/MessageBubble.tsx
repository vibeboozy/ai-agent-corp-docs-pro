// ANCHOR: frontend.components.chat.MessageBubble
// PURPOSE: Single message bubble component
// Dependencies: React, types
// CRITICAL: Display message with correct styling and citations
// DO: Handle both user and assistant messages
// DONT: Show raw JSON

import React from "react";
import type { Message } from "../../types/message";

interface MessageBubbleProps {
  message: Message;
}

const parseMessageContent = (content: string): React.ReactNode => {
  const parts = content.split("\n").map((line, i) => {
    if (line.startsWith("**") && line.endsWith("**")) {
      return (
        <strong key={i} className="font-semibold">
          {line.replace(/\*\*/g, "")}
        </strong>
      );
    }
    if (line.startsWith("**")) {
      const match = line.match(/^\*\*(.+?)\*\*:\s*(.*)$/);
      if (match) {
        return (
          <div key={i} className="mt-2">
            <strong className="font-semibold">{match[1]}:</strong> {match[2]}
          </div>
        );
      }
    }
    return <span key={i}>{line}</span>;
  });

  return <>{parts}</>;
};

export const MessageBubble: React.FC<MessageBubbleProps> = ({ message }) => {
  const isUser = message.role === "user";
  const isExpert = message.role === "expert";

  return (
    <div
      className={`flex ${isUser ? "justify-end" : "justify-start"} mb-4`}
    >
      <div
        className={`max-w-[80%] rounded-lg px-4 py-3 ${
          isUser
            ? "bg-blue-600 text-white"
            : isExpert
            ? "bg-green-50 border border-green-200 text-gray-900"
            : "bg-gray-100 text-gray-900"
        }`}
      >
        {isExpert && (
          <div className="text-xs font-semibold text-green-700 mb-1">
            Ответ эксперта
          </div>
        )}
        <div className="text-sm whitespace-pre-wrap">{parseMessageContent(message.content)}</div>
        <div
          className={`text-xs mt-1 ${
            isUser ? "text-blue-100" : "text-gray-500"
          }`}
        >
          {new Date(message.created_at).toLocaleTimeString("ru-RU", {
            hour: "2-digit",
            minute: "2-digit",
          })}
        </div>
      </div>
    </div>
  );
};