"use client";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import type { ModelInfo } from "@/lib/types";
import { useRatings } from "@/lib/useRatings";
import { PicksView } from "@/components/PicksView";
import { RateView } from "@/components/RateView";
import { ServerBanner, useServerStatus } from "@/components/ServerStatus";

const GOOD_ENOUGH = 10; // ratings after which picks get noticeably better

export default function Home() {
  const server = useServerStatus();
  const { loaded, rated, ratingsList, count, profileId, rate, unrate, clear } = useRatings();
  const [tab, setTab] = useState<"rate" | "picks">("rate");
  const [models, setModels] = useState<ModelInfo[]>([]);
  const [model, setModel] = useState<string | null>(null);
  const [genres, setGenres] = useState<string[]>([]);

  useEffect(() => {
    if (server !== "up") return;
    api.models().then((ms) => {
      setModels(ms);
      setModel((cur) => cur ?? ms.find((m) => m.isDefault)?.key ?? ms[0]?.key ?? null);
    }).catch(() => {});
    api.genres().then(setGenres).catch(() => {});
  }, [server]);

  const current = models.find((m) => m.key === model);

  return (
    <main>
      <header className="header">
        <div>
          <h1 className="logo">Enigma</h1>
          <p className="tagline">Movie picks from people who share your taste, not from the crowd’s average.</p>
        </div>
        {models.length > 0 && (
          <label className="model-picker">
            <span className="muted small">Engine</span>
            <select value={model ?? ""} onChange={(e) => setModel(e.target.value)}>
              {models.map((m) => <option key={m.key} value={m.key}>{m.label}</option>)}
            </select>
          </label>
        )}
      </header>
      {current && <p className="model-desc muted small">{current.description}</p>}

      <ServerBanner state={server} />

      <nav className="tabs" role="tablist">
        <button role="tab" aria-selected={tab === "rate"} className={tab === "rate" ? "tab tab-on" : "tab"} onClick={() => setTab("rate")}>
          1 · Rate movies <span className="badge">{count}</span>
        </button>
        <button role="tab" aria-selected={tab === "picks"} className={tab === "picks" ? "tab tab-on" : "tab"} onClick={() => setTab("picks")} disabled={!count}>
          2 · Your picks
        </button>
        <div className="progress" aria-label={`${Math.min(count, GOOD_ENOUGH)} of ${GOOD_ENOUGH} ratings`}>
          <span style={{ width: `${Math.min(100, (count / GOOD_ENOUGH) * 100)}%` }} />
        </div>
        <span className="muted small progress-label">
          {count >= GOOD_ENOUGH ? "Great, your taste profile is solid" : `Rate ${GOOD_ENOUGH - count} more for better picks`}
        </span>
        {count > 0 && <button className="link-btn" onClick={clear}>Start over</button>}
      </nav>

      {loaded && server !== "down" && (tab === "rate" ? (
        <>
          <RateView genres={genres} rated={rated} onRate={rate} onClear={unrate} />
          {count > 0 && (
            <div className="sticky-cta">
              <button className="btn" onClick={() => { setTab("picks"); window.scrollTo({ top: 0 }); }}>
                See my picks →
              </button>
            </div>
          )}
        </>
      ) : (
        <PicksView model={model} genres={genres} ratings={ratingsList} rated={rated} profileId={profileId} onRate={rate} onClear={unrate} />
      ))}

      <footer className="footer muted small">
        Ratings data: <a href="https://grouplens.org/datasets/movielens/" target="_blank" rel="noreferrer">MovieLens</a> (F. M. Harper &amp; J. A. Konstan, 2015).
        Posters: <a href="https://www.themoviedb.org/" target="_blank" rel="noreferrer">TMDB</a>. This product uses the TMDB API but is not endorsed or certified by TMDB.
        Non-commercial side project.
      </footer>
    </main>
  );
}
