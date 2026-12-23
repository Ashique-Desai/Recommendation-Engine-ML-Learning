"use client";
// Your ratings live in localStorage (instant, works offline) and are mirrored
// to an anonymous profile in the backend database in the background. If the
// backend is down or asleep the UI keeps working; sync catches up later.
import { useCallback, useEffect, useRef, useState } from "react";
import { api, ApiError } from "./api";
import type { Movie, Rating } from "./types";

export interface RatedMovie {
  movie: Movie;
  rating: number;
}

const KEY_RATINGS = "enigma.v1.ratings";
const KEY_PROFILE = "enigma.v1.profileId";

function read<T>(key: string, fallback: T): T {
  try {
    const raw = localStorage.getItem(key);
    return raw ? (JSON.parse(raw) as T) : fallback;
  } catch {
    return fallback;
  }
}

function write(key: string, value: unknown) {
  try {
    localStorage.setItem(key, JSON.stringify(value));
  } catch {}
}

export function useRatings() {
  const [rated, setRated] = useState<Record<number, RatedMovie>>({});
  const [profileId, setProfileId] = useState<string | null>(null);
  const [loaded, setLoaded] = useState(false);
  const creating = useRef<Promise<string | null> | null>(null);

  useEffect(() => {
    setRated(read(KEY_RATINGS, {}));
    setProfileId(read<string | null>(KEY_PROFILE, null));
    setLoaded(true);
  }, []);

  useEffect(() => {
    if (loaded) write(KEY_RATINGS, rated);
  }, [rated, loaded]);

  const toList = (r: Record<number, RatedMovie>): Rating[] =>
    Object.values(r).map(({ movie, rating }) => ({ movieId: movie.id, rating }));

  // Returns a profile id, creating the profile (with all current ratings) if needed.
  const ensureProfile = useCallback(
    async (current: Record<number, RatedMovie>): Promise<string | null> => {
      if (profileId) return profileId;
      creating.current ??= api
        .createProfile(toList(current))
        .then((p) => {
          setProfileId(p.id);
          write(KEY_PROFILE, p.id);
          return p.id;
        })
        .catch(() => null)
        .finally(() => (creating.current = null));
      return creating.current;
    },
    [profileId],
  );

  const sync = useCallback(
    async (next: Record<number, RatedMovie>, op: (id: string) => Promise<void>) => {
      const id = await ensureProfile(next);
      if (!id) return;
      try {
        await op(id);
      } catch (e) {
        // Profile vanished (e.g. database was reset): start a fresh one.
        if (e instanceof ApiError && e.status === 404) {
          setProfileId(null);
          write(KEY_PROFILE, null);
        }
      }
    },
    [ensureProfile],
  );

  // Latest ratings without re-creating callbacks on every change.
  const ratedRef = useRef(rated);
  ratedRef.current = rated;

  const rate = useCallback(
    (movie: Movie, rating: number) => {
      const next = { ...ratedRef.current, [movie.id]: { movie, rating } };
      ratedRef.current = next;
      setRated(next);
      void sync(next, (id) => api.setRating(id, movie.id, rating));
    },
    [sync],
  );

  const unrate = useCallback(
    (movieId: number) => {
      const { [movieId]: _, ...next } = ratedRef.current;
      ratedRef.current = next;
      setRated(next);
      void sync(next, (id) => api.deleteRating(id, movieId));
    },
    [sync],
  );

  const clear = useCallback(() => {
    setRated({});
    if (profileId) void api.replaceRatings(profileId, []).catch(() => {});
  }, [profileId]);

  return {
    loaded,
    rated,
    ratingsList: toList(rated),
    count: Object.keys(rated).length,
    profileId,
    rate,
    unrate,
    clear,
  };
}
