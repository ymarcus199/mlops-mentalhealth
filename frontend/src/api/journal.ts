import { apiClient } from "./client";
import { JournalCreate, JournalRead } from "./types";

export async function createJournalEntry(entry: JournalCreate): Promise<JournalRead> {
  const { data } = await apiClient.post<JournalRead>("/journal", entry);
  return data;
}

export async function getJournalEntries(): Promise<JournalRead[]> {
  const { data } = await apiClient.get<JournalRead[]>("/journal");
  return data;
}

export async function deleteJournalEntry(entryId: string): Promise<{ message: string }> {
  const { data } = await apiClient.delete<{ message: string }>(`/journal/${entryId}`);
  return data;
}

