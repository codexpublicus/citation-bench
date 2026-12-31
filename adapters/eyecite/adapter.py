# /// script
# requires-python = ">=3.11"
# dependencies = [
#   "eyecite==2.7.8",
#   # eyecite 2.7.8's own uv.lock, which the vectors were exported under. Newer
#   # reporters-db releases shift some full spans, so the data has to match too.
#   "courts-db==0.10.22",
#   "fast-diff-match-patch==2.0.1",
#   "lxml==6.1.0",
#   "pyahocorasick==2.0.0",
#   "regex==2023.12.25",
#   "reporters-db==3.2.53",
# ]
# ///
"""citation-bench adapter for eyecite: JSONL requests on stdin, JSONL responses on stdout.

Speaks protocol version 2 (docs/protocol.md): request kinds find, resolve and annotate.

--tokenizer picks which of eyecite's two tokenizers runs: ahocorasick, its default and
the one the vectors and the stored runs use, or hyperscan, which needs the hyperscan
package on top of the dependencies above (`mise run corpus:run eyecite --tokenizer
hyperscan` adds it; bench/baseline.py pins the version). The hyperscan database is
compiled at startup with no cache directory, so its cold start includes the compile.
"""

import argparse
import importlib.metadata
import json
import logging
import os
import sys
from pathlib import Path

# eyecite 2.7.8 picks between two tokens that match the same span by the iteration
# order of a set of extractors hashed by their repr, so its output depends on the
# string hash seed: "86 T.C. at 561" is a short cite under PYTHONHASHSEED=1 and a full
# cite under 0 or 2. Pinning the seed keeps every run, stored ones included, the same.
# The seed is fixed at interpreter start, so restart under it when it isn't set.
HASH_SEED = "0"
if os.environ.get("PYTHONHASHSEED") != HASH_SEED:
    os.environ["PYTHONHASHSEED"] = HASH_SEED
    os.execv(sys.executable, [sys.executable, *sys.argv])

sys.path.insert(0, str(Path(__file__).parent))

from eyecite import annotate_citations, get_citations, resolve_citations
from eyecite.models import Document
from eyecite.tokenizers import AhocorasickTokenizer, HyperscanTokenizer
from serialize import citation, resolution

TOKENIZERS = {"ahocorasick": AhocorasickTokenizer, "hyperscan": HyperscanTokenizer}
PROBE = "citation-bench/probe"
# Resolve vectors trip eyecite's "Unknown overlap case" warning on every run.
logging.getLogger("eyecite").setLevel(logging.ERROR)


def text_kwargs(inp):
    key = "markup_text" if inp.get("format") == "html" else "plain_text"
    return {key: inp["text"], "clean_steps": list(inp.get("clean_steps", []))}


def find(req, tokenizer):
    return get_citations(
        tokenizer=tokenizer,
        remove_ambiguous=req.get("options", {}).get("remove_ambiguous", False),
        **text_kwargs(req["input"]),
    )


def handle(req, tokenizer):
    kind = req.get("kind", "find")
    if kind == "find":
        return {"citations": [citation(c) for c in find(req, tokenizer)]}
    if kind == "resolve":
        cites = find(req, tokenizer)
        return {
            "citations": [citation(c) for c in cites],
            "resolution": resolution(cites, resolve_citations(cites)),
        }
    if kind == "annotate":
        opts = req["options"]["annotate"]
        cites = find(req, tokenizer)
        markers = [
            (
                c.span(),
                opts["before"].replace("{i}", str(i)),
                opts["after"].replace("{i}", str(i)),
            )
            for i, c in enumerate(cites)
        ]
        document = Document(**text_kwargs(req["input"]))
        return {
            "text": annotate_citations(
                document.plain_text,
                markers,
                source_text=req["input"]["text"],
                unbalanced_tags=opts.get("unbalanced_tags", "unchecked"),
            )
        }
    raise ValueError(f"unsupported kind {kind!r}")


def engine(tokenizer):
    """What this adapter runs, for the probe's reply."""
    about = {
        "name": "eyecite",
        "version": importlib.metadata.version("eyecite"),
        "tokenizer": type(tokenizer).__name__,
    }
    if isinstance(tokenizer, HyperscanTokenizer):
        about["hyperscan"] = importlib.metadata.version("hyperscan")
    return about


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--tokenizer", choices=sorted(TOKENIZERS), default="ahocorasick")
    tokenizer = TOKENIZERS[ap.parse_args().tokenizer]()
    get_citations("1 U.S. 1", tokenizer=tokenizer)  # warm up before the timed requests
    for line in sys.stdin:
        req = json.loads(line)
        try:
            res = {"id": req["id"], **handle(req, tokenizer)}
        except Exception as e:  # noqa: BLE001 - report and keep serving
            res = {"id": req["id"], "error": f"{type(e).__name__}: {e}"}
        if req["id"] == PROBE:
            res["engine"] = engine(tokenizer)
        sys.stdout.write(json.dumps(res, ensure_ascii=False) + "\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
