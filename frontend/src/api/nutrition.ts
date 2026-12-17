import { apiClient } from "./client";
import {
  NutritionLogCreate,
  NutritionLogCreateResponse,
  NutritionLogsListResponse,
  NutritionMood,
  NutritionRecommendationsResponse,
} from "./types";

export async function getNutritionRecommendations(
  mood: NutritionMood = "stressed",
  lang = "en"
): Promise<NutritionRecommendationsResponse> {
  const { data } = await apiClient.get<NutritionRecommendationsResponse>("/wellness/nutrition", {
    params: { mood, lang },
  });
  return data;
}

export async function logNutritionFood(
  payload: NutritionLogCreate
): Promise<NutritionLogCreateResponse> {
  const tzOffsetMinutes = payload.tz_offset_minutes ?? new Date().getTimezoneOffset();
  const { data } = await apiClient.post<NutritionLogCreateResponse>(
    "/wellness/nutrition/log",
    { ...payload, tz_offset_minutes: tzOffsetMinutes },
    { params: { tz_offset_minutes: tzOffsetMinutes } }
  );
  return data;
}

export async function getNutritionLogs(lang = "en"): Promise<NutritionLogsListResponse> {
  const tzOffsetMinutes = new Date().getTimezoneOffset();
  const { data } = await apiClient.get<NutritionLogsListResponse>("/wellness/nutrition/logs", {
    params: { lang, tz_offset_minutes: tzOffsetMinutes },
  });
  return data;
}

export async function deleteNutritionLog(logId: string): Promise<{ message: string }> {
  const { data } = await apiClient.delete<{ message: string }>(
    `/wellness/nutrition/logs/${logId}`
  );
  return data;
}
