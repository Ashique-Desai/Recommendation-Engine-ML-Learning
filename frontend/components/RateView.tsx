"use client";
// Step 1: build a taste profile by rating movies you've seen.
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import type { Movie } from "@/lib/types";
import type { RatedMovie } from "@/lib/useRatings";
import { GenreChips } from "./GenreChips";
import { MovieCard } from "./MovieCard";
import { StarRating } from "./StarRating";

const PAGE = 30;

interface Props {
  genres: string[];
  rated: Record<number, RatedMovie>;
  onRate: (movie: Movie, rating: number) => void;
  onClear: (movieId: number) => void;
}

export function RateView({ genres, rated, onRate, onClear }: Props) {
  const [query, setQuery] = useState("");
  const [genre, setGenre] = useState<string | null>(null);
  const [movies, setMovies] = useState<Movie[]>([]);
  const [offset, setOffset] = useState(0);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Popular list (reset when genre changes) or search results (debounced).
  useEffect(() => {
    let cancelled = false;
    const q = query.trim();
    const t = setTimeout(
      async () => {
        setLoading(true);
        setError(null);
        try {
          const items = q ? await api.search(q) : await api.popular({ limit: PAGE, genre });
          if (!cancelled) {
            setMovies(items);
            setOffset(items.length);
          }
        } catch (e) {
          if (!cancelled) setError((e as Error).message);
        } finally {
          if (!cancelled) setLoading(false);
        }
      },
      q ? 250 : 0,
    );
    return () => {
      cancelled = true;
      clearTimeout(t);
    };
  }, [query, genre]);

  const loadMore = async () => {
    setLoading(true);
    try {
      const more = await api.popular({ limit: PAGE, offset, genre });
      setMovies((m) => [...m, ...more]);
      setOffset((o) => o + more.length);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setLoading(false);
    }
  };

  const yours = Object.values(rated).sort((a, b) => b.rating - a.rating);

  return (
    <div className="rate-layout">
      <section>
        <div className="toolbar">
          <input
            className="search"
            type="search"
            placeholder="Search for a movie you've seen…"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            aria-label="Search movies"
          />
        </div>
        {!query && <GenreChips genres={genres} selected={genre ? [genre] : []} onToggle={(g) => setGenre(g === genre ? null : g)} />}
        <p className="muted small hint">
          {query ? `Results for “${query}”` : `Most-watched${genre ? ` ${genre}` : ""} movies. Rate the ones you've seen; skip the rest.`}
        </p>
        {error && <p className="error">Couldn’t load movies: {error}</p>}
        <div className="grid">
          {movies.map((m) => (
            <MovieCard key={m.id} movie={m} rating={rated[m.id]?.rating ?? null} onRate={onRate} onClear={onClear} />
          ))}
        </div>
        {!loading && query && movies.length === 0 && <p className="muted">No movies match “{query}”.</p>}
        {loading && <p className="muted">Loading…</p>}
        {!query && !loading && movies.length >= PAGE && (
          <button className="btn btn-ghost load-more" onClick={loadMore}>
            Show more movies
          </button>
        )}
      </section>

      <aside className="your-ratings">
        <h2>Your ratings ({yours.length})</h2>
        {yours.length === 0 ? (
          <p className="muted small">Nothing yet. Click the stars on any movie; click the left half of a star for a half star.</p>
        ) : (
          <ul>
            {yours.map(({ movie, rating }) => (
              <li key={movie.id}>
                <span className="yr-title" title={movie.title}>{movie.title}</span>
                <StarRating size="sm" value={rating} onChange={(v) => onRate(movie, v)} onClear={() => onClear(movie.id)} label={`Rate ${movie.title}`} />
                <button className="icon-btn" onClick={() => onClear(movie.id)} aria-label={`Remove ${movie.title}`}>×</button>
              </li>
            ))}
          </ul>
        )}
      </aside>
    </div>
  );
}
