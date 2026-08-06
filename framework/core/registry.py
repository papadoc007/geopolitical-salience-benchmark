"""Name -> callable registries for the two plugin contracts.

They are separate on purpose, because they are easy to conflate:

    extractor:  raw response text -> structured record   (text -> ranked rivalry pairs)
    evaluator:  structured record -> score or verdict    (record -> pass/fail, rubric score)

An experiment registers its own with the decorators below; `experiment.yaml` refers to them by
name, and `validate` fails loudly on an unknown name rather than at call time, mid-run.
"""

from __future__ import annotations

import importlib.util
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

from .errors import ConfigError

_EXTRACTORS: dict[str, Callable[..., Any]] = {}
_EVALUATORS: dict[str, Callable[..., Any]] = {}

_KINDS = {"extractor": _EXTRACTORS, "evaluator": _EVALUATORS}


def extractor(name: str) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    def decorate(fn: Callable[..., Any]) -> Callable[..., Any]:
        _EXTRACTORS[name] = fn
        return fn

    return decorate


def evaluator(name: str) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    def decorate(fn: Callable[..., Any]) -> Callable[..., Any]:
        _EVALUATORS[name] = fn
        return fn

    return decorate


def get(kind: str, name: str) -> Callable[..., Any]:
    table = _KINDS[kind]
    if name not in table:
        known = ", ".join(sorted(table)) or "(none registered)"
        raise ConfigError(f"unknown {kind} {name!r}. Registered: {known}")
    return table[name]


def names(kind: str) -> list[str]:
    return sorted(_KINDS[kind])


def load_plugins(root: Path, modules: list[str]) -> None:
    """Import experiment-local modules so their decorators fire.

    Loaded by path rather than package name so an experiment directory needs no packaging
    boilerplate — a bare `extractors.py` next to `experiment.yaml` is enough.
    """
    for rel in modules:
        path = (root / rel).resolve()
        if not path.exists():
            raise ConfigError(f"plugin module not found: {path}")
        mod_name = f"_experiment_plugin_{root.name}_{path.stem}"
        spec = importlib.util.spec_from_file_location(mod_name, path)
        if spec is None or spec.loader is None:
            raise ConfigError(f"could not load plugin module: {path}")
        module = importlib.util.module_from_spec(spec)
        sys.modules[mod_name] = module
        spec.loader.exec_module(module)
