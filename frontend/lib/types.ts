// Mirrors backend/app/api/v1/schemas.py. Keep the two in sync.

export interface Movie {
  id: number;
  title: string;
  year: number | null;
  genres: string[];
  numRatings: number;
  imdbUrl: string | null;
  tmdbUrl: string | null;
}

export interface ModelInfo {
  key: string;
  label: string;
  description: string;
  isDefault: boolean;
}

export interface Rating {
  movieId: number;
  rating: number;
}

export interface RecommendationItem {
  movie: Movie;
  score: number;
  predictedRating: number;
  reason: { text: string; becauseMovie: Movie | null } | null;
}

export interface TasteTwin {
  userId: number;
  similarity: number;
  sharedCount: number;
  numRatings: number;
  bothLoved: Movie[];
}

export interface RecommendResponse {
  model: string;
  items: RecommendationItem[];
  tasteTwins: TasteTwin[];
  ignoredMovieIds: number[];
}

export interface RecommendRequest {
  ratings: Rating[];
  profileId?: string | null;
  model?: string | null;
  limit?: number;
  genres?: string[];
}
