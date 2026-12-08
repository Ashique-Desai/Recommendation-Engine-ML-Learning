"""
common.py - shared helpers used by step 2 and step 3.

Everything that must be IDENTICAL across models lives here:
the data loading, the train/test split, and the metrics.
If each model used its own split, their scores couldn't be compared.
"""
import numpy as np
import pandas as pd

RATINGS_PATH = "ml-latest-small/ratings.csv"   # change if your file lives elsewhere


def load_ratings(path=RATINGS_PATH):
    # columns: userId, movieId, rating, timestamp
    return pd.read_csv(path)


def split_per_user(ratings, test_frac=0.2, seed=42):
    """Hide a random 20% of EACH user's ratings as the test set.

    Splitting per user (instead of shuffling all rows) guarantees every
    user still has ratings in train, so the model knows something about them.
    The fixed seed means you get the same split every run.
    """
    rng = np.random.default_rng(seed)
    test_idx = []
    for _, group in ratings.groupby("userId"):
        n_test = int(len(group) * test_frac)
        if n_test > 0:
            test_idx.extend(rng.choice(group.index, size=n_test, replace=False))
    test = ratings.loc[test_idx]
    train = ratings.drop(index=test_idx)
    return train.reset_index(drop=True), test.reset_index(drop=True)


# ---------- Rating-prediction metrics: "how close are the predicted stars?" ----------

def rmse(y_true, y_pred):
    y_true, y_pred = np.asarray(y_true), np.asarray(y_pred)
    return float(np.sqrt(np.mean((y_true - y_pred) ** 2)))


def mae(y_true, y_pred):
    y_true, y_pred = np.asarray(y_true), np.asarray(y_pred)
    return float(np.mean(np.abs(y_true - y_pred)))


# ---------- Ranking metrics: "is the top-10 list any good?" ----------

def precision_recall_at_k(score_all_items, train, test, k=10, threshold=4.0):
    """
    score_all_items(user_id) -> pandas Series indexed by movieId with a score
    for every movie the model knows about. Higher = recommend more.

    For each user: remove movies they already rated in train, take the top k,
    and check how many are movies they rated >= threshold in the hidden test set.
    """
    seen = train.groupby("userId")["movieId"].apply(set)
    liked = test[test["rating"] >= threshold].groupby("userId")["movieId"].apply(set)

    precisions, recalls = [], []
    for user_id, relevant in liked.items():
        scores = score_all_items(user_id)
        scores = scores.drop(index=list(seen.get(user_id, set())), errors="ignore")
        top_k = set(scores.nlargest(k).index)
        hits = len(top_k & relevant)
        precisions.append(hits / k)
        recalls.append(hits / len(relevant))
    return float(np.mean(precisions)), float(np.mean(recalls))
