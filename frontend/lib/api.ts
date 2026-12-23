// The only file that knows URLs. Swap the backend (or add /api/v2) here.
import type { ModelInfo, Movie, Rating, RecommendRequest, RecommendResponse } from "./types";

export const API_URL = (process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000").replace(/\/$/, "");
const V1 = `${API_URL}/api/v1`;

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
  }
}

async function request<T>(url: string, init?: RequestInit): Promise<T> {
  const res = await fetch(url, {
    ...init,
    headers: { "Content-Type": "application/json", ...init?.headers },
  });
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const body = await res.json();
      detail = typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail);
    } catch {}
    throw new ApiError(res.status, detail);
  }
  return res.status === 204 ? (undefined as T) : res.json();
}

const json = (body: unknown) => JSON.stringify(body);

export const api = {
  health: () => request<{ status: string }>(`${API_URL}/health`),
  models: () => request<{ items: ModelInfo[] }>(`${V1}/models`).then((r) => r.items),
  genres: () => request<string[]>(`${V1}/genres`),
  popular: (opts: { limit?: number; offset?: number; genre?: string | null } = {}) => {
    const p = new URLSearchParams({ limit: String(opts.limit ?? 30), offset: String(opts.offset ?? 0) });
    if (opts.genre) p.set("genre", opts.genre);
    return request<{ items: Movie[] }>(`${V1}/movies/popular?${p}`).then((r) => r.items);
  },
  search: (q: string) =>
    request<{ items: Movie[] }>(`${V1}/movies/search?${new URLSearchParams({ q })}`).then((r) => r.items),
  // An image URL, not JSON: the backend redirects to the poster or answers 404.
  posterUrl: (movieId: number) => `${V1}/movies/${movieId}/poster`,
  recommend: (body: RecommendRequest) =>
    request<RecommendResponse>(`${V1}/recommendations`, { method: "POST", body: json(body) }),

  // Anonymous profiles persisted in the backend database.
  createProfile: (ratings: Rating[]) =>
    request<{ id: string; ratings: Rating[] }>(`${V1}/profiles`, { method: "POST", body: json({ ratings }) }),
  getProfile: (id: string) => request<{ id: string; ratings: Rating[] }>(`${V1}/profiles/${id}`),
  setRating: (id: string, movieId: number, rating: number) =>
    request<void>(`${V1}/profiles/${id}/ratings/${movieId}`, { method: "PUT", body: json({ rating }) }),
  deleteRating: (id: string, movieId: number) =>
    request<void>(`${V1}/profiles/${id}/ratings/${movieId}`, { method: "DELETE" }),
  replaceRatings: (id: string, ratings: Rating[]) =>
    request<void>(`${V1}/profiles/${id}/ratings`, { method: "PUT", body: json({ ratings }) }),
};
