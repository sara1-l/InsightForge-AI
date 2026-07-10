import { useCallback, useEffect, useState } from "react";

const storageKey = (sessionId: string) => `insightforge-chat-pins:${sessionId}`;

export function usePinnedMessages(sessionId: string | null) {
  const [pinnedIds, setPinnedIds] = useState<string[]>([]);

  useEffect(() => {
    if (!sessionId) {
      setPinnedIds([]);
      return;
    }
    try {
      const raw = window.localStorage.getItem(storageKey(sessionId));
      setPinnedIds(raw ? (JSON.parse(raw) as string[]) : []);
    } catch {
      setPinnedIds([]);
    }
  }, [sessionId]);

  const persist = useCallback(
    (next: string[]) => {
      if (!sessionId) return;
      window.localStorage.setItem(storageKey(sessionId), JSON.stringify(next));
      setPinnedIds(next);
    },
    [sessionId]
  );

  const togglePin = useCallback(
    (messageId: string) => {
      persist(
        pinnedIds.includes(messageId)
          ? pinnedIds.filter((id) => id !== messageId)
          : [...pinnedIds, messageId]
      );
    },
    [pinnedIds, persist]
  );

  return { pinnedIds, togglePin, isPinned: (id: string) => pinnedIds.includes(id) };
}
