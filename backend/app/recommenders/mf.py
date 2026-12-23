"""
mf.py - Funk-style "SVD" trained with SGD (same math as step3_matrix_factorization.py).

    r_hat(u, i) = mu + b_u + b_i + p_u . q_i

Training learns item biases b_i and item taste vectors q_i from MovieLens.
A website visitor has no trained p_u, so we "fold them in": keep mu, b_i, Q
fixed and solve a small ridge regression for (b_u, p_u) from the movies they
rated. That takes milliseconds, so no retraining is needed per visitor.
"""
import numpy as np
import pandas as pd

from .base import Profile, Reason, Recommender, Scores


class MatrixFactorization(Recommender):
    persist = True   # SGD in pure Python takes about a minute: train once, save to disk

    def __init__(self, n_factors=100, lr=0.005, reg=0.02, n_epochs=20, seed=42,
                 fold_in_reg=1.0, verbose=False):
        self.n_factors, self.lr, self.reg, self.n_epochs = n_factors, lr, reg, n_epochs
        self.seed = seed
        self.fold_in_reg = fold_in_reg     # ridge strength when folding in a new user
        self.verbose = verbose

    # ---------- training (unchanged from the research script) ----------

    def fit(self, ratings: pd.DataFrame) -> "MatrixFactorization":
        rng = np.random.default_rng(self.seed)
        u_index = {u: n for n, u in enumerate(ratings["userId"].unique())}
        i_index = {i: n for n, i in enumerate(ratings["movieId"].unique())}
        users = ratings["userId"].map(u_index).to_numpy()
        items = ratings["movieId"].map(i_index).to_numpy()
        r = ratings["rating"].to_numpy()

        n_u, n_i, f = len(u_index), len(i_index), self.n_factors
        mu = r.mean()
        bu, bi = np.zeros(n_u), np.zeros(n_i)
        P = rng.normal(0, 0.1, (n_u, f))
        Q = rng.normal(0, 0.1, (n_i, f))

        lr, reg = self.lr, self.reg
        for epoch in range(self.n_epochs):
            for idx in rng.permutation(len(r)):
                u, i = users[idx], items[idx]
                err = r[idx] - (mu + bu[u] + bi[i] + P[u] @ Q[i])
                bu[u] += lr * (err - reg * bu[u])
                bi[i] += lr * (err - reg * bi[i])
                p_u = P[u].copy()
                P[u] += lr * (err * Q[i] - reg * P[u])
                Q[i] += lr * (err * p_u - reg * Q[i])
            if self.verbose:
                pred = mu + bu[users] + bi[items] + np.einsum("ij,ij->i", P[users], Q[items])
                print(f"epoch {epoch + 1:2d}  train RMSE={np.sqrt(np.mean((r - pred) ** 2)):.4f}")

        self.load_state({
            "mu": np.array(mu), "bi": bi, "Q": Q, "P": P,
            "items": np.array(list(i_index.keys())), "users": np.array(list(u_index.keys())),
        })
        return self

    def state(self):
        return {"mu": np.array(self.mu), "bi": self.bi, "Q": self.Q, "P": self.P,
                "items": self.items, "users": self.users}

    def load_state(self, s):
        self.mu = float(s["mu"])
        self.bi, self.Q, self.P = s["bi"], s["Q"], s["P"]
        self.items, self.users = s["items"], s["users"]
        self.i_index = {int(i): n for n, i in enumerate(self.items)}
        self._Qn = self.Q / (np.linalg.norm(self.Q, axis=1, keepdims=True) + 1e-9)
        self._Pn = self.P / (np.linalg.norm(self.P, axis=1, keepdims=True) + 1e-9)

    # ---------- serving ----------

    def fold_in(self, profile: Profile) -> tuple[float, np.ndarray]:
        """Ridge regression for (b_u, p_u) given fixed mu, b_i, Q."""
        idx = [self.i_index[m] for m in profile if m in self.i_index]
        if not idx:
            return 0.0, np.zeros(self.n_factors_)
        y = np.array([profile[int(self.items[j])] for j in idx]) - self.mu - self.bi[idx]
        X = np.hstack([np.ones((len(idx), 1)), self.Q[idx]])
        A = X.T @ X + self.fold_in_reg * np.eye(X.shape[1])
        theta = np.linalg.solve(A, X.T @ y)
        return float(theta[0]), theta[1:]

    @property
    def n_factors_(self) -> int:
        return self.Q.shape[1]

    def score(self, profile: Profile) -> Scores:
        bu, pu = self.fold_in(profile)
        pred = np.clip(self.mu + bu + self.bi + self.Q @ pu, 0.5, 5.0)
        # Rank like the research script's score_all_items (b_i + q_i . p_u).
        rank = self.bi + self.Q @ pu
        return Scores(self.items, rank, pred, context={"pu": pu})

    def explain(self, profile, scores, movie_ids):
        # "Because you liked X": the liked movie whose taste vector is closest.
        mean = np.mean(list(profile.values()))
        liked = [m for m, r in profile.items() if r >= max(mean, 3.5) and m in self.i_index]
        if not liked:
            return {}
        L = self._Qn[[self.i_index[m] for m in liked]]
        out = {}
        for mid in movie_ids:
            sims = L @ self._Qn[self.i_index[mid]]
            out[mid] = Reason("Because you liked", because_movie_id=liked[int(np.argmax(sims))])
        return out

    def similar_users(self, profile, scores, n=5):
        pu = scores.context["pu"]
        sim = self._Pn @ (pu / (np.linalg.norm(pu) + 1e-9))
        top = np.argsort(-sim)[:n]
        return [(int(self.users[u]), float(sim[u])) for u in top]
