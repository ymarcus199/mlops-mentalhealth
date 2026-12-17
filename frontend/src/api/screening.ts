import { apiClient } from "./client";
import { ScreeningQuestionnaire, ScreeningResultRead } from "./types";

export async function getScreeningQuestions(
  type: "phq9" | "gad7",
  lang: string = "en"
): Promise<ScreeningQuestionnaire> {
  const { data } = await apiClient.get<ScreeningQuestionnaire>(`/screening/${type}`, {
    params: { lang },
  });
  return data;
}

export async function submitScreening(
  type: "phq9" | "gad7",
  answers: number[]
): Promise<ScreeningResultRead> {
  const { data } = await apiClient.post<ScreeningResultRead>(`/screening/${type}`, {
    answers,
  });
  return data;
}

