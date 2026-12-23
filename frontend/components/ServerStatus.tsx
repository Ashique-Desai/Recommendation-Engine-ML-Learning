"use client";
// Free backend hosts sleep when idle; the first request can take ~30–60s.
// Tell the visitor instead of showing a frozen page.
import { useEffect, useState } from "react";
import { api } from "@/lib/api";

type State = "checking" | "slow" | "up" | "down";

export function useServerStatus(): State {
  const [state, setState] = useState<State>("checking");
  useEffect(() => {
    let done = false;
    const slow = setTimeout(() => !done && setState("slow"), 2500);
    const attempt = async (triesLeft: number): Promise<void> => {
      try {
        await api.health();
        done = true;
        setState("up");
      } catch {
        if (triesLeft > 0) {
          await new Promise((r) => setTimeout(r, 5000));
          return attempt(triesLeft - 1);
        }
        done = true;
        setState("down");
      }
    };
    void attempt(12);
    return () => clearTimeout(slow);
  }, []);
  return state;
}

export function ServerBanner({ state }: { state: State }) {
  if (state === "slow") return <div className="banner">Waking up the recommendation server (free hosting naps when idle)… this can take up to a minute.</div>;
  if (state === "down") return <div className="banner banner-error">Can’t reach the recommendation server right now. Please try again later.</div>;
  return null;
}
