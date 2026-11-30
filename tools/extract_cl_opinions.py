"""Pull chosen opinions' text columns out of a CourtListener bulk opinions export.

Usage (inside the stare-cl image, which has lbzip2 and the export's CSV reader):
  python extract_cl_opinions.py IDS_FILE OPINIONS_CSV_BZ2 OUT_JSONL

IDS_FILE holds one opinion id per line. Each matching record goes to OUT_JSONL as one
JSON object with the opinion's id, cluster_id, date_modified and every text column,
html_with_citations included. The export is PostgreSQL COPY CSV with backslash escapes,
read with stare_courtlistener.table (stare-builder, pipelines/courtlistener).
"""

import json
import sys
from pathlib import Path

from stare_courtlistener.table import open_table, read_table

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


def main(ids_file, export, out):
    wanted = {
        line.strip() for line in Path(ids_file).read_text().splitlines() if line.strip()
    }
    found = 0
    with open_table(Path(export)) as fh, open(out, "w", encoding="utf-8") as f:
        for n, row in enumerate(read_table(fh, "opinions", COLUMNS), 1):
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
