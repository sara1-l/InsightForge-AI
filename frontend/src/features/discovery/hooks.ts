import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import * as discoveryApi from "./api";
import type { DiscoverySearchRequest } from "@/types/discovery";

export const discoveryKeys = {
  all: ["discovery"] as const,
  providers: () => [...discoveryKeys.all, "providers"] as const,
  history: () => [...discoveryKeys.all, "history"] as const,
  search: (id: string) => [...discoveryKeys.all, "search", id] as const,
};

export function useDiscoveryProviders() {
  return useQuery({
    queryKey: discoveryKeys.providers(),
    queryFn: discoveryApi.listDiscoveryProviders,
  });
}

export function useDiscoveryHistory() {
  return useQuery({
    queryKey: discoveryKeys.history(),
    queryFn: discoveryApi.getDiscoveryHistory,
  });
}

export function useDiscoverySearch() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: DiscoverySearchRequest) => discoveryApi.searchDiscovery(payload),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: discoveryKeys.history() });
    },
  });
}

export function useDiscoveryImport() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: discoveryApi.importDiscoveryResults,
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: discoveryKeys.history() });
    },
  });
}

export function useToggleDiscoveryFavorite() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ searchId, isFavorite }: { searchId: string; isFavorite: boolean }) =>
      discoveryApi.toggleDiscoveryFavorite(searchId, isFavorite),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: discoveryKeys.history() });
    },
  });
}
