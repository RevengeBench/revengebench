# Agent Instructions for the RevengeBench Release Worktree

> **STOP. Read this in full before making any change in this worktree.**

This worktree (`.claude/worktrees/revengebench-release`, branch `release/revengebench`) is the **anonymized code release** for a NeurIPS 2026 Datasets & Benchmarks Track double-blind submission. It is a worktree-isolated cleanup of the parent `inverse-strategy` codebase. Eventually the user will hand it off as either a tarball or a fresh `git init` upload to anonymous.4open.science / OpenReview supplementary.

**Anything that lands in this branch must be safe to release publicly under double-blind review.** Identity leaks are grounds for desk rejection.

---

## Mandatory pre-commit anonymization checklist

Before *every* commit in this worktree, run the identity sweep:

```bash
rg -n -i "babak|joschka|strueber|strüber|sergio.*hernandez|sebastian.*dziadzio|matthias.*bethge|bethgelab|tuebingen|tübingen|@bethgelab|@uni-tuebingen|@tue\.mpg|babak70|babak-ssh|microsoft|MSFT|@microsoft\.com|\bMSR\b|a-brahmani|trapi|@princeton\.edu|@stanford\.edu" \
   -g '!*.lock' -g '!*/__pycache__/*' -g '!.git/**' -g '!*.egg-info/**' -g '!figures/**' -g '!logs/**' -g '!.venv/**'
```

**Required result: zero hits.** If anything matches, fix before committing.

For new JSON or YAML files, also `jq -r '.. | strings'` (JSON) or visually scan (YAML) for absolute paths like `/home/<user>/...`, `/scratch/...`, `/mnt/qb/...`, `/mnt/lustre/...`, `/Users/<name>/...`.

## Identity targets (what counts as a leak)

Anything that could deanonymize the submission. The most common categories that have leaked in this codebase before:

**Author names** (any case, any partial form):
- Sebastian Dziadzio, Babak Rahmani, Sergio Gutierres Hernandes / Sergio Hernández Gutiérrez, Joschka Strüber / Strueber, Matthias Bethge

**Institutional affiliations**:
- University of Tübingen / Tuebingen, Max Planck (MPI), ELLIS, Tübingen AI Center, Bethgelab
- **Microsoft, Microsoft Research (MSR)** — one author has an MSR affiliation
- TRAPI (Microsoft Research's internal LLM gateway — mentioning it implies MSR affiliation)

**Emails**:
- `@bethgelab.org`, `@uni-tuebingen.de`, `@tue.mpg.de`, `@mpi-…`, `@microsoft.com`
- Any personal author email

**GitHub handles & URLs**:
- `Babak70`, `Babak-SSH`, any author handle
- The fork URL `github.com/Babak70/inverse-strategy` and any branch name containing an author name (`babak/…`, `joschi/…`, etc.)

**Cluster paths / hostnames** in any tracked file (especially provenance JSONs and result files):
- `/home/<user>/`, `/Users/<name>/`, `/scratch/`, `/mnt/qb/`, `/mnt/lustre/`, `/work/<name>/`

## What is *allowed* to remain

The original CodeClash project (Yang et al., 2025) is an upstream MIT-licensed dependency. Credit to its authors stays in two places:
1. The `LICENSE` file's first copyright line (`Copyright (c) 2025 John Yang`).
2. The README's `## Acknowledgements` section, which cites Yang et al. (2025) and links to `https://github.com/CodeClash-ai/CodeClash`.

Anywhere else, even mentions of the CodeClash author emails (`byjohnyang@gmail.com`, `kl5675@princeton.edu`, etc.) must be removed. The package name is `revengebench`; the import path is still `codeclash` for stability — that's intentional, do not rename the package.

## Common integration tasks and their pitfalls

### Adding a new model's pool / ablation configs

The user will frequently update `configs/inverse/pool/<model>/` and `configs/inverse/ablations/<ablation>/<model>/` with new model results. When syncing these from the upstream `inverse-strategy` main branch:

1. Cherry-pick or copy the YAML files.
2. Open every new YAML and check for hardcoded paths in fields like `api_base`, `pool_dir`, comments, or the file header. Sanitize anything that mentions absolute paths or identifying URLs.
3. If the YAML uses `api_base: http://localhost:8000/v1` (the local LLM proxy), keep it — that's already neutral.

### Adding a new result JSON to `plotting/<module>/results/`

Result JSONs frequently include a `source_dir` field that points at the local extraction path (e.g. `/Users/<name>/.../inverse-strategy/logs/...`). **Strip the absolute prefix before committing.** The convention in this worktree is to keep the project-relative remainder only (e.g. `logs/<run_dir>/...`).

```bash
# Quick sanity-check after adding a JSON:
jq -r '.. | strings' plotting/<module>/results/<new>.json | rg -i "babak|joschka|strueber|sebastian|sergio|matthias|bethge|tuebingen|@bethge|@uni-tuebingen|@tue\.mpg|@microsoft|trapi|/home/|/scratch/|/mnt/|/Users/"
# Must return empty.
```

If the JSON also has a `branch` or `commit` provenance field referencing an author-named branch (e.g. `babak/probe-improvement`), strip or redact it.

### Modifying plotting code

When adding or modifying plotting modules:

- Don't reintroduce hardcoded absolute paths in defaults.
- If a new figure module reads from `logs_keep/`, ensure either (a) a pre-extracted JSON shipping mode exists, or (b) the README clearly documents the raw-log dependency.
- Don't add new author names to docstrings, copyright headers, or comments.

### Modifying README

The README's `## Acknowledgements` section is the one place where Yang et al. + CodeClash are credited. Anywhere else in the README, the project must be referred to anonymously ("we", "this benchmark", "RevengeBench"). Don't add a personal "About" / "Contact" section. Don't add author URLs.

### Modifying LICENSE

Both copyright lines must be present:

```
Copyright (c) 2025 John Yang
Copyright (c) 2026 Anonymous Authors (NeurIPS 2026 submission)
```

## Where the de-anonymization plan lives

The original cleanup plan is in the parent repo at `docs/superpowers/plans/2026-05-06-revengebench-anonymous-release.md`. That document explains the design choices and the per-task scrubs. Future agents who need to make a substantial change should skim the relevant section before editing.

## When syncing changes from `origin/main` (the real research repo)

The parent repo continues to evolve. To pull a specific change in (a new plot, a new model's configs, a fixed extractor):

```bash
# In the worktree directory:
git fetch origin
# Pick exactly the commits you want (do NOT merge whole branches — they re-introduce CodeClash debris):
git cherry-pick <sha>
# Sanitize the cherry-picked content per the checklist above.
git diff HEAD~..HEAD --diff-filter=AM | rg -i "babak|joschka|strueber|sebastian|sergio|matthias|bethge|tuebingen|@bethge|@uni-tuebingen|@tue\.mpg|@microsoft|trapi|babak70|babak-ssh|/home/|/Users/|/scratch/|/mnt/"
# If the diff has any hits, fix them in a follow-up commit before continuing.
```

Avoid `git pull` or whole-branch merges — they re-introduce the deleted CodeClash arenas, configs, docs, and identity references.

## Final pre-handoff checks (run before tarballing or pushing)

```bash
# 1. Identity sweep:
rg -n -i "babak|joschka|strueber|strüber|sergio.*hernandez|sebastian.*dziadzio|matthias.*bethge|bethgelab|tuebingen|tübingen|@bethgelab|@uni-tuebingen|@tue\.mpg|babak70|babak-ssh|microsoft|MSFT|@microsoft\.com|\bMSR\b|a-brahmani|trapi|byjohnyang|kl5675|carlosej|ofirp|@princeton\.edu|@stanford\.edu" \
   -g '!*.lock' -g '!*/__pycache__/*' -g '!.git/**' -g '!*.egg-info/**' -g '!figures/**' -g '!logs/**' -g '!.venv/**'
# Expected: empty (except possibly a single Yang/CodeClash mention in README acknowledgements).

# 2. Tests still green:
uv run pytest tests/ --no-header -q | tail -3

# 3. Dry-runs still work:
bash run_pool.sh --dry-run | tail -3
for s in scripts/release/ablations/*.sh; do bash "$s" --dry-run | tail -1; done

# 4. Disk hygiene:
find . -name '.DS_Store' -delete
find . -name '__pycache__' -type d -exec rm -rf {} + 2>/dev/null
```

---

If you find an identity leak you can't fix yourself, **stop and surface it to the user.** Do not commit through it.
