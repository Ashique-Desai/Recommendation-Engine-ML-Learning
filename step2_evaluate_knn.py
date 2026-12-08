"""
step2_evaluate_knn.py - train/test split + metrics, applied to baselines and user-kNN.

Run:  python step2_evaluate_knn.py
"""
import numpy as np
import pandas as pd
from common import load_ratings, split_per_user, rmse, mae, precision_recall_at_k


class UserKNN:
    """Mean-centered user-based kNN, trained ONLY on the training ratings."""

    def __init__(self, k=30):
        self.k = k

    def fit(self, train):
        self.users = np.sort(train["userId"].unique())
        self.items = np.sort(train["movieId"].unique())
        self.u_index = {u: n for n, u in enumerate(self.users)}
        self.i_index = {i: n for n, i in enumerate(self.items)}

        # Dense user x item matrix (fine for ml-latest-small: ~610 x 9k)
        R = np.zeros((len(self.users), len(self.items)))
        rows = train["userId"].map(self.u_index).to_numpy()
        cols = train["movieId"].map(self.i_index).to_numpy()
        R[rows, cols] = train["rating"].to_numpy()
        self.mask = (R > 0).astype(float)

        # Subtract each user's average so "harsh" and "generous" raters are comparable
        self.means = R.sum(1) / self.mask.sum(1)
        self.centered = (R - self.means[:, None]) * self.mask

        norms = np.linalg.norm(self.centered, axis=1) + 1e-9
        self.sim = (self.centered @ self.centered.T) / np.outer(norms, norms)
        np.fill_diagonal(self.sim, 0)          # a user isn't their own neighbour
        self.global_mean = train["rating"].mean()
        return self

    def _predict_row(self, u):
        """Predicted rating for every item, for user row u."""
        nbrs = np.argsort(-self.sim[u])[: self.k]
        w = self.sim[u, nbrs]
        num = w @ self.centered[nbrs]
        den = np.abs(w) @ self.mask[nbrs]      # only count neighbours who rated the item
        pred = self.means[u] + np.divide(num, den, out=np.zeros_like(num), where=den > 0)
        return np.clip(pred, 0.5, 5.0)

    def predict(self, user_id, movie_id):
        if user_id not in self.u_index or movie_id not in self.i_index:
            return self.global_mean            # fallback for unknown user/movie
        return self._predict_row(self.u_index[user_id])[self.i_index[movie_id]]

    def score_all_items(self, user_id):
        return pd.Series(self._predict_row(self.u_index[user_id]), index=self.items)


if __name__ == "__main__":
    ratings = load_ratings()
    train, test = split_per_user(ratings)
    print(f"train: {len(train):,} ratings   test: {len(test):,} ratings\n")

    # --- Baseline 0: always predict the global average. Every model must beat this. ---
    mu = train["rating"].mean()
    print(f"Global mean   RMSE={rmse(test.rating, np.full(len(test), mu)):.4f}  "
          f"MAE={mae(test.rating, np.full(len(test), mu)):.4f}")

    # --- Baseline 1: popularity ranking (same top list for everyone) ---
    counts = train.groupby("movieId").size().astype(float)
    p, r = precision_recall_at_k(lambda u: counts, train, test)
    print(f"Popularity    P@10={p:.4f}  R@10={r:.4f}")

    # --- Your user-kNN ---
    knn = UserKNN(k=30).fit(train)
    preds = [knn.predict(u, i) for u, i in zip(test.userId, test.movieId)]
    p, r = precision_recall_at_k(knn.score_all_items, train, test)
    print(f"User-kNN      RMSE={rmse(test.rating, preds):.4f}  MAE={mae(test.rating, preds):.4f}  "
          f"P@10={p:.4f}  R@10={r:.4f}")
