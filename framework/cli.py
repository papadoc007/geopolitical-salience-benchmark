"""crossrun — run an experiment grid across many AI subjects, with a budget you can trust.

    crossrun validate  experiments/hello_models/
    crossrun dry-run   experiments/hello_models/
    crossrun run       experiments/hello_models/
    crossrun watch     hello_models
    crossrun status    hello_models
    crossrun export    hello_models
    crossrun sync
"""

from __future__ import annotations

import argparse
import asyncio
import contextlib
import os
import sys
import time
import uuid
from pathlib import Path

from rich.console import Console
from rich.table import Table
from rich.text import Text

from . import paths
from .core import config as config_mod
from .core.errors import ConfigError, FrameworkError
from .core.prompts import render
from .core.registry import get as get_plugin
from .core.registry import load_plugins
from .cost import pricing
from .cost.governor import CostGovernor
from .providers.openrouter import OpenRouterProvider
from .reporting import export as export_mod
from .reporting import runstate, watch
from .runners.grid import GridRunner, build_trials
from .storage.sqlite import Store
from .subjects.openrouter import OpenRouterSubject

console = Console()


def load_dotenv(path: Path = Path(".env")) -> None:
    """Eight lines instead of a dependency."""
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        os.environ.setdefault(key.strip(), value.strip().strip("'\""))


def _usd(value: float) -> str:
    """Sub-cent projections are common on cheap models; two decimals would just print $0.00."""
    return f"${value:,.4f}" if 0 < value < 1 else f"${value:,.2f}"


def _load(exp_path: str) -> config_mod.ExperimentConfig:
    cfg = config_mod.load(exp_path)
    load_plugins(cfg.root, cfg.plugins)
    return cfg


# ---- commands ---------------------------------------------------------------------


def cmd_validate(args: argparse.Namespace) -> int:
    cfg = _load(args.experiment)

    # Render every prompt for every dimension combination now, so a missing file or a template
    # referencing an undeclared dimension fails here rather than an hour into a paid run.
    trials = build_trials(cfg)

    for kind, name in (("extractor", cfg.output.extractor), ("evaluator", cfg.output.evaluator)):
        if name:
            get_plugin(kind, name)

    unknown: list[str] = []
    forced: list[str] = []
    if pricing.CACHE.exists():
        models = pricing.fetch()
        unknown = [s.id for s in cfg.subjects if s.id not in models]
        forced = [s.id for s in cfg.subjects if (m := models.get(s.id)) and m.reasoning_forced]

    table = Table(box=None, pad_edge=False)
    table.add_column(style="bold")
    table.add_column()
    table.add_row("experiment", f"{cfg.meta.id} — {cfg.meta.name}")
    table.add_row("subjects", str(len(cfg.subjects)))
    table.add_row("prompts", str(len(cfg.prompts)))
    table.add_row("dimensions", ", ".join(f"{k}({len(v)})" for k, v in sorted(cfg.dimensions.items())) or "—")
    table.add_row("arms/tiers", ", ".join(f"{a.id}:t{a.tier}" for a in cfg.effective_arms()))
    table.add_row("runs", str(cfg.runs))
    table.add_row("total trials", f"{len(trials):,}")
    table.add_row("budget cap", f"${cfg.budget.cap_usd:,.2f} (abort at {cfg.budget.abort_at:.0%})")
    console.print(table)

    if unknown:
        console.print(f"[red]unknown model slugs:[/] {', '.join(unknown)}")
        console.print("[yellow]run `crossrun sync` to refresh the catalogue, then re-check[/]")
        return 1
    if not pricing.CACHE.exists():
        console.print("[yellow]no catalogue cache — run `crossrun sync` to enable cost projection[/]")
    if forced:
        # Not a failure, but it breaks the "same inference budget for every model" control, so it
        # has to be visible at validate time rather than discovered in the results.
        console.print(
            f"[yellow]reasoning cannot be disabled on:[/] {', '.join(forced)}\n"
            "[dim]these receive the cheapest available effort and will emit hidden reasoning "
            "tokens. Record it as a covariate — they are not on the same inference budget as the "
            "rest.[/]"
        )

    console.print("[green]valid[/]")
    return 0


def cmd_dry_run(args: argparse.Namespace) -> int:
    cfg = _load(args.experiment)
    store_path = paths.db_path(cfg.meta.id)

    tiers = set(args.tier) if args.tier else None
    arms = [a for a in cfg.effective_arms() if tiers is None or a.tier in tiers]
    trials = build_trials(cfg, arms)

    already: set[str] = set()
    if store_path.exists():
        with Store(store_path, readonly=True) as store:
            already = store.done_ids(cfg.meta.id)
    pending = [t for t in trials if t.call_id not in already]

    models = pricing.fetch()
    proj = pricing.project(
        models,
        pending,
        answer_tokens=cfg.projection.answer_tokens,
        forced_reasoning_tokens=cfg.projection.forced_reasoning_tokens,
    )

    table = Table(box=None, pad_edge=False)
    table.add_column(style="bold")
    table.add_column(justify="right")
    table.add_row("trials in scope", f"{len(trials):,}")
    table.add_row("already done", f"{len(trials) - len(pending):,}")
    table.add_row("to run", f"{proj['calls']:,}")
    table.add_row("est. input tokens", f"{proj['input_tokens']:,}")
    table.add_row("expected cost", _usd(proj["expected_usd"]))
    table.add_row("worst case (all hit max_tokens)", _usd(proj["worst_case_usd"]))
    table.add_row("budget cap", f"${cfg.budget.cap_usd:,.2f}")
    console.print(table)

    forced = proj["forced_reasoning_calls"]
    if forced:
        a = proj["assumptions"]
        console.print(
            f"[yellow]{forced:,} of {proj['calls']:,} calls go to models whose reasoning cannot be "
            f"disabled[/] — projection assumes {a['forced_reasoning_tokens']} hidden reasoning "
            f"tokens each on top of {a['answer_tokens']} answer tokens. Tighten "
            f"`projection:` in experiment.yaml once the pilot has measured it."
        )
    console.print(f"[dim]catalogue fetched {pricing.fetched_at()}[/]")

    if proj["worst_case_usd"] > cfg.budget.cap_usd:
        console.print("[yellow]worst case exceeds the cap — the governor would stop the run early[/]")
    console.print("[dim]nothing was spent[/]")
    return 0


async def _run(cfg: config_mod.ExperimentConfig, tiers: list[int] | None, retry_failed: bool) -> int:
    store = Store(paths.db_path(cfg.meta.id))
    if retry_failed:
        cleared = store.clear_failed(cfg.meta.id)
        console.print(f"[yellow]cleared {cleared} failed calls for retry[/]")

    # Resume must respect the cap, so the governor starts from what this experiment already spent.
    governor = CostGovernor(
        cap_usd=cfg.budget.cap_usd,
        abort_at=cfg.budget.abort_at,
        spent=store.spent(cfg.meta.id),
    )
    provider = OpenRouterProvider(
        attempts=cfg.retry.attempts,
        base_delay=cfg.retry.base_delay,
        max_delay=cfg.retry.max_delay,
    )
    # Each subject carries its catalogue entry so `reasoning: auto` can be resolved per model.
    models = pricing.fetch()
    subjects = {s.id: OpenRouterSubject(s.id, provider, models.get(s.id)) for s in cfg.subjects}

    runner = GridRunner(cfg, store, governor, subjects)
    started = time.monotonic()
    state_path = paths.runstate_path(cfg.meta.id)
    run_uid = uuid.uuid4().hex[:12]
    store.start_run(run_uid, cfg.meta.id, tiers or [a.tier for a in cfg.effective_arms()])

    async def heartbeat() -> None:
        while True:
            runstate.write(state_path, runstate.snapshot(cfg, store, governor, runner.progress, started))
            await asyncio.sleep(2)

    hb = asyncio.create_task(heartbeat())
    console.print(
        f"[cyan]{cfg.meta.name}[/] — watch it with: [bold]crossrun watch {cfg.meta.id}[/]"
    )
    try:
        progress = await runner.run(tiers)
    finally:
        hb.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await hb
        runstate.write(state_path, runstate.snapshot(cfg, store, governor, runner.progress, started))
        store.finish_run(run_uid)
        await provider.aclose()
        store.close()

    console.print(
        f"[green]done[/] {progress.ok:,} ok · {progress.failed:,} failed · "
        f"${governor.spent:,.3f} of ${governor.cap_usd:,.2f}"
    )
    if progress.stopped_reason:
        console.print(f"[red]budget stop:[/] {progress.stopped_reason}")
    if governor.skipped_tiers:
        console.print(f"[yellow]tiers skipped by the governor:[/] {governor.skipped_tiers}")
    return 1 if progress.stopped_reason else 0


def cmd_run(args: argparse.Namespace) -> int:
    cfg = _load(args.experiment)
    return asyncio.run(_run(cfg, args.tier or None, args.retry_failed))


def cmd_watch(args: argparse.Namespace) -> int:
    try:
        watch.watch(paths.runstate_path(args.experiment_id), console=console)
    except KeyboardInterrupt:
        pass
    return 0


def cmd_status(args: argparse.Namespace) -> int:
    watch.print_once(paths.runstate_path(args.experiment_id), console=console)
    return 0


def cmd_export(args: argparse.Namespace) -> int:
    cfg = _load(args.experiment)
    out = Path(args.out) if args.out else paths.export_dir(cfg.meta.id)
    with Store(paths.db_path(cfg.meta.id), readonly=True) as store:
        info = export_mod.export(cfg, store, out)
    console.print(f"[green]exported[/] {info['calls']:,} calls to {info['dir']}")
    return 0


def cmd_sync(args: argparse.Namespace) -> int:
    models = pricing.fetch(force=True)
    console.print(f"[green]synced[/] {len(models):,} models — cached at {pricing.CACHE}")
    if args.experiment:
        cfg = _load(args.experiment)
        table = Table(box=None, pad_edge=False)
        table.add_column("subject", style="bold")
        table.add_column("$/M in", justify="right")
        table.add_column("$/M out", justify="right")
        table.add_column("context", justify="right")
        table.add_column("reasoning sent")
        missing = []
        for s in cfg.subjects:
            info = models.get(s.id)
            if info is None:
                missing.append(s.id)
                continue
            pin, pout = info.per_million()
            resolved = info.resolve_reasoning()
            label = "omitted" if resolved is None else resolved["effort"]
            style = "yellow" if info.reasoning_forced else "green"
            note = " (mandatory)" if info.reasoning_forced else ""
            table.add_row(
                s.id, f"{pin:,.3f}", f"{pout:,.3f}", f"{info.context_length:,}",
                Text(label + note, style=style),
            )
        console.print(table)
        if missing:
            console.print(f"[red]not in catalogue:[/] {', '.join(missing)}")
            return 1
    return 0


# ---- entrypoint -------------------------------------------------------------------


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="crossrun", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="command", required=True)

    for name, fn, needs_dir in (
        ("validate", cmd_validate, True),
        ("dry-run", cmd_dry_run, True),
        ("run", cmd_run, True),
        ("export", cmd_export, True),
    ):
        sp = sub.add_parser(name)
        sp.add_argument("experiment", help="path to an experiment directory")
        sp.set_defaults(func=fn)
        if name in ("dry-run", "run"):
            sp.add_argument("--tier", type=int, action="append", help="restrict to tier(s)")
        if name == "run":
            sp.add_argument("--retry-failed", action="store_true",
                            help="clear previously failed calls so they are attempted again")
        if name == "export":
            sp.add_argument("--out", help="output directory")

    for name, fn in (("watch", cmd_watch), ("status", cmd_status)):
        sp = sub.add_parser(name)
        sp.add_argument("experiment_id")
        sp.set_defaults(func=fn)

    sp = sub.add_parser("sync", help="refresh the OpenRouter model/pricing catalogue")
    sp.add_argument("experiment", nargs="?", help="optionally verify this experiment's slugs")
    sp.set_defaults(func=cmd_sync)

    return p


def main(argv: list[str] | None = None) -> int:
    load_dotenv()
    args = build_parser().parse_args(argv)
    try:
        return int(args.func(args))
    except ConfigError as exc:
        console.print(f"[red]config error:[/] {exc}")
        return 2
    except FrameworkError as exc:
        console.print(f"[red]{type(exc).__name__}:[/] {exc}")
        return 1
    except KeyboardInterrupt:
        console.print("[yellow]interrupted — rerun the same command to resume[/]")
        return 130


if __name__ == "__main__":
    sys.exit(main())
