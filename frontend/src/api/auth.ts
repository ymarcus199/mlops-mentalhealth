import { apiClient } from "./client";
import { TokenResponse } from "./types";

export async function registerUser(email: string, password: string, language: string = "en"): Promise<TokenResponse> {
  const { data } = await apiClient.post<TokenResponse>("/auth/register", { email, password, language });
  return data;
}

export async function loginUser(email: string, password: string): Promise<TokenResponse> {
  const { data } = await apiClient.post<TokenResponse>("/auth/login", { email, password });
  return data;
}

export async function guestLogin(language: string = "en"): Promise<TokenResponse> {
  const { data } = await apiClient.post<TokenResponse>("/auth/guest", { language });
  return data;
}

