// ANCHOR: frontend.pages.EscalationsPage
// PURPOSE: Escalation management page
// Dependencies: React, EscalationList
// CRITICAL: Expert answers update knowledge base
// DO: Show pending escalations
// DONT: Close without answer

import React from "react";
import { Link, useLocation } from "react-router-dom";
import { EscalationList } from "../components/escalations/EscalationList";

export const EscalationsPage: React.FC = () => {
  const location = useLocation();

  return (
    <div className="flex h-screen">
      <aside className="w-64 bg-gray-100 border-r flex flex-col">
        <div className="p-4 border-b">
          <h1 className="font-bold text-lg">AI Корпоративные документы</h1>
        </div>

        <nav className="flex-1 overflow-y-auto p-2">
          <Link
            to="/chat"
            className={`flex items-center gap-2 px-3 py-2 rounded-lg mb-1 ${
              location.pathname === "/chat" ? "bg-blue-100 text-blue-700" : "hover:bg-gray-200"
            }`}
          >
            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z"
              />
            </svg>
            Чат
          </Link>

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

      <main className="flex-1 bg-gray-50 p-8 overflow-y-auto">
        <div className="max-w-4xl mx-auto">
          <h2 className="text-2xl font-bold mb-6">Эскалации</h2>
          <p className="text-gray-600 mb-6">
            Здесь отображаются вопросы, на которые система не смогла найти ответ в базе знаний.
            Эксперты могут предоставить ответы, которые будут добавлены в базу знаний.
          </p>

          <EscalationList />
        </div>
      </main>
    </div>
  );
};