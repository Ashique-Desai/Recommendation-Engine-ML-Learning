"""
step3_matrix_factorization.py - Funk-style "SVD" written from scratch with NumPy,
then compared to Surprise's SVD on the SAME split.

Prediction:  r_hat(u, i) = mu + b_u + b_i + p_u . q_i
Run:  python step3_matrix_factorization.py
"""
import numpy as np
import pandas as pd
from common import load_ratings, split_per_user, rmse, mae, precision_recall_at_k


class MatrixFactorization:
    # Defaults match Surprise's SVD so the comparison is fair
    def __init__(self, n_factors=100, lr=0.005, reg=0.02, n_epochs=20, seed=42):
        self.n_factors, self.lr, self.reg, self.n_epochs = n_factors, lr, reg, n_epochs
        self.rng = np.random.default_rng(seed)

    def fit(self, train, test=None):
        self.u_index = {u: n for n, u in enumerate(train["userId"].unique())}
        self.i_index = {i: n for n, i in enumerate(train["movieId"].unique())}
        self.items = np.array(list(self.i_index.keys()))
        users = train["userId"].map(self.u_index).to_numpy()
        items = train["movieId"].map(self.i_index).to_numpy()
        r = train["rating"].to_numpy()

        n_u, n_i, f = len(self.u_index), len(self.i_index), self.n_factors
        self.mu = r.mean()                          # global average
        self.bu = np.zeros(n_u)                     # user bias: "rates everything high"
        self.bi = np.zeros(n_i)                     # item bias: "everyone likes this film"
        self.P = self.rng.normal(0, 0.1, (n_u, f))  # user taste vectors
        self.Q = self.rng.normal(0, 0.1, (n_i, f))  # movie trait vectors

        lr, reg = self.lr, self.reg
        for epoch in range(self.n_epochs):
            for idx in self.rng.permutation(len(r)):    # SGD: one rating at a time
                u, i = users[idx], items[idx]
                err = r[idx] - (self.mu + self.bu[u] + self.bi[i] + self.P[u] @ self.Q[i])

                # Nudge each parameter in the direction that shrinks the error.
                # The "- reg * x" part (regularization) pulls values toward 0,
                # which stops the model from memorising the training data.
                self.bu[u] += lr * (err - reg * self.bu[u])
                self.bi[i] += lr * (err - reg * self.bi[i])
                p_u = self.P[u].copy()
                self.P[u] += lr * (err * self.Q[i] - reg * self.P[u])
                self.Q[i] += lr * (err * p_u - reg * self.Q[i])

            msg = f"epoch {epoch + 1:2d}  train RMSE={self.evaluate(train):.4f}"
            if test is not None:
                msg += f"  test RMSE={self.evaluate(test):.4f}"
            print(msg)
        return self

    def predict(self, user_id, movie_id):
        u, i = self.u_index.get(user_id), self.i_index.get(movie_id)
        pred = self.mu
        if u is not None: pred += self.bu[u]
        if i is not None: pred += self.bi[i]
        if u is not None and i is not None: pred += self.P[u] @ self.Q[i]
        return float(np.clip(pred, 0.5, 5.0))

    def evaluate(self, df):
        preds = [self.predict(u, i) for u, i in zip(df.userId, df.movieId)]
        return rmse(df.rating, preds)

    def score_all_items(self, user_id):
        u = self.u_index[user_id]
        return pd.Series(self.bi + self.Q @ self.P[u], index=self.items)


if __name__ == "__main__":
    ratings = load_ratings()
    train, test = split_per_user(ratings)       # same seed -> same split as step 2

    print("Training my matrix factorization...")
    mf = MatrixFactorization().fit(train, test)
    preds = [mf.predict(u, i) for u, i in zip(test.userId, test.movieId)]
    p, r = precision_recall_at_k(mf.score_all_items, train, test)
    print(f"\nMy MF         RMSE={rmse(test.rating, preds):.4f}  MAE={mae(test.rating, preds):.4f}  "
          f"P@10={p:.4f}  R@10={r:.4f}")

    # ---- Surprise's SVD on the exact same train/test rows ----
    try:
        from surprise import SVD, Dataset, Reader
    except ImportError:
        print("\nInstall Surprise to compare:  pip install scikit-surprise")
    else:
        reader = Reader(rating_scale=(0.5, 5.0))
        trainset = Dataset.load_from_df(train[["userId", "movieId", "rating"]], reader).build_full_trainset()
        algo = SVD(random_state=42).fit(trainset)
        s_preds = [algo.predict(u, i).est for u, i in zip(test.userId, test.movieId)]
        print(f"Surprise SVD  RMSE={rmse(test.rating, s_preds):.4f}  MAE={mae(test.rating, s_preds):.4f}")
