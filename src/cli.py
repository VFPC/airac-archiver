"""CLI entry point for the AIRAC Archiver.

Usage
-----
Run via the module entry point::

    python -m src archive [--cycle YYNN]

The ``archive`` command:

1. Resolves the target AIRAC cycle (defaults to the current cycle).
2. Locates the cycle working directory under ``workspace_base``
   (``vFPC YYNN/`` — e.g. ``vFPC 2603/``).
3. Collects allowlisted files from that directory (see ``archiver.py``).
4. Copies source-folder files into ``{archive_repo}/vFPC YYNN/`` and, when
   configured, Hub diagnostic artifacts under preserved subdirectories,
   renaming ``out.json`` to ``out.<cycle>.json`` from its ``cycle`` field,
   writes ``manifest.md``.
5. Runs ``git add`` to stage all files for review before committing.

Run this command after the accepted parser candidate (``out.<cycle>_rc<n>.json``)
has been promoted to ``out.json`` in the cycle folder (cycle template Step 11).
"""

from __future__ import annotations

import re
import sys
from datetime import date, timedelta
from pathlib import Path

import click

from src.airac import AiracCycle, current_cycle, cycle_for_date
from src.archiver import (
    ArchiverError,
    _archive_remarks,
    _collect_files,
    archive_cycle,
    slim_candidates,
)
from src.config import ConfigError, load

_IDENT_RE = re.compile(r"^\d{4}$")


def _resolve_cycle(ident: str | None) -> AiracCycle:
    """Return the AiracCycle for *ident* (YYNN), or the current cycle if None."""
    if ident is None:
        return current_cycle()

    if not _IDENT_RE.match(ident):
        raise click.BadParameter(
            f"'{ident}' is not a valid cycle ident — expected 4 digits, e.g. '2603'.",
            param_hint="'--cycle'",
        )

    year = 2000 + int(ident[:2])
    number = int(ident[2:])

    if number < 1 or number > 13:
        raise click.BadParameter(
            f"Cycle number {number} is out of range (1–13).",
            param_hint="'--cycle'",
        )

    c = cycle_for_date(date(year, 1, 1))
    if c.year < year:
        c = c.next
    target = cycle_for_date(c.effective_date + timedelta(days=(number - 1) * 28))

    if target.ident != ident:
        raise click.BadParameter(
            f"Could not resolve cycle ident '{ident}'. "
            "Check that the year and number are correct.",
            param_hint="'--cycle'",
        )
    return target


def _abort(message: str) -> None:
    click.secho(f"\nError: {message}", fg="red", err=True)
    sys.exit(1)


@click.group()
def cli() -> None:
    """AIRAC Archiver — collect and stage prepared cycle files for airac-data."""


@cli.command()
@click.option(
    "--cycle", "-c",
    default=None,
    metavar="YYNN",
    help="AIRAC cycle ident to archive (e.g. 2603). Defaults to the current cycle.",
)
def archive(cycle: str | None) -> None:
    """Collect allowlisted cycle files and stage them in the airac-data repo.

    Requires the promoted out.json in the cycle folder: the accepted parser
    candidate copied to out.json (cycle template Step 11).
    """
    try:
        cfg = load()
    except ConfigError as exc:
        _abort(str(exc))

    try:
        target = _resolve_cycle(cycle)
    except click.BadParameter as exc:
        _abort(str(exc))

    cycle_dir = cfg.workspace_base / f"vFPC {target.ident}"
    diagnostic_dir = cfg.hub_data_root / target.ident if cfg.hub_data_root else None

    click.echo(f"\nCycle:        {target}")
    click.echo(f"Working dir:  {cycle_dir}")
    click.echo(f"Archive repo: {cfg.archive_repo}\n")
    if diagnostic_dir is not None:
        click.echo(f"Hub data dir: {diagnostic_dir}\n")

    # Pre-flight check: collect files once and surface any hard errors or warnings
    # before touching the archive repo.  ArchiverError here means wrong/missing
    # directory — abort with a clear message rather than a Python traceback.
    try:
        _, warnings = _collect_files(cycle_dir, target)
    except ArchiverError as exc:
        _abort(str(exc))
    other_warnings, notes = _archive_remarks(cycle_dir, target, diagnostic_dir)

    if warnings or other_warnings:
        click.secho("  WARNING — the archive will be incomplete:", fg="yellow", err=True)
        for name in warnings:
            click.secho(f"    MISSING: {name}", fg="yellow", err=True)
        for text in other_warnings:
            click.secho(f"    {text.replace('`', '')}", fg="yellow", err=True)
        click.secho("  Proceeding with incomplete archive.\n", fg="yellow", err=True)
    for text in notes:
        click.echo(f"  Note: {text.replace('`', '')}")

    click.echo("  Collecting files, writing manifest, copying, staging...", nl=False)
    try:
        copied, manifest_path = archive_cycle(
            target,
            cycle_dir,
            cfg.archive_repo,
            diagnostic_dir=diagnostic_dir,
        )
    except ArchiverError as exc:
        click.echo("")
        _abort(str(exc))

    click.echo(" done")
    click.echo(f"\n  {len(copied)} file(s) + manifest staged in:")
    click.echo(f"  {manifest_path.parent}")
    click.echo("\nReview and commit when ready.")


@cli.command()
@click.option(
    "--before",
    "before_cycle",
    required=True,
    metavar="YYNN",
    help="Slim archived cycles earlier than this AIRAC ident, e.g. 2603.",
)
def slim(before_cycle: str) -> None:
    """Report files that match the draft airac-data retention slim policy."""
    if not _IDENT_RE.match(before_cycle):
        _abort(f"'{before_cycle}' is not a valid cycle ident — expected 4 digits, e.g. '2603'.")

    try:
        cfg = load()
    except ConfigError as exc:
        _abort(str(exc))

    click.echo(f"\nArchive repo: {cfg.archive_repo}")
    click.echo(f"Slim cycles before: {before_cycle}")
    click.echo("Mode: report only; no files are removed\n")

    try:
        candidates = slim_candidates(cfg.archive_repo, before_cycle)
    except ArchiverError as exc:
        _abort(str(exc))

    if not candidates:
        click.echo("No files match the slim policy.")
        return

    for path in candidates:
        try:
            display = path.relative_to(cfg.archive_repo)
        except ValueError:
            display = path
        click.echo(f"  {display}")

    click.echo(f"\nReport only: {len(candidates)} file(s) match the draft slim policy.")
    click.echo("No files were removed. Implement destructive slimming only after the keep/drop policy is finalized.")


if __name__ == "__main__":
    cli()
