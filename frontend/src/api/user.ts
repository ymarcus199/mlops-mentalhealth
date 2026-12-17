import { apiClient } from "./client";
import { UserRead, UserUpdate } from "./types";

export async function getMe(): Promise<UserRead> {
  const { data } = await apiClient.get<UserRead>("/me");
  return data;
}

export async function updateMe(updates: UserUpdate): Promise<UserRead> {
  const { data } = await apiClient.patch<UserRead>("/me", updates);
  return data;
}

export async function exportMyData(): Promise<Record<string, unknown>> {
  const { data } = await apiClient.get<Record<string, unknown>>("/me/export");
  return data;
}

export async function deleteMyData(): Promise<{ message: string }> {
  const { data } = await apiClient.delete<{ message: string }>("/me/data");
  return data;
}

export async function deleteMyAccount(): Promise<{ message: string }> {
  const { data } = await apiClient.delete<{ message: string }>("/me");
  return data;
}

