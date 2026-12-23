"use client";
// The real poster (via the backend's TMDB lookup) fades in over a generated
// gradient. If there is none (no TMDB key, no poster, offline), the gradient
// with the title stays.
import { useState } from "react";
import { api } from "@/lib/api";
import type { Movie } from "@/lib/types";

function hue(n: number) {
  return (n * 137.508) % 360; // golden angle -> well spread colours
}

export function Poster({ movie, small = false }: { movie: Movie; small?: boolean }) {
  const h = hue(movie.id);
  const [state, setState] = useState<"loading" | "loaded" | "failed">(movie.tmdbUrl ? "loading" : "failed");
  return (
    <div
      className={`poster${small ? " poster-sm" : ""}`}
      style={{ background: `linear-gradient(150deg, hsl(${h} 55% 42%), hsl(${(h + 50) % 360} 60% 22%))` }}
      aria-hidden
    >
      {!small && state !== "loaded" && <span className="poster-title">{movie.title}</span>}
      {!small && state !== "loaded" && movie.year && <span className="poster-year">{movie.year}</span>}
      {state !== "failed" && (
        // eslint-disable-next-line @next/next/no-img-element -- static export, image is a redirect
        <img
          className={`poster-img${state === "loaded" ? " loaded" : ""}`}
          src={api.posterUrl(movie.id)}
          alt=""
          loading="lazy"
          decoding="async"
          onLoad={() => setState("loaded")}
          onError={() => setState("failed")}
        />
      )}
    </div>
  );
}
