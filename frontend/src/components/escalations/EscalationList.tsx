// ANCHOR: frontend.components.escalations.EscalationList
// PURPOSE: Escalation list component
// Dependencies: React, useEscalations
// CRITICAL: Show pending escalations
// DO: Allow answer submission
// DONT: Close without answer

import React, { useState } from "react";
import { useEscalations, useAnswerEscalation, useCloseEscalation } from "../../hooks/useEscalations";
import { formatDate } from "../../utils/format";

export const EscalationList: React.FC = () => {
  const { data, isLoading, error, refetch } = useEscalations(0, 20, "pending");
  const answerMutation = useAnswerEscalation();
  const closeMutation = useCloseEscalation();
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [answer, setAnswer] = useState("");
  const [expertName, setExpertName] = useState("");

  const handleSubmitAnswer = async (escalationId: string) => {
    if (!answer.trim()) return;

    await answerMutation.mutateAsync({
      escalationId,
      data: { expert_answer: answer, expert_name: expertName },
    });

    setAnswer("");
    setExpertName("");
    setSelectedId(null);
    refetch();
  };

  if (isLoading) {
    return <div className="text-center text-gray-500 py-8">Загрузка...</div>;
  }

  if (error) {
    return <div className="text-red-500 py-8">Ошибка загрузки</div>;
  }

  if (!data?.escalations.length) {
    return (
      <div className="text-center text-gray-500 py-8">
        Нет открытых эскалаций
      </div>
    );
  }

  return (
    <div className="space-y-4">
      {data.escalations.map((escalation) => (
        <div key={escalation.id} className="bg-white rounded-lg shadow p-4">
          <div className="flex justify-between items-start mb-3">
            <div>
              <p className="font-medium text-gray-900">{escalation.user_question}</p>
              <p className="text-sm text-gray-500 mt-1">
                Создано: {formatDate(escalation.created_at)}
              </p>
            </div>
            <span className="px-2 py-1 text-xs font-medium rounded bg-yellow-100 text-yellow-800">
              Ожидает
            </span>
          </div>

          {escalation.expert_answer && (
            <div className="mt-3 p-3 bg-green-50 rounded">
              <p className="text-sm font-medium text-green-800">
                Ответ эксперта{escalation.expert_name && ` (${escalation.expert_name})`}:
              </p>
              <p className="text-sm text-green-700 mt-1">{escalation.expert_answer}</p>
            </div>
          )}

          {!escalation.expert_answer && (
            <div className="mt-3">
              {selectedId === escalation.id ? (
                <div className="space-y-3">
                  <textarea
                    value={answer}
                    onChange={(e) => setAnswer(e.target.value)}
                    placeholder="Введите ответ..."
                    rows={4}
                    className="w-full rounded border border-gray-300 p-2 text-sm"
                  />
                  <input
                    type="text"
                    value={expertName}
                    onChange={(e) => setExpertName(e.target.value)}
                    placeholder="Ваше имя (необязательно)"
                    className="w-full rounded border border-gray-300 p-2 text-sm"
                  />
                  <div className="flex gap-2">
                    <button
                      onClick={() => handleSubmitAnswer(escalation.id)}
                      disabled={answerMutation.isPending || !answer.trim()}
                      className="px-4 py-2 bg-green-600 text-white rounded hover:bg-green-700 disabled:bg-gray-300"
                    >
                      {answerMutation.isPending ? "Отправка..." : "Отправить ответ"}
                    </button>
                    <button
                      onClick={() => {
                        setSelectedId(null);
                        setAnswer("");
                      }}
                      className="px-4 py-2 bg-gray-300 text-gray-700 rounded hover:bg-gray-400"
                    >
                      Отмена
                    </button>
                  </div>
                </div>
              ) : (
                <button
                  onClick={() => setSelectedId(escalation.id)}
                  className="px-4 py-2 bg-blue-600 text-white rounded hover:bg-blue-700"
                >
                  Ответить
                </button>
              )}
            </div>
          )}
        </div>
      ))}
    </div>
  );
};