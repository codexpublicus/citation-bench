# Vectors for the misses register

Minimal inputs from [`misses/register.ndjson`](../../misses/README.md), one per entry whose
pattern no other vector set holds. `source.miss` names the entry. The expected answers are
`proposed`: an AI agent drafted them and nobody has verified them, so they aren't a reference
for any accuracy number.

`mise run bench:misses citare` or `eyecite` scores an engine on them. Every vector an engine
fails is in its baseline (`baselines/`), so a fix shows up as a newly passing vector.
`mise run check` fails if a vector here has no entry, or an entry's input or expected answer
isn't the vector's.
