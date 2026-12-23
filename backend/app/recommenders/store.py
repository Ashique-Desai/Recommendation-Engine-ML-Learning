"""
store.py - builds the enabled models at startup: load from disk, or train.
"""
import hashlib
import logging
import time
from pathlib import Path

import pandas as pd

from .base import Recommender
from .specs import SPECS, ModelSpec

log = logging.getLogger(__name__)


def data_fingerprint(ratings: pd.DataFrame) -> str:
    h = hashlib.sha1(pd.util.hash_pandas_object(ratings[["userId", "movieId", "rating"]], index=False).values)
    return h.hexdigest()[:16]


def artifact_path(artifacts_dir: Path, spec: ModelSpec) -> Path:
    return artifacts_dir / f"{spec.key}.npz"


def train_and_save(spec: ModelSpec, ratings: pd.DataFrame, artifacts_dir: Path) -> Recommender:
    t = time.perf_counter()
    model = spec.build().fit(ratings)
    log.info("trained %s in %.1fs", spec.key, time.perf_counter() - t)
    if spec.cls.persist:
        model.save(artifact_path(artifacts_dir, spec),
                   {"spec": spec.fingerprint(), "data": data_fingerprint(ratings)})
    return model


def load_or_train(spec: ModelSpec, ratings: pd.DataFrame, artifacts_dir: Path, train_missing: bool) -> Recommender:
    if not spec.cls.persist:
        return spec.build().fit(ratings)

    path = artifact_path(artifacts_dir, spec)
    if path.exists():
        meta = Recommender.read_meta(path)
        if meta.get("spec") == spec.fingerprint() and meta.get("data") == data_fingerprint(ratings):
            log.info("loaded %s from %s", spec.key, path)
            return spec.build().load(path)
        log.warning("artifact for %s is stale (params or data changed)", spec.key)

    if not train_missing:
        raise RuntimeError(f"No up-to-date artifact for {spec.key}. Run: python -m scripts.train {spec.key}")
    log.warning("training %s at startup; run `python -m scripts.train` at build time to avoid this", spec.key)
    return train_and_save(spec, ratings, artifacts_dir)


class ModelStore:
    def __init__(self, keys: list[str], ratings: pd.DataFrame, artifacts_dir: Path, train_missing: bool = True):
        unknown = [k for k in keys if k not in SPECS]
        if unknown:
            raise ValueError(f"Unknown model keys {unknown}; known: {list(SPECS)}")
        self.specs = [SPECS[k] for k in keys]
        self.models = {s.key: load_or_train(s, ratings, artifacts_dir, train_missing) for s in self.specs}
        self.default_key = keys[0]

    def get(self, key: str | None) -> tuple[ModelSpec, Recommender]:
        key = key or self.default_key
        if key not in self.models:
            raise KeyError(key)
        return SPECS[key], self.models[key]
