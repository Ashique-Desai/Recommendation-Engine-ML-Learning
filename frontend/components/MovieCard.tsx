"use client";
import type { ReactNode } from "react";
import type { Movie } from "@/lib/types";
import { Poster } from "./Poster";
import { StarRating } from "./StarRating";

interface Props {
  movie: Movie;
  rating: number | null;
  onRate: (movie: Movie, rating: number) => void;
  onClear: (movieId: number) => void;
  children?: ReactNode; // extra content, e.g. a recommendation reason
}

export function MovieCard({ movie, rating, onRate, onClear, children }: Props) {
  return (
    <article className={`card${rating ? " card-rated" : ""}`}>
      <Poster movie={movie} />
      <div className="card-body">
        <h3 className="card-title" title={movie.title}>
          {movie.title} {movie.year && <span className="muted">({movie.year})</span>}
        </h3>
        <p className="card-genres">{movie.genres.slice(0, 3).join(" · ")}</p>
        {children}
        <div className="card-foot">
          <StarRating
            value={rating}
            onChange={(v) => onRate(movie, v)}
            onClear={() => onClear(movie.id)}
            label={`Rate ${movie.title}`}
          />
          {rating !== null && (
            <button className="link-btn" onClick={() => onClear(movie.id)} aria-label={`Remove rating for ${movie.title}`}>
              clear
            </button>
          )}
        </div>
        <div className="card-links">
          {movie.imdbUrl && <a href={movie.imdbUrl} target="_blank" rel="noreferrer">IMDb</a>}
          {movie.tmdbUrl && <a href={movie.tmdbUrl} target="_blank" rel="noreferrer">TMDB</a>}
        </div>
      </div>
    </article>
  );
}
