import { apiClient } from "@/lib/api-client";
import type {
  DiscoveryHistoryResponse,
  DiscoveryImportRequest,
  DiscoveryImportResponse,
  DiscoveryProviderInfo,
  DiscoverySearchRequest,
  DiscoverySearchResponse,
  DiscoverySearchSummary,
} from "@/types/discovery";

export async function listDiscoveryProviders(): Promise<DiscoveryProviderInfo[]> {
  const response = await apiClient.get<DiscoveryProviderInfo[]>("/api/v1/discovery/providers");
  return response.data;
}

export async function searchDiscovery(
  payload: DiscoverySearchRequest
): Promise<DiscoverySearchResponse> {
  const response = await apiClient.post<DiscoverySearchResponse>(
    "/api/v1/discovery/search",
    payload
  );
  return response.data;
}

export async function getDiscoveryHistory(): Promise<DiscoveryHistoryResponse> {
  const response = await apiClient.get<DiscoveryHistoryResponse>("/api/v1/discovery/history");
  return response.data;
}

export async function getDiscoverySearch(searchId: string): Promise<DiscoverySearchResponse> {
  const response = await apiClient.get<DiscoverySearchResponse>(
    `/api/v1/discovery/searches/${searchId}`
  );
  return response.data;
}

export async function toggleDiscoveryFavorite(
  searchId: string,
  isFavorite: boolean
): Promise<DiscoverySearchSummary> {
  const response = await apiClient.patch<DiscoverySearchSummary>(
    `/api/v1/discovery/searches/${searchId}/favorite`,
    { is_favorite: isFavorite }
  );
  return response.data;
}

export async function importDiscoveryResults(
  payload: DiscoveryImportRequest
): Promise<DiscoveryImportResponse> {
  const response = await apiClient.post<DiscoveryImportResponse>(
    "/api/v1/discovery/import",
    payload
  );
  return response.data;
}
