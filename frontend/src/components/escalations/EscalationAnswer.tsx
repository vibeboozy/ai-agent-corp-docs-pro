// ANCHOR: frontend.components.escalations.EscalationAnswer
// PURPOSE: Single escalation answer form
// Dependencies: React
// CRITICAL: Expert answer updates knowledge base
// DO: Validate before submit
// DONT: Submit empty answer

import React, { useState } from "react";
import type { Escalation } from "../../types/escalation";
import { useAnswerEscalation } from "../../hooks/useEscalations";

interface EscalationAnswerProps {
  escalation: Escalation;
  onAnswered?: () => void;
}

export const EscalationAnswer: React.FC<EscalationAnswerProps> = ({
  escalation,
  onAnswered,
}) => {
  const [answer, setAnswer] = useState("");
  const [expertName, setExpertName] = useState("");
  const answerMutation = useAnswerEscalation();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!answer.trim()) return;

    await answerMutation.mutateAsync({
      escalationId: escalation.id,
      data: { expert_answer: answer, expert_name: expertName },
    });

    setAnswer("");
    onAnswered?.();
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      <div>
        <h3 className="font-medium text-gray-900 mb-2">Вопрос:</h3>
        <p className="text-gray-700 bg-gray-50 p-3 rounded">{escalation.user_question}</p>
      </div>

      <div>
        <label className="block text-sm font-medium text-gray-700 mb-1">
          Ответ эксперта
        </label>
        <textarea
          value={answer}
          onChange={(e) => setAnswer(e.target.value)}
          rows={5}
          placeholder="Введите развёрнутый ответ..."
          className="w-full rounded border border-gray-300 px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500"
          required
        />
      </div>

      <div>
        <label className="block text-sm font-medium text-gray-700 mb-1">
          Имя эксперта (необязательно)
        </label>
        <input
          type="text"
          value={expertName}
          onChange={(e) => setExpertName(e.target.value)}
          placeholder="Иван Иванов"
          className="w-full rounded border border-gray-300 px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500"
        />
      </div>

      <button
        type="submit"
        disabled={answerMutation.isPending || !answer.trim()}
        className="w-full bg-blue-600 text-white py-2 px-4 rounded hover:bg-blue-700 disabled:bg-gray-300 disabled:cursor-not-allowed"
      >
        {answerMutation.isPending ? "Отправка..." : "Отправить ответ"}
      </button>
    </form>
  );
};