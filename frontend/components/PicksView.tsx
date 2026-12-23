"use client";
// Step 2: recommendations from the selected model, plus who they came from.
import { useCallback, useEffect, useState } from "react";
import { api } from "@/lib/api";
import type { Movie, Rating, RecommendResponse } from "@/lib/types";
import type { RatedMovie } from "@/lib/useRatings";
import { GenreChips } from "./GenreChips";
import { MovieCard } from "./MovieCard";
import { TasteTwins } from "./TasteTwins";

interface Props {
  model: string | null;
  genres: string[];
  ratings: Rating[];
  rated: Record<number, RatedMovie>;
  profileId: string | null;
  onRate: (movie: Movie, rating: number) => void;
  onClear: (movieId: number) => void;
}

export function PicksView({ model, genres, ratings, rated, profileId, onRate, onClear }: Props) {
  const [filter, setFilter] = useState<string[]>([]);
  const [result, setResult] = useState<RecommendResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  // Ratings snapshot used for the last request; re-fetch only when asked.
  const [basis, setBasis] = useState(ratings);

  const fetchPicks = useCallback(async (input: Rating[], genresFilter: string[]) => {
    if (!input.length) return;
    setLoading(true);
    setError(null);
    try {
      setResult(await api.recommend({ ratings: input, profileId, model, limit: 24, genres: genresFilter }));
      setBasis(input);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setLoading(false);
    }
  }, [model, profileId]);

  useEffect(() => {
    if (model) void fetchPicks(ratings, filter);
  }, [model, filter]);

  const stale = ratings.length !== basis.length ||
    ratings.some((r) => basis.find((b) => b.movieId === r.movieId)?.rating !== r.rating);

  if (!ratings.length) {
    return <p className="empty">Rate a few movies first and your picks will appear here.</p>;
  }

  return (
    <div className="picks-layout">
      <section>
        <div className="toolbar">
          <GenreChips genres={genres} selected={filter}
            onToggle={(g) => setFilter((f) => (f.includes(g) ? f.filter((x) => x !== g) : [...f, g]))} />
        </div>
        {stale && (
          <div className="notice">
            Your ratings changed.{" "}
            <button className="btn btn-small" onClick={() => fetchPicks(ratings, filter)}>Refresh picks</button>
          </div>
        )}
        {error && <p className="error">Couldn’t get recommendations: {error}</p>}
        {loading && !result && <p className="muted">Finding people who share your taste…</p>}
        <div className={`grid${loading ? " loading" : ""}`}>
          {result?.items.map((item) => (
            <MovieCard key={item.movie.id} movie={item.movie} rating={rated[item.movie.id]?.rating ?? null} onRate={onRate} onClear={onClear}>
              <p className="predicted">
                We think you’d give it <strong>{item.predictedRating.toFixed(1)}★</strong>
              </p>
              {item.reason && (
                <p className="reason small">
                  {item.reason.text}
                  {item.reason.becauseMovie && <> <em>{item.reason.becauseMovie.title}</em></>}
                </p>
              )}
            </MovieCard>
          ))}
        </div>
        {result && result.items.length === 0 && <p className="muted">No picks for that genre combination yet. Try fewer filters.</p>}
      </section>
      {result && <TasteTwins twins={result.tasteTwins} />}
    </div>
  );
}
