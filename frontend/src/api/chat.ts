import { apiClient } from "./client";
import { ChatMessageRead, ChatResponse } from "./types";

export async function sendChatMessage(content: string, sessionId?: string): Promise<ChatResponse> {
  const { data } = await apiClient.post<ChatResponse>("/chat/message", {
    content,
    session_id: sessionId,
  });
  return data;
}

export async function getChatHistory(sessionId?: string, limit: number = 50): Promise<ChatMessageRead[]> {
  const { data } = await apiClient.get<ChatMessageRead[]>("/chat/history", {
    params: { session_id: sessionId, limit },
  });
  return data;
}

export async function clearChatHistory(sessionId?: string): Promise<{ message: string }> {
  const { data } = await apiClient.delete<{ message: string }>("/chat/history", {
    params: { session_id: sessionId },
  });
  return data;
}

