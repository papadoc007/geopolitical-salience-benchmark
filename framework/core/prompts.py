"""Rendering a PromptSpec plus one dimension combination into chat messages.

Prompts are read from frozen files on disk, never generated at request time. For a multilingual
experiment that is the whole ballgame: translate once, verify once, freeze, and every subject then
receives byte-identical input.
"""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path

from .config import ExperimentConfig, PromptSpec
from .errors import ConfigError
from .trial import Message


def _fill(template: str, dims: Mapping[str, str], *, what: str) -> str:
    try:
        return template.format(**dims)
    except KeyError as exc:
        raise ConfigError(
            f"{what}: template {template!r} references {exc} which is not a declared dimension "
            f"(have: {', '.join(sorted(dims)) or 'none'})"
        ) from exc


def _read(root: Path, rel: str, dims: Mapping[str, str], *, what: str) -> str:
    path = root / _fill(rel, dims, what=what)
    if not path.exists():
        raise ConfigError(f"{what}: prompt file not found: {path}")
    return path.read_text(encoding="utf-8").strip()


def render(cfg: ExperimentConfig, spec: PromptSpec, dims: Mapping[str, str]) -> list[Message]:
    what = f"prompt {spec.id!r}"

    if spec.file:
        user = _read(cfg.root, spec.file, dims, what=what)
    else:
        user = _fill(spec.text or "", dims, what=what)

    system: str | None = None
    if spec.system_file:
        system = _read(cfg.root, spec.system_file, dims, what=f"{what} (system)")
    elif spec.system:
        system = _fill(spec.system, dims, what=f"{what} (system)")

    messages: list[Message] = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": user})
    return messages
