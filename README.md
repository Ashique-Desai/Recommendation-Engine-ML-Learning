# Recommendation Engine – ML Learning

A personal movie recommendation engine that I started on my local machine on **8 November 2026**.

## Why this project

I had two goals:

1. **Learn machine learning** by building a real recommender system from scratch.
2. **Find good content to watch.** I don't find IMDb-style recommendations satisfying. An IMDb rating is an aggregate of everyone's votes, so it ignores the taste of the individual viewer. A film rated 8.5 by the crowd might be a bad match for me, and a 6.8 might be exactly my kind of movie.

This project does what IMDb doesn't: it recommends movies based on **your** ratings and on the ratings of people whose taste is similar to yours. It uses two classic collaborative-filtering approaches:

- **User-based k-Nearest Neighbours (kNN) with cosine similarity**: find the users who rate movies most like you do, then recommend what they liked.
- **Matrix Factorization (Funk-style SVD)**: learn a hidden "taste vector" for each user and a "trait vector" for each movie, then predict ratings from how well they match.

## Dataset

The project uses the [MovieLens](https://grouplens.org/datasets/movielens/) **ml-latest-small** dataset from GroupLens Research. It has about 100,000 ratings of about 9,000 movies by 610 users. The dataset lives in `ml-latest-small/`. See [`ml-latest-small/README.txt`](ml-latest-small/README.txt) for its details and license terms. It is not for commercial use without permission from GroupLens.

## Project structure

| File | What it does |
|------|--------------|
| `common.py` | Shared helpers: loads the ratings, makes a reproducible per-user train/test split (20% of each user's ratings held out, seed 42), and defines the metrics (RMSE, MAE, Precision@10, Recall@10). Every model uses the same split so their scores can be compared. |
| `step2_evaluate_knn.py` | Compares two baselines (global mean, popularity ranking) with a mean-centred **user-kNN** model that uses cosine similarity (k = 30). |
| `step3_matrix_factorization.py` | A from-scratch NumPy **matrix factorization** model trained with SGD: `r̂(u,i) = μ + b_u + b_i + p_u · q_i`. If `scikit-surprise` is installed, it also compares the result with Surprise's `SVD` on the same split. |

## How the models work

### User-kNN with cosine similarity
1. Build a user × movie ratings matrix.
2. Subtract each user's average rating, so harsh and generous raters can be compared fairly.
3. Compute the cosine similarity between every pair of users.
4. To predict a rating for a movie, take a similarity-weighted average of how your 30 nearest neighbours rated it, and add your own average back.

### Matrix factorization
1. Model each rating as the global average, plus a user bias, plus a movie bias, plus the dot product of a user taste vector and a movie trait vector (100 latent factors).
2. Learn these values with stochastic gradient descent, using regularization to avoid memorising the training data.
3. Rank the movies you haven't seen by predicted score.

## Evaluation

The models are measured in two ways:
- **Rating accuracy**: RMSE and MAE, which show how close the predicted stars are to the real ones.
- **Recommendation quality**: Precision@10 and Recall@10, which show how many of the top 10 recommendations are movies the user actually rated 4 stars or more in the hidden test set.

## Running the project locally

### 1. Prerequisites
- Python 3.9 or newer
- Git

### 2. Clone the repository
```bash
git clone https://github.com/Ashique-Desai/Recommendation-Engine-ML-Learning.git
cd Recommendation-Engine-ML-Learning
```

### 3. Create a virtual environment and install dependencies
```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

pip install numpy pandas
pip install scikit-surprise      # optional, only needed for the Surprise SVD comparison
```

### 4. Train and test the models
Run each script from the project root so that `ml-latest-small/ratings.csv` can be found.

Each script does the whole pipeline in one go. It loads the ratings, splits them into train and test sets (80/20 per user, fixed seed, so every run uses the same split), trains the model on the training set only, and evaluates it on the held-out test set.

**Step 2: baselines and user-kNN**
```bash
python step2_evaluate_knn.py
```
This prints the size of the train and test sets, then the scores for:
- `Global mean`: RMSE and MAE for always predicting the average rating. Every model should beat this.
- `Popularity`: P@10 and R@10 for recommending the same most-rated movies to everyone.
- `User-kNN`: RMSE, MAE, P@10 and R@10 for the cosine-similarity kNN model.

This takes a few seconds.

**Step 3: matrix factorization**
```bash
python step3_matrix_factorization.py
```
This trains the from-scratch matrix factorization model for 20 epochs. After each epoch it prints the train and test RMSE, so you can watch the model learn and spot overfitting. It then prints the final RMSE, MAE, P@10 and R@10. If `scikit-surprise` is installed, it also trains Surprise's `SVD` on the same split for comparison.

This takes longer, a few minutes depending on your machine, because the SGD loop runs in pure Python.

### 5. Experiment
To try other settings, change the hyperparameters in the `__main__` block of each script:
- kNN: `UserKNN(k=30)`, the number of neighbours
- Matrix factorization: `MatrixFactorization(n_factors=100, lr=0.005, reg=0.02, n_epochs=20)`

The split and metrics are defined in `common.py`. Keep them the same across models so the scores stay comparable.

## Next ideas

- Add my own ratings and get personal top-N recommendations.
- Try item-based kNN and hybrid approaches.
- Tune the hyperparameters (k, number of factors, learning rate, regularization).
