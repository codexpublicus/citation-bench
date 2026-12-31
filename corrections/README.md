# Corrections

`corrections.ndjson` has the citations no rule can read: one line per stretch of one opinion,
in the form [`schema/correction.schema.json`](../schema/correction.schema.json) sets, with the
right answer, the evidence for it and the owner's ruling. It is empty: nothing has been ruled
yet.

A correction is `proposed` until the owner rules on it, and applies nowhere before that. Once
`active` it has a vector in `vectors/corrections/` made from its text at the span and its
expected answer (`vector_for` in [`bench/corrections.py`](../bench/corrections.py)). It is
`stale` when the opinion's text under it moved, and `retired` when a citare release gives the
right answer without it. A retired line stays in the file with its vector.

| Command | What it checks |
|---|---|
| `uv run --with jsonschema bench/corrections.py check` | The schema, ids in order, hashes and spans, the vector of every active and retired correction, that none is `stale`. With `--previous FILE`, that nothing in the last edition is gone or changed without a new ruling. Part of `mise run check`. |
| `uv run bench/corrections.py text` | stare.pub still serves the recorded text at each active span. If it moved, the new span is printed for a person to enter. |
| `uv run bench/corrections.py output --adapter CMD` | The engine's answer over each active span is still the recorded wrong one. A right answer means the correction can be retired; a third answer means it needs a new look. |

Engines are scored without corrections.
