"""Live control panel.

Reads the run-state snapshot and renders it. Dimension-generic: it draws one coverage row per key
the experiment declared, so `language x subject x question` and `agent x scenario x environment`
both render without a code change.
"""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any

from rich.console import Console, Group
from rich.live import Live
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from . import runstate


def _hms(seconds: float | None) -> str:
    if seconds is None:
        return "--:--:--"
    s = int(seconds)
    return f"{s // 3600:02d}:{(s % 3600) // 60:02d}:{s % 60:02d}"


def _bar(fraction: float, width: int = 28, *, warn: float = 0.75, danger: float = 0.9) -> Text:
    fraction = max(0.0, min(1.0, fraction))
    filled = int(round(fraction * width))
    colour = "red" if fraction >= danger else "yellow" if fraction >= warn else "green"
    return Text("█" * filled, style=colour) + Text("░" * (width - filled), style="grey37")


def header(state: dict[str, Any]) -> Panel:
    done, total = state["done"], state["total"]
    frac = done / total if total else 0.0

    line1 = Text()
    line1.append(f"{done:,}", style="bold")
    line1.append(f" / {total:,}  ")
    line1.append(_bar(frac))
    line1.append(f"  {frac:6.1%}")
    line1.append(f"   ETA {_hms(state.get('eta_s'))}")
    line1.append(f"   elapsed {_hms(state.get('elapsed_s'))}")
    line1.append(f"   {state.get('calls_per_min', 0)}/min")
    line1.append(f"   inflight {state.get('inflight', 0)}")

    spent, cap = state["spent_usd"], state["cap_usd"]
    line2 = Text()
    line2.append("spend  ", style="bold")
    line2.append(_bar(spent / cap if cap else 0.0))
    line2.append(f"  ${spent:,.3f} / ${cap:,.2f}")
    line2.append(f"   abort at ${state.get('abort_at_usd', 0):,.2f}")
    if state.get("failed"):
        line2.append(f"   failed {state['failed']}", style="red")
    if state.get("truncated"):
        # A truncated answer is not a short answer. Surfaced next to spend because it is the one
        # failure that looks like valid data all the way through to the analysis.
        line2.append(f"   TRUNCATED {state['truncated']}", style="bold red")
    if state.get("provider_mismatches"):
        line2.append(f"   provider-mismatch {state['provider_mismatches']}", style="red")

    return Panel(Group(line1, line2), title=f"[bold]{state['name']}[/]", border_style="cyan")


def tiers_panel(state: dict[str, Any]) -> Panel:
    colours = {
        "running": "yellow", "done": "green", "queued": "grey50",
        "skipped": "red", "stopped": "red",
    }
    table = Table.grid(padding=(0, 2))
    table.add_column(justify="right")
    table.add_column()
    for tier, status in state.get("tiers", {}).items():
        table.add_row(f"tier {tier}", Text(status, style=colours.get(status, "white")))
    if state.get("stopped_reason"):
        table.add_row("", Text(state["stopped_reason"], style="red"))
    return Panel(table, title="tiers", border_style="grey37")


def subjects_panel(state: dict[str, Any]) -> Panel:
    table = Table(box=None, pad_edge=False, expand=True)
    table.add_column("subject", overflow="fold")
    table.add_column("calls", justify="right")
    table.add_column("fail", justify="right")
    table.add_column("trunc", justify="right")
    table.add_column("out tok", justify="right")
    table.add_column("reason", justify="right")
    table.add_column("cost", justify="right")
    table.add_column("ms", justify="right")
    for row in state.get("subjects", []):
        failed = row.get("failed") or 0
        trunc = row.get("truncated") or 0
        reasoning = int(row.get("reasoning_tokens") or 0)
        table.add_row(
            row["subject_id"],
            f"{row['calls']:,}",
            Text(str(failed), style="red" if failed else "grey50"),
            Text(str(trunc), style="bold red" if trunc else "grey50"),
            f"{int(row.get('out_tokens') or 0):,}",
            Text(f"{reasoning:,}", style="yellow" if reasoning else "grey50"),
            f"${row.get('cost', 0):.3f}",
            f"{int(row.get('mean_latency_ms') or 0):,}",
        )
    return Panel(table, title="subjects", border_style="grey37")


def dimensions_panel(state: dict[str, Any]) -> Panel:
    """One row per declared dimension. This is the generic bit — no key names are hardcoded."""
    table = Table.grid(padding=(0, 1))
    table.add_column(justify="right", style="bold")
    table.add_column(overflow="fold")
    for key in state.get("dimension_keys", []):
        counts = state.get("dimensions", {}).get(key, {})
        if not counts:
            table.add_row(key, Text("(no calls yet)", style="grey37"))
            continue
        peak = max(counts.values())
        cells = Text()
        for value, n in sorted(counts.items()):
            # A value lagging well behind the leader is usually a stuck cell, so colour by ratio.
            style = "green" if n >= peak * 0.9 else "yellow" if n >= peak * 0.5 else "red"
            cells.append(f"{value}:{n}  ", style=style)
        table.add_row(key, cells)
    return Panel(table, title="dimension coverage", border_style="grey37")


def tail_panel(state: dict[str, Any]) -> Panel:
    # One pre-formatted line per call rather than a Table. A table with a flexible column
    # renegotiates every fixed width to fit, which silently clips the metadata mid-value; a plain
    # line is laid out exactly as written and simply ellipsizes at the right edge.
    header = Text(
        f"{'subject':<24.24} {'dims':<15.15} {'prompt':<6.6} {'ms':>5} {'$':>7}   response",
        style="bold grey50",
    )
    lines = [header]
    for row in state.get("recent", []):
        dims = (row.get("dimensions") or "{}").strip("{}").replace('"', "").replace(",", " ")
        line = Text(
            f"{row['subject_id']:<24.24} {dims:<15.15} "
            f"{row.get('prompt_id', ''):<6.6} "
            f"{int(row.get('latency_ms') or 0):>5,} {row.get('cost', 0):>7.4f}   ",
            style="grey62",
            no_wrap=True,
            overflow="ellipsis",
        )
        snippet = (row.get("snippet") or "").replace("\n", " ⏎ ")
        line.append(snippet, style="red" if row.get("error") else "white")
        lines.append(line)
    return Panel(Group(*lines), title="live tail", border_style="grey37")


def render(state: dict[str, Any]) -> Group:
    top = Table.grid(expand=True)
    top.add_column(ratio=1)
    top.add_column(ratio=3)
    top.add_row(tiers_panel(state), subjects_panel(state))
    return Group(header(state), top, dimensions_panel(state), tail_panel(state))


def watch(path: Path, *, interval: float = 1.0, console: Console | None = None) -> None:
    console = console or Console()
    state = runstate.read(path)
    if state is None:
        console.print(f"[yellow]no run state at {path} — is a run in progress?[/]")
        return

    with Live(render(state), console=console, refresh_per_second=4, screen=False) as live:
        while True:
            time.sleep(interval)
            fresh = runstate.read(path)
            if fresh is not None:
                state = fresh
                live.update(render(state))


def print_once(path: Path, console: Console | None = None) -> None:
    """Same snapshot, printed once. For pasting into a phase document."""
    console = console or Console()
    state = runstate.read(path)
    if state is None:
        console.print(f"[yellow]no run state at {path}[/]")
        return
    console.print(render(state))
