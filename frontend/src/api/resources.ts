import { apiClient } from "./client";
import { HelplineItem, ResourceItem } from "./types";

export async function getResources(lang: string = "en"): Promise<ResourceItem[]> {
  const { data } = await apiClient.get<ResourceItem[]>("/resources", {
    params: { lang },
  });
  return data;
}

export async function getHelplines(lang: string = "en"): Promise<HelplineItem[]> {
  const { data } = await apiClient.get<HelplineItem[]>("/helplines", {
    params: { lang },
  });
  return data;
}

