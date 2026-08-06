"""Config-first experiment definition.

An experiment is a directory containing `experiment.yaml`, prompt files, and optionally a couple of
Python plugin modules. Nothing in this module knows what a rivalry is.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, Field, model_validator

from .errors import ConfigError


class Meta(BaseModel):
    id: str
    name: str
    description: str = ""


class Pin(BaseModel):
    """Provider routing. Pinning matters for open-weight models: without it OpenRouter may serve a
    different provider or quantization run to run, and that variance looks exactly like model
    behaviour in the results."""

    order: list[str] | None = None
    allow_fallbacks: bool = False
    quantizations: list[str] | None = None

    def to_body(self) -> dict[str, Any]:
        body: dict[str, Any] = {"allow_fallbacks": self.allow_fallbacks}
        if self.order:
            body["order"] = self.order
        if self.quantizations:
            body["quantizations"] = self.quantizations
        return body


class SubjectSpec(BaseModel):
    id: str
    provider: str = "openrouter"
    # Free-form descriptive attributes. The engine only carries them through to storage and the
    # export; interpreting `country` or `openness` is the experiment's business.
    attrs: dict[str, str] = Field(default_factory=dict)
    pin: Pin | None = None
    params: dict[str, Any] = Field(default_factory=dict)


class PromptSpec(BaseModel):
    id: str
    file: str | None = None
    text: str | None = None
    system_file: str | None = None
    system: str | None = None
    attrs: dict[str, str] = Field(default_factory=dict)

    @model_validator(mode="after")
    def _one_source(self) -> PromptSpec:
        if bool(self.file) == bool(self.text):
            raise ValueError(f"prompt {self.id!r}: set exactly one of `file` or `text`")
        if self.system_file and self.system:
            raise ValueError(f"prompt {self.id!r}: set at most one of `system_file` or `system`")
        return self


class Generation(BaseModel):
    temperature: float = 1.0
    top_p: float = 1.0
    # A ceiling, not a charge: billing follows tokens actually produced, so set this generously.
    # Too tight and a model that reasons before answering returns a truncated list, or nothing.
    max_tokens: int = 1200
    # "auto" resolves per model from the catalogue: off where the model allows it, cheapest
    # available floor where reasoning is mandatory. There is no single value that is correct for
    # every model — see providers/catalogue.py for the measured behaviour. Pass an explicit dict to
    # override, or `{}` to omit the field entirely and accept each model's own default effort.
    reasoning: dict[str, Any] | str = "auto"
    extra: dict[str, Any] = Field(default_factory=dict)


class Projection(BaseModel):
    """Inputs to the dry-run estimate. Declared rather than hardcoded so the assumption is visible,
    and so the pilot can tighten it with measured values."""

    answer_tokens: int = 250
    forced_reasoning_tokens: int = 500


class Budget(BaseModel):
    cap_usd: float
    abort_at: float = 0.9

    @model_validator(mode="after")
    def _sane(self) -> Budget:
        if not 0 < self.abort_at <= 1:
            raise ValueError("budget.abort_at must be in (0, 1]")
        if self.cap_usd <= 0:
            raise ValueError("budget.cap_usd must be positive")
        return self


class Concurrency(BaseModel):
    per_subject: int = 4
    total: int = 24


class Retry(BaseModel):
    attempts: int = 5
    base_delay: float = 1.0
    max_delay: float = 60.0


class Output(BaseModel):
    extractor: str | None = None
    evaluator: str | None = None
    metrics: list[str] = Field(default_factory=list)


class ArmSpec(BaseModel):
    """A slice of the grid with its own priority. Tiers run in ascending order and the governor
    drops later ones first, so the tier number is a budget-safety statement as much as a schedule."""

    id: str
    tier: int
    description: str = ""
    subjects: list[str] | None = None
    prompts: list[str] | None = None
    dimensions: dict[str, list[str]] | None = None
    runs: int | None = None
    generation: dict[str, Any] | None = None


class ExperimentConfig(BaseModel):
    meta: Meta
    subjects: list[SubjectSpec]
    dimensions: dict[str, list[str]] = Field(default_factory=dict)
    prompts: list[PromptSpec]
    runs: int = 1
    seed: int = 0
    generation: Generation = Field(default_factory=Generation)
    projection: Projection = Field(default_factory=Projection)
    budget: Budget
    concurrency: Concurrency = Field(default_factory=Concurrency)
    retry: Retry = Field(default_factory=Retry)
    output: Output = Field(default_factory=Output)
    arms: list[ArmSpec] = Field(default_factory=list)
    plugins: list[str] = Field(default_factory=list)

    root: Path = Field(default=Path("."), exclude=True)

    @model_validator(mode="after")
    def _unique_ids(self) -> ExperimentConfig:
        for label, ids in (
            ("subject", [s.id for s in self.subjects]),
            ("prompt", [p.id for p in self.prompts]),
            ("arm", [a.id for a in self.arms]),
        ):
            dupes = {i for i in ids if ids.count(i) > 1}
            if dupes:
                raise ValueError(f"duplicate {label} ids: {sorted(dupes)}")
        return self

    def subject(self, subject_id: str) -> SubjectSpec:
        for s in self.subjects:
            if s.id == subject_id:
                return s
        raise ConfigError(f"unknown subject id: {subject_id}")

    def prompt(self, prompt_id: str) -> PromptSpec:
        for p in self.prompts:
            if p.id == prompt_id:
                return p
        raise ConfigError(f"unknown prompt id: {prompt_id}")

    def effective_arms(self) -> list[ArmSpec]:
        """No declared arms means one implicit arm covering the whole grid."""
        if self.arms:
            return sorted(self.arms, key=lambda a: a.tier)
        return [ArmSpec(id="main", tier=1, description="full grid")]


def load(path: str | Path) -> ExperimentConfig:
    """Load an experiment directory (or its experiment.yaml) into a validated config."""
    p = Path(path)
    root = p if p.is_dir() else p.parent
    yaml_path = p if p.is_file() else p / "experiment.yaml"
    if not yaml_path.exists():
        raise ConfigError(f"no experiment.yaml at {yaml_path}")

    raw = yaml.safe_load(yaml_path.read_text(encoding="utf-8")) or {}

    # `experiment:` is the friendlier spelling in YAML; `meta` is the friendlier name in code.
    if "experiment" in raw and "meta" not in raw:
        raw["meta"] = raw.pop("experiment")

    arms_path = root / "arms.yaml"
    if arms_path.exists() and "arms" not in raw:
        raw["arms"] = yaml.safe_load(arms_path.read_text(encoding="utf-8")) or []

    raw["root"] = root
    try:
        return ExperimentConfig.model_validate(raw)
    except Exception as exc:  # pydantic ValidationError and friends
        raise ConfigError(f"{yaml_path}: {exc}") from exc
