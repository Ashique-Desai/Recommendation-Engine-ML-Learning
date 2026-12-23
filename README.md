# Recommendation Engine – ML Learning

A personal movie recommendation engine with a web frontend, called **Enigma**. I started it on my local machine on **8 November 2026**.

## Why this project

I had two goals:

1. **Learn machine learning** by building a real recommender system from scratch.
2. **Find good content to watch.** I don't find IMDb-style recommendations satisfying. An IMDb rating is an aggregate of everyone's votes, so it ignores the taste of the individual viewer. A film rated 8.5 by the crowd might be a bad match for me, and a 6.8 might be exactly my kind of movie.

Enigma does what IMDb doesn't: you rate a few movies you've seen, and it recommends movies based on **your** ratings and on the ratings of people whose taste is similar to yours.

## What's inside

- **Backend** (`backend/`): a FastAPI service that loads the MovieLens data, builds the recommendation models, and serves movies, recommendations and anonymous rating profiles.
- **Frontend** (`frontend/`): a Next.js app (exported as a static site) where you search and rate movies, then see your picks and your "taste twins".
- **Dataset** (`ml-latest-small/`): the MovieLens ratings the models learn from.

## The models

You can switch between two collaborative-filtering engines in the UI.

| Key | Name in the UI | How it works |
|-----|----------------|--------------|
| `knn-v1` (default) | Taste twins (user kNN) | Mean-centres your ratings, finds the 30 MovieLens users with the most similar taste (cosine similarity), and predicts each movie from how those users rated it compared with their own average. A movie is only ranked if at least 3 of your neighbours rated it. |
| `mf-v1` | Taste dimensions (matrix factorization) | Funk-style SVD trained with SGD: `r̂(u,i) = μ + b_u + b_i + p_u · q_i`, with 100 latent factors. A new visitor has no trained vector, so the backend "folds you in": it keeps the movie factors fixed and solves a small ridge regression for your bias and taste vector. This takes milliseconds, so the model doesn't need retraining for each visitor. |

Models are defined in `backend/app/recommenders/specs.py`. Each one has a stable key, so you add a new version (for example `mf-v2`) next to the old one instead of changing what an existing key means.

The trained matrix factorization model is saved to `backend/artifacts/mf-v1.npz`. At startup the backend loads it if it still matches the model settings and the data. Otherwise it retrains, which takes about a minute. kNN is rebuilt at every startup, which takes about a second.

## Dataset

The project uses the [MovieLens](https://grouplens.org/datasets/movielens/) **ml-latest-small** dataset from GroupLens Research: 100,836 ratings of 9,742 movies by 610 users. See [`ml-latest-small/README.txt`](ml-latest-small/README.txt) for its details and license terms. It is not for commercial use without permission from GroupLens.

## Project structure

```
.
├── backend/
│   ├── app/
│   │   ├── main.py                 # FastAPI entrypoint (/health, mounts /api/v1)
│   │   ├── config.py               # all settings, read from environment variables
│   │   ├── catalog.py              # movie metadata + training ratings
│   │   ├── posters.py              # optional TMDB posters
│   │   ├── api/v1/                 # routes and request/response schemas
│   │   ├── recommenders/           # knn.py, mf.py, specs.py, store.py
│   │   ├── services/               # recommendation logic (filters, taste twins)
│   │   └── db/                     # SQLAlchemy models for anonymous profiles
│   ├── artifacts/mf-v1.npz         # saved matrix factorization model
│   ├── tests/test_api.py
│   ├── requirements.txt
│   ├── requirements-dev.txt
│   └── Dockerfile
├── frontend/
│   ├── app/                        # Next.js page and layout
│   ├── components/                 # RateView, PicksView, TasteTwins, StarRating, ...
│   ├── lib/                        # api.ts (API client), types.ts, useRatings.ts
│   ├── .env.example
│   └── netlify.toml
├── ml-latest-small/                # MovieLens dataset
└── render.yaml                     # Render blueprint for the backend
```

## API

The backend serves interactive docs at `http://localhost:8000/docs`. The main endpoints are:

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/health` | Status and the loaded models |
| GET | `/api/v1/models` | Available recommendation engines |
| GET | `/api/v1/movies/popular` | Most-rated movies, optionally by genre |
| GET | `/api/v1/movies/search?q=` | Search movies by title |
| GET | `/api/v1/movies/{id}/poster` | Redirects to the poster image (when a TMDB key is set) |
| GET | `/api/v1/genres` | List of genres |
| POST | `/api/v1/recommendations` | Recommendations from `ratings` or a `profileId`, with an optional model, limit and genre filter |
| POST/GET/PUT/DELETE | `/api/v1/profiles/...` | Create an anonymous profile and manage its ratings |

Your ratings are kept in the browser's localStorage, so the UI keeps working if the backend is asleep. They are also copied to an anonymous profile in the database in the background.

## Running the project locally

### 1. Prerequisites
- Python 3.12 (3.10 or newer should work)
- Node.js 20 or newer
- Git

### 2. Clone the repository
```bash
git clone https://github.com/Ashique-Desai/Recommendation-Engine-ML-Learning.git
cd Recommendation-Engine-ML-Learning
```

### 3. Start the backend
```bash
cd backend
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt

# The backend reads the dataset from DATA_DIR (default: backend/data)
export DATA_DIR=../ml-latest-small # Windows PowerShell: $env:DATA_DIR="../ml-latest-small"
fastapi dev app/main.py
```
The API runs at `http://localhost:8000`, with docs at `http://localhost:8000/docs`. Locally it uses a SQLite database (`backend/local.db`).

You can also put settings in `backend/.env`. The optional ones are:

| Variable | Default | Purpose |
|----------|---------|---------|
| `DATA_DIR` | `backend/data` | Folder with `movies.csv`, `links.csv` and `ratings.csv` |
| `ENABLED_MODELS` | `knn-v1,mf-v1` | Models to load. The first one is the default |
| `TRAIN_MISSING_ON_STARTUP` | `true` | Retrain a model at startup if its saved file is missing or out of date |
| `MIN_ITEM_RATINGS` | `5` | Hide movies with fewer ratings than this |
| `DATABASE_URL` | SQLite file | For example a Postgres URL: `postgresql+psycopg://user:pass@host/db?sslmode=require` |
| `CORS_ORIGINS` | `http://localhost:3000` | Comma-separated frontends allowed to call the API |
| `CORS_ORIGIN_REGEX` | unset | For example `https://.*\.vercel\.app` |
| `TMDB_API_KEY` | unset | Free [TMDB](https://www.themoviedb.org/settings/api) key for real posters. Without it, the UI shows generated posters |

### 4. Start the frontend
In a second terminal:
```bash
cd frontend
cp .env.example .env.local         # sets NEXT_PUBLIC_API_URL=http://localhost:8000
npm install
npm run dev
```
Open `http://localhost:3000`, rate some movies (about 10 gives noticeably better picks), then open the picks tab.

### 5. Run the tests
```bash
cd backend
source .venv/bin/activate
DATA_DIR=../ml-latest-small pytest
```

## Deployment

The frontend builds to a static site (`npm run build` writes to `frontend/out/`), so it can be hosted on any static host. `frontend/netlify.toml` is set up for Netlify. Set `NEXT_PUBLIC_API_URL` to your backend's URL.

The backend can run on any Python host. `render.yaml` (Render) and `backend/Dockerfile` are included. In production, set `DATABASE_URL` to a Postgres database, `CORS_ORIGINS` to the frontend's URL and `DATA_DIR` to the folder with the dataset.

## Next ideas

- Add a training/evaluation script that compares models (RMSE, MAE, Precision@10, Recall@10) on a fixed train/test split.
- Try new model versions (for example `mf-v2` with different hyperparameters) side by side with the current ones.
