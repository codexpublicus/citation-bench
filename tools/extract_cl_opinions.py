"""Pull chosen opinions' text columns out of a CourtListener bulk opinions export.

Usage:
  python extract_cl_opinions.py IDS_FILE OPINIONS_CSV_BZ2 OUT_JSONL

IDS_FILE holds one opinion id per line. Each matching record goes to OUT_JSONL as one
JSON object with the opinion's id, cluster_id, date_modified and every text column,
html_with_citations included. Only the standard library is used (Python 3.13 or later).

The export is PostgreSQL COPY CSV with a backslash escape character: every non-null value
is quoted, a null is an empty unquoted field, and a quote or backslash inside a value is
escaped with a backslash instead of being doubled. Text columns hold raw newlines, and the
HTML columns run past the csv module's default field size limit. A null comes out as JSON
null and an empty string as "". The .csv.bz2 is streamed through `lbzip2 -dc` when that is
on PATH, else through Python's bz2 module.
"""

import bz2
import contextlib
import csv
import io
import json
import shutil
import subprocess
import sys
from pathlib import Path

COLUMNS = (
    "id",
    "cluster_id",
    "date_modified",
    "html_with_citations",
    "xml_harvard",
    "html_lawbox",
    "html_columbia",
    "html_anon_2020",
    "html",
    "plain_text",
)


class ExportDialect(csv.Dialect):
    delimiter = ","
    quotechar = '"'
    escapechar = "\\"
    doublequote = False
    skipinitialspace = False
    lineterminator = "\n"
    quoting = getattr(csv, "QUOTE_NOTNULL", csv.QUOTE_MINIMAL)
    strict = True


@contextlib.contextmanager
def open_export(path):
    """Yield the export as decompressed text, newline-preserving as the csv module needs."""
    path = Path(path)
    if path.suffix != ".bz2":
        with path.open(encoding="utf-8", newline="") as fh:
            yield fh
        return
    lbzip2 = shutil.which("lbzip2")
    if lbzip2 is None:
        with bz2.open(path, "rt", encoding="utf-8", newline="") as fh:
            yield fh
        return
    process = subprocess.Popen([lbzip2, "-dc", str(path)], stdout=subprocess.PIPE)
    stopped = False
    try:
        yield io.TextIOWrapper(process.stdout, encoding="utf-8", newline="")
    except BaseException:
        stopped = True
        raise
    else:
        # Leaving before the end of the stream (every id found) is not an error.
        stopped = bool(process.stdout.read(1))
    finally:
        if stopped:
            process.kill()
        process.stdout.close()
        code = process.wait()
        if code != 0 and not stopped:
            raise OSError(f"lbzip2 failed on {path} (exit {code})")


def read_rows(fh, columns):
    """Yield one dict per record, holding only `columns`; a null is None."""
    if not hasattr(csv, "QUOTE_NOTNULL"):
        raise SystemExit(
            "Python 3.13 or later is needed to tell nulls from empty strings"
        )
    csv.field_size_limit(2**31 - 1)
    reader = csv.reader(fh, dialect=ExportDialect)
    header = next(reader, None)
    if header is None:
        raise ValueError("the export is empty")
    missing = [c for c in columns if c not in header]
    if missing:
        raise ValueError(f"header lacks {', '.join(missing)}")
    picks = [(c, header.index(c)) for c in columns]
    for record, row in enumerate(reader, 1):
        if len(row) != len(header):
            raise ValueError(
                f"record {record} (line {reader.line_num}) has {len(row)} fields, "
                f"expected {len(header)}"
            )
        yield {c: row[i] for c, i in picks}


def main(ids_file, export, out):
    wanted = {
        line.strip() for line in Path(ids_file).read_text().splitlines() if line.strip()
    }
    found = 0
    with open_export(export) as fh, open(out, "w", encoding="utf-8") as f:
        for n, row in enumerate(read_rows(fh, COLUMNS), 1):
            if row["id"] in wanted:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
                found += 1
                if found == len(wanted):
                    break
            if n % 500_000 == 0:
                print(
                    f"{n:,} records read, {found:,} found", file=sys.stderr, flush=True
                )
    print(f"{found:,} of {len(wanted):,} opinions found", file=sys.stderr)


if __name__ == "__main__":
    main(*sys.argv[1:4])
