import { apiClient } from "./client";
import { GeocodeResponse, HospitalSearchResponse } from "./types";

export async function getNearbyHospitals(
  lat: number,
  lon: number,
  radius: number = 5000
): Promise<HospitalSearchResponse> {
  const { data } = await apiClient.get<HospitalSearchResponse>("/hospitals", {
    params: { lat, lon, radius },
  });
  return data;
}

export async function geocodeLocation(q: string): Promise<GeocodeResponse> {
  const { data } = await apiClient.get<GeocodeResponse>("/geocode", {
    params: { q },
  });
  return data;
}

