import { useEffect, useRef, useState } from "react";

export function useSimulatedStream(
  text: string,
  active: boolean,
  onComplete?: () => void
) {
  const [output, setOutput] = useState(active ? "" : text);
  const onCompleteRef = useRef(onComplete);
  onCompleteRef.current = onComplete;

  useEffect(() => {
    if (!active) {
      setOutput(text);
      return;
    }

    setOutput("");
    let index = 0;
    let cancelled = false;

    const tick = () => {
      if (cancelled) return;
      index += Math.max(1, Math.floor(Math.random() * 4));
      setOutput(text.slice(0, index));
      if (index < text.length) {
        window.setTimeout(tick, 12 + Math.random() * 18);
      } else {
        onCompleteRef.current?.();
      }
    };

    const start = window.setTimeout(tick, 80);
    return () => {
      cancelled = true;
      window.clearTimeout(start);
    };
  }, [text, active]);

  return output;
}
