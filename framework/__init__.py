"""crossrun — an experiment-agnostic engine for running a grid across many AI subjects.

Importing the package registers the built-in extractors and evaluators, so `experiment.yaml` can
refer to them by name and `validate` can reject an unknown name before anything is spent.
"""

from . import evaluators, extractors  # noqa: F401  - side effect: plugin registration

__all__ = ["evaluators", "extractors"]
