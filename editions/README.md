# Editions

One directory per edition, named by date (`vYYYY.MM.DD`, with `.N` for a second one that
day). [docs/plans/publishing.md](../docs/plans/publishing.md) has the design.

| File | Contents |
|---|---|
| `manifest.json` | The engines and commits, the corpora and saved runs with their sha256, the runners, and the commands that run it again |
| `results.json` | The tables ([schema](../schema/results.schema.json)) |
| `misses.ndjson` | The register's entries that can be published ([schema](../schema/miss.schema.json)) |
| `corrections.ndjson` | The corrections ([schema](../schema/correction.schema.json)) |
| `changes.json` | What changed since the previous edition |

## Building one

1. Check out citare's release tag beside this repository, with its submodules, and record
   what it returns for each register entry:
   `CITARE_PATH=../citare mise run bench:misses citare --write`.
2. Build the edition from a commit on `main`, which the manifest names:

   ```bash
   mise run edition:build v2027.01.15 --tag v0.7.6 --previous editions/v2026.12.29
   ```

   citare's corpus and conformance runs are the assets on its GitHub release, and eyecite's
   are the stored runs in `baselines/eyecite/`. Both are timed on the same class of runner.
   The other vector sets are run while building, and only their answers are used.
3. Read the pages: `mise run site:build`, then open `_site/index.html`.
4. Merging it to `main` publishes it: the
   [Deploy site](../.github/workflows/deploy-site.yml) workflow builds the site without
   drafts and deploys it to <https://bench.codexpublicus.org>. While every edition is a
   draft it deploys nothing.

The build prints what it left out. An entry, or the part of one, that says eyecite or
CourtListener gets something wrong stays out until an issue filed with that project is linked
in the register. An entry about another project's tool that the maintainer hasn't checked
(`judged_by`) stops the build.

`--draft` marks the manifest and every page as a draft and prints those unchecked entries,
labelled. `--speed` adds runs timed on the machine at hand, to a draft only. `site:build`
skips drafts without `--drafts`, and `--previous` refuses one. A draft is deleted when its
edition is built.
