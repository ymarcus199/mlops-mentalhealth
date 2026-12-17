import { apiClient } from "./client";
import { MoodCreate, MoodRead, MoodSummary } from "./types";

export async function createMoodEntry(entry: MoodCreate): Promise<MoodRead> {
  const { data } = await apiClient.post<MoodRead>("/mood", entry);
  return data;
}

export async function getMoodEntries(fromDate?: string, toDate?: string): Promise<MoodRead[]> {
  const { data } = await apiClient.get<MoodRead[]>("/mood", {
    params: { from_date: fromDate, to_date: toDate },
  });
  return data;
}

export async function getMoodSummary(): Promise<MoodSummary> {
  const { data } = await apiClient.get<MoodSummary>("/mood/summary");
  return data;
}

export async function deleteMoodEntry(entryId: string): Promise<{ message: string }> {
  const { data } = await apiClient.delete<{ message: string }>(`/mood/${entryId}`);
  return data;
}

