import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app

# Toy Story, Matrix, Shawshank, Pulp Fiction, Notting Hill
RATINGS = [{"movieId": 1, "rating": 4.5}, {"movieId": 2571, "rating": 5}, {"movieId": 318, "rating": 5},
           {"movieId": 296, "rating": 4}, {"movieId": 2671, "rating": 1.5}]


@pytest.fixture(scope="module")
def client(tmp_path_factory):
    db = tmp_path_factory.mktemp("db") / "test.db"
    app = create_app(Settings(database_url=f"sqlite:///{db}", enabled_models="knn-v1,mf-v1"))
    with TestClient(app) as c:
        yield c


def test_health_and_models(client):
    assert client.get("/health").json()["status"] == "ok"
    models = client.get("/api/v1/models").json()["items"]
    assert [m["key"] for m in models] == ["knn-v1", "mf-v1"]
    assert models[0]["isDefault"]


def test_search_moves_leading_article(client):
    titles = [m["title"] for m in client.get("/api/v1/movies/search", params={"q": "the matrix"}).json()["items"]]
    assert "The Matrix" in titles


@pytest.mark.parametrize("model", ["knn-v1", "mf-v1"])
def test_recommendations(client, model):
    r = client.post("/api/v1/recommendations", json={"ratings": RATINGS, "model": model, "limit": 10})
    assert r.status_code == 200, r.text
    body = r.json()
    ids = [i["movie"]["id"] for i in body["items"]]
    assert len(ids) == 10 and not set(ids) & {x["movieId"] for x in RATINGS}
    assert all(0.5 <= i["predictedRating"] <= 5 for i in body["items"])
    assert body["items"][0]["reason"] and len(body["tasteTwins"]) == 5


def test_genre_filter_and_unknown_model(client):
    body = client.post("/api/v1/recommendations", json={"ratings": RATINGS, "genres": ["Animation"]}).json()
    assert all("Animation" in i["movie"]["genres"] for i in body["items"])
    assert client.post("/api/v1/recommendations", json={"ratings": RATINGS, "model": "nope"}).status_code == 404
    assert client.post("/api/v1/recommendations", json={"ratings": []}).status_code == 422


def test_profile_roundtrip(client):
    pid = client.post("/api/v1/profiles", json={"ratings": RATINGS[:2]}).json()["id"]
    assert client.put(f"/api/v1/profiles/{pid}/ratings/318", json={"rating": 5}).status_code == 204
    assert client.delete(f"/api/v1/profiles/{pid}/ratings/1").status_code == 204
    got = {r["movieId"] for r in client.get(f"/api/v1/profiles/{pid}").json()["ratings"]}
    assert got == {2571, 318}
    r = client.post("/api/v1/recommendations", json={"profileId": pid})
    assert r.status_code == 200 and r.json()["items"]


def test_poster_without_key_is_404(client):
    assert client.get("/api/v1/movies/1/poster").status_code == 404
    assert client.get("/api/v1/movies/999999999/poster").status_code == 404


def test_poster_redirects_to_provider_url(client):
    from app.api.deps import get_posters
    from app.posters import PosterProvider

    class Fake(PosterProvider):
        def poster_url(self, tmdb_id):
            return f"https://img.example/{tmdb_id}.jpg"

    client.app.dependency_overrides[get_posters] = Fake
    try:
        r = client.get("/api/v1/movies/1/poster", follow_redirects=False)
    finally:
        client.app.dependency_overrides.clear()
    assert r.status_code == 307 and r.headers["location"] == "https://img.example/862.jpg"  # Toy Story


def test_tmdb_provider_caches(tmp_path):
    import httpx
    from app.posters import TmdbPosterProvider

    calls = []

    def handler(req: httpx.Request):
        calls.append(req.url.path)
        if req.url.path.endswith("/862"):
            return httpx.Response(200, json={"poster_path": "/toy.jpg"})
        return httpx.Response(404)

    p = TmdbPosterProvider("k", tmp_path / "posters.json")
    p._client = httpx.Client(transport=httpx.MockTransport(handler))
    assert p.poster_url(862) == "https://image.tmdb.org/t/p/w342/toy.jpg"
    assert p.poster_url(862) and p.poster_url(1) is None and p.poster_url(1) is None
    assert len(calls) == 2
    # The disk cache survives a restart.
    assert TmdbPosterProvider("k", tmp_path / "posters.json").poster_url(862).endswith("/toy.jpg")
