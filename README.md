# airac-archiver

Copies prepared AIRAC cycle files into the [airac-data](https://github.com/VFPC/airac-data) archive repo as flat files and stages them for review before commit.

This tool does **not** build zip archives. It copies an allowlisted set of files into `airac-data`, writes `manifest.md`, renames `out.json` using the parser output `cycle` field, and runs `git add`.

Run this tool after the accepted parser candidate (`out.<cycle>_rc<n>.json`, written by `New-SRDParser` into the cycle folder) has been promoted to `out.json` (vFPC-Hub cycle template Step 11), and after any RAD/evaluator runtime artifacts for the cycle have been assembled in Hub `data/local`. Without `out.json` the archive goes out with only a warning.

---

## Related repositories

| Repository | Purpose |
|---|---|
| [airac-data-fetcher](https://github.com/VFPC/airac-data-fetcher) | Prepares the cycle working directory and fetches source files |
| [New-SRDParser](https://github.com/VFPC/New-SRDParser) | Writes parser candidates `out.<cycle>_rc<n>.json` from `Routes.csv`, `.sct`, and `in.json` |
| [airac-data](https://github.com/VFPC/airac-data) | Long-term archive of packaged cycle files |
| **airac-archiver** | This tool — copies flat files into `airac-data` and stages them |

---

## Prerequisites

- Python 3.11 or newer
- A local clone of [airac-data](https://github.com/VFPC/airac-data)
- A prepared cycle working directory containing the files to archive

Install dependencies:

```
pip install -r requirements.txt
```

---

## Configuration

Copy the template and fill in your paths:

```
cp config.yaml config.local.yaml
```

Edit `config.local.yaml`:

```yaml
workspace_base: C:\Users\you\Desktop\vFPC files\Historical Files
archive_repo:   C:\Users\you\Documents\GitHub\airac-data
hub_data_root:  C:\Users\you\Documents\GitHub\vFPC-Hub\data\local
```

`config.local.yaml` is gitignored.

| Key | Description |
|---|---|
| `workspace_base` | Directory containing per-cycle working directories such as `vFPC 2603\`. Must be the same folder as `VFPC_CYCLES_ROOT` (see `vFPC-Hub/Documentation/test_data_layout.md`); the Hub pre-flight checks this |
| `archive_repo` | Path to your local clone of the `airac-data` repository |
| `hub_data_root` | Path to `vFPC-Hub\data\local`. Needed for a release archive (cycle template Step 15): without it `rad/`, `bundle/` and `nats/` are not archived, and the manifest says so under Warnings. Leave it out only to re-archive an old cycle's SRD files |

---

## Allowlisted archive files

The archiver copies only these cycle files into `airac-data`:

| File | Notes |
|---|---|
| `Routes.csv` | SRD route data |
| `Notes.csv` | SRD notes data |
| `UK_{YYYY}_{NN}.sct` | VATSIM UK sector file for the cycle. If VATSIM-UK published none and the folder holds exactly one earlier `UK_*.sct` (carried forward), that file is archived under its own name and `manifest.md` records it under Notes, not as a warning |
| `in.json` | Supplementary parser input |
| `out.json` | The promoted parser output (cycle template Step 11 copies the accepted `out.<cycle>_rc<n>.json` to `out.json`), archived as `out.{cycle}.json` using the embedded parser `cycle` value. The `_rc<n>` candidates themselves are not archived |
| `enr44_points.json` | ENR 4.4 points the parser and the bundle read (regenerated each cycle) |
| `egpx_boundary.json` | EGPX boundary geometry the parser reads (copied from AIP-Parser each cycle) |
| `curation_notes.md` | Optional manual curation note for cycle-specific row removals or other interventions |
| `Routes.*curation*.json`, `Routes.*edits*.json`, `Routes.*curation*.md` | Optional route curation audit files used to reconstruct SRD route patches |
| `vfp*_curation*.json`, `vfp*_curation*.md` | Optional issue-specific route curation audit files |
| `aip_airports.json` | Optional AIP airport artifact used by rebuild/evaluation tooling |
| `aip_airspaces.json` | Optional generated AIP controlled-airspace artifact |
| `aip_navaids.json` | Optional AIP navaid artifact |
| `aip_restricted_areas.json` | Optional AIP restricted-area artifact |
| `aip_segments.json` | Optional AIP route-segment artifact |
| `runtime_rules.json` | Optional compiled RAD runtime rules |
| `selection_indexes.json` | Optional compiled RAD selection indexes |
| `route_network_facts.json` | Optional route-network fact artifact |
| `airspace_facts.json` | Optional airspace fact artifact |
| `procedure_facts.json` | Optional procedure fact artifact |
| `restricted_area_facts.json` | Optional restricted-area fact artifact |
| `manifest.json` | Optional runtime bundle manifest, archived as `runtime_bundle_manifest.json` |
| `RAD_*.xlsx` | Optional raw EUROCONTROL RAD workbook used for the cycle |
| `UK and Ireland SRD *.xlsx` | Optional raw NATS SRD workbook |
| `EG-ENR-*.html`, `EI-*`, `FR-ENR-*.html` | Optional raw eAIP support source files |
| `ad2/EG-AD-2.*-en-GB.html` | Optional raw AIP AD 2 airport source pages, archived under `ad2/` |
| `airac_manifest.json`, `airac_manifest.md` | Optional source-folder receipt manifests |
| `fetcher_log_*.txt` | Optional AIRAC fetcher run log |
| `in.*.json`, `in.json.pre-*.bak` | Optional reviewed `in.json` patch/audit artifacts |
| `Routes.csv.pristine-nats-export.*.bak` | Optional untouched NATS `Routes.csv` (cycle template Step 1); the next cycle's `routes_csv_cycle_diff.py --prev-routes` reads it on a machine without this cycle's working folder |
| `ifpuv_probes_*.txt`, `ifpuv_probes_*.md` | Optional IFPUV probe flight plans and results for the cycle |
| `discord_announcement*.md` | Optional text of the cycle's Discord announcement |

When `hub_data_root` is configured, these Hub diagnostic artifacts are also archived from `{hub_data_root}\YYNN`:

| File/Pattern | Archive location |
|---|---|
| `repro_manifest.json` | `repro_manifest.json` |
| `bundle/*.json` | `bundle/*.json` |
| `nats/*.json` | `nats/*.json` (NATS / UKSF sector sidecars the next cycle carries forward) |
| `rad/*.json` | `rad/*.json` |
| `routes/out.pre-*.json` | `routes/out.pre-*.json` |
| `tmp/*.summary.json`, `tmp/*_summary.json` | `diagnostics/summaries/` summary files |
| `tmp/ifpuv_probe_plan_*.md` | `diagnostics/summaries/` probe plan notes |

Everything else in the working directory and Hub diagnostic directory is ignored. Optional files are archived when present and ignored when absent.

The expected files are `Routes.csv`, `Notes.csv`, `in.json`, `out.json`, `enr44_points.json`, `egpx_boundary.json` and the sector file. Missing ones are recorded as warnings in `manifest.md`, as is a missing or unconfigured Hub data folder, but the archiver can still proceed as long as the directory looks like the correct cycle directory.

---

## Usage

### Archive the current cycle

```
python -m src archive
```

### Archive a specific cycle

```
python -m src archive --cycle 2603
```

The `--cycle` argument is a four-digit AIRAC ident: two-digit year followed by two-digit cycle number.

---

## What happens when you run the archiver

1. Validates that the target cycle directory exists.
2. Collects only the allowlisted files for that cycle.
3. **Deletes the existing `{archive_repo}\vFPC YYNN\` folder** (keeping only its `out.*.json` files) and rebuilds it. Re-archive only from a complete working folder with `hub_data_root` set, and check `git status` for deletions before committing.
4. Copies source-folder files as flat files into `{archive_repo}\vFPC YYNN\`.
5. If `hub_data_root` is configured, copies selected Hub diagnostic files into preserved subdirectories under `{archive_repo}\vFPC YYNN\`.
6. Renames `out.json` to `out.{cycle}.json` using the `cycle` value inside `out.json`.
7. Renames the root-level runtime bundle `manifest.json` to `runtime_bundle_manifest.json` when present.
8. Writes `manifest.md` with cycle metadata, warnings, notes (such as a carried-forward sector file) and SHA256 checksums.
9. Runs `git add` in the `airac-data` repo so the archive is staged for review.

After the tool completes, review the staged changes in the `airac-data` repository and commit when satisfied:

```
cd path\to\airac-data
git diff --staged
git commit -m "Add vFPC 2603 archive"
git push
```

---

## Dot releases for out.json

The archived file is named from its embedded `cycle` field: `out.2612.json` for a first upload, `out.2612.1.json` for a re-upload of a live cycle. Which label to use is set by the vFPC-Hub release runbook (`Documentation/out_json_release_runbook.md`, "Cycle versioning"). Pre-upload rebuilds are `out.<cycle>_rc<n>.json` and are not archived; make sure `out.json` is the uploaded file when you archive. Older cycles (2603-2605, 2610) have dot names from the earlier practice, for example `out.2605.6.json` and `out.2605.9.json`.

When the same cycle is archived again:

- existing `out.YYNN.N.json` files are preserved
- the new `out.json` becomes `out.<embedded-cycle>.json`
- archiving fails if that filename already exists with different content
- the manifest lists every archived version currently present for that cycle

---

## Retention and slimming

The archive is intended to support rollback and recreation of recent publications. Recent cycles should therefore keep the full artifact set, including source CSVs, raw SRD/RAD workbooks, raw eAIP support files, AIP extracts, RAD runtime artifacts, Hub runtime bundles, the sector file, `in.json`, `out.*.json`, `manifest.md`, and any curation notes.

Older cycles may later be slimmed to reduce repository size. The current `slim` command is deliberately report-only because the exact age threshold and slim artifact set are still policy decisions.

```
python -m src slim --before 2603
```

The command reports older-cycle files that match the draft slim policy. It does not remove files, does not stage deletions, and has no `--apply` mode.

---

## Typical workflow

1. Run `airac-data-fetcher` to prepare the cycle working directory:
   ```
   python -m src fetch --cycle 2603
   ```
2. Run `New-SRDParser` so the cycle working directory contains `out.json`.
3. Run the archiver:
   ```
   python -m src archive --cycle 2603
   ```
4. Review and commit in `airac-data`.

---

## Error messages

| Message | Cause | Fix |
|---|---|---|
| `Required config key 'workspace_base' is missing or empty` | `config.local.yaml` does not set `workspace_base` | Add `workspace_base` to `config.local.yaml` |
| `Required config key 'archive_repo' is missing or empty` | `config.local.yaml` does not set `archive_repo` | Add `archive_repo` to `config.local.yaml` |
| `Only X of Y expected files found` | The working directory is likely wrong or nearly empty | Check `workspace_base` and the cycle ident |
| `git add failed in ...` | `archive_repo` is not a git repository, or git is not on PATH | Ensure `archive_repo` points to your `airac-data` clone |

---

## Development

### Running tests

```
pytest
```

All tests use `pytest` and the standard library only. No live network calls are made.

### Project structure

```
src/
  airac.py       AIRAC cycle date arithmetic
  archiver.py    Core flat-file archive, manifest, and git-stage logic
  cli.py         Click command-line interface
  config.py      YAML config loader
  __main__.py    `python -m src` entry point
tests/
  test_airac.py
  test_archiver.py
  test_cli.py
  test_config.py
config.yaml        Default config (safe to commit)
config.local.yaml  Machine-specific overrides (gitignored)
```
