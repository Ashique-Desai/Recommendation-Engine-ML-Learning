"""
specs.py - THE place to add a new model or a new version of one.

A spec = a stable public key + a class + its hyper-parameters. Keys are what
the frontend and API use (`?model=mf-v1`), so never change what an existing
key means: add "mf-v2" instead. Old and new can then run side by side and be
compared with `python -m scripts.evaluate`.
"""
from dataclasses import dataclass, field
from typing import Any

from .base import Recommender
from .knn import UserKNN
from .mf import MatrixFactorization


@dataclass(frozen=True)
class ModelSpec:
    key: str
    cls: type[Recommender]
    label: str
    description: str
    params: dict[str, Any] = field(default_factory=dict)

    def build(self) -> Recommender:
        return self.cls(**self.params)

    def fingerprint(self) -> str:
        """Changes whenever the class or params change -> saved artifact is stale."""
        return f"{self.cls.__module__}.{self.cls.__name__}:{sorted(self.params.items())}"


SPECS: dict[str, ModelSpec] = {s.key: s for s in [
    ModelSpec(
        key="knn-v1",
        cls=UserKNN,
        label="Taste twins (user kNN)",
        description="Finds the 30 MovieLens users whose ratings look most like yours "
                    "and recommends what they loved.",
        params={"k": 30, "min_support": 3},
    ),
    ModelSpec(
        key="mf-v1",
        cls=MatrixFactorization,
        label="Taste dimensions (matrix factorization)",
        description="Learns 100 hidden taste dimensions from everyone's ratings, places "
                    "you in that space and recommends the movies closest to you.",
        params={"n_factors": 100, "lr": 0.005, "reg": 0.02, "n_epochs": 20, "fold_in_reg": 1.0},
    ),
    # Example of a future version, just uncomment / tweak:
    # ModelSpec(key="mf-v2", cls=MatrixFactorization, label="...", description="...",
    #           params={"n_factors": 50, "n_epochs": 40, "reg": 0.05}),
]}
