"""
knn.py - mean-centered user-based kNN (same math as step2_evaluate_knn.py).

For a new visitor we build their rating vector, mean-center it, find the k
training users with the highest cosine similarity ("taste twins"), and predict
each movie from how those twins rated it relative to their own average.
"""
import numpy as np
import pandas as pd

from .base import Profile, Reason, Recommender, Scores


class UserKNN(Recommender):
    persist = False   # fit() is just building a matrix: ~1s, no need to save it

    def __init__(self, k: int = 30, min_support: int = 3):
        self.k = k
        # Only rank a movie if at least this many neighbours rated it.
        # min_support=1 reproduces the research script exactly, but then a movie
        # one neighbour happened to love can jump to the top of the list.
        self.min_support = min_support

    def fit(self, ratings: pd.DataFrame) -> "UserKNN":
        self.users = np.sort(ratings["userId"].unique())
        self.items = np.sort(ratings["movieId"].unique())
        self.i_index = {int(i): n for n, i in enumerate(self.items)}
        u_index = {u: n for n, u in enumerate(self.users)}

        # Dense user x item matrix (fine for ml-latest-small: ~610 x 9.7k).
        R = np.zeros((len(self.users), len(self.items)), dtype=np.float32)
        R[ratings["userId"].map(u_index).to_numpy(), ratings["movieId"].map(self.i_index).to_numpy()] = (
            ratings["rating"].to_numpy()
        )
        self.R = R
        self.mask = (R > 0).astype(np.float32)
        self.means = R.sum(1) / self.mask.sum(1)
        self.centered = (R - self.means[:, None]) * self.mask
        self.norms = np.linalg.norm(self.centered, axis=1) + 1e-9
        self.global_mean = float(ratings["rating"].mean())
        return self

    def _profile_vector(self, profile: Profile) -> tuple[np.ndarray, np.ndarray, float]:
        x = np.zeros(len(self.items), dtype=np.float32)
        m = np.zeros_like(x)
        for mid, r in profile.items():
            j = self.i_index.get(mid)
            if j is not None:
                x[j], m[j] = r, 1.0
        mean = float(x.sum() / m.sum()) if m.sum() else self.global_mean
        xc = (x - mean) * m
        if np.linalg.norm(xc) < 1e-6:
            # User gave every movie the same rating -> centering wipes out the
            # signal. Center on the global mean instead so we still learn something.
            xc = (x - self.global_mean) * m
        return xc, m, mean

    def score(self, profile: Profile) -> Scores:
        xc, _, mean = self._profile_vector(profile)
        sim = (self.centered @ xc) / (self.norms * (np.linalg.norm(xc) + 1e-9))

        nbrs = np.argsort(-sim)[: self.k]
        w = sim[nbrs]
        num = w @ self.centered[nbrs]
        den = np.abs(w) @ self.mask[nbrs]          # only neighbours who rated the item count
        raw = mean + np.divide(num, den, out=np.zeros_like(num), where=den > 0)

        support = self.mask[nbrs].sum(0)
        # Rank on the unclipped value: many movies clip to 5.0 and would tie.
        rank = np.where(support >= self.min_support, raw, -np.inf)
        return Scores(self.items, rank, np.clip(raw, 0.5, 5.0),
                      context={"sim": sim, "nbrs": nbrs, "support": support})

    def explain(self, profile, scores, movie_ids):
        nbrs = scores.context["nbrs"]
        out = {}
        for mid in movie_ids:
            j = self.i_index[mid]
            rated = self.R[nbrs, j][self.mask[nbrs, j] > 0]
            out[mid] = Reason(
                f"{len(rated)} of your {len(nbrs)} taste twins rated it, "
                f"averaging {rated.mean():.1f}★"
            )
        return out

    def similar_users(self, profile, scores, n=5):
        sim = scores.context["sim"]
        return [(int(self.users[u]), float(sim[u])) for u in scores.context["nbrs"][:n]]
