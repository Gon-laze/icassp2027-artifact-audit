"""Compare resolver spellings by exact DOI path in a single paper, offline.

Run after the main replay. Pass the supplemental repository root, or place this
script in its scripts directory. Add --rows to save every changed label match.
The original URL-based outputs are inputs to the sensitivity check.
"""
import argparse
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import urlsplit


def read_rows(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def doi_spelling(address):
    try:
        parts = urlsplit(address)
    except ValueError:
        return None
    if parts.scheme not in {"http", "https"} or parts.netloc.lower() not in {"doi.org", "dx.doi.org"}:
        return None
    if parts.query or parts.fragment or not parts.path.startswith("/10.") or "/" not in parts.path[1:]:
        return None
    # Deliberately literal. The paper, case, punctuation, escapes, and full DOI
    # path must agree. A matching truncated path does not establish a valid DOI.
    return parts.path[1:]


def compare(root):
    source = defaultdict(list)
    for row in read_rows(root / "data/matched/adjudicated_roles.csv"):
        doi = doi_spelling(row["url"])
        if doi:
            source[(row["paper_id"], doi)].append(row)

    changed = []
    counters = defaultdict(Counter)
    distinct = defaultdict(set)
    for row in read_rows(root / "results/candidate_roles_by_method.csv"):
        method, paper, url = row["method"], row["paper_id"], row["canonical_url"]
        doi = doi_spelling(url)
        distinct[method].add((paper, ("doi_path", doi) if doi else ("url", url)))
        metrics = counters[method]
        metrics["original_candidates"] += 1
        if row["category"] != "unmatched_to_source_census":
            continue
        metrics["unmatched_at_url_level"] += 1
        matches = source.get((paper, doi), [])
        if not matches:
            metrics["still_unmatched"] += 1
            continue
        roles = sorted({record["role"] for record in matches})
        role = roles[0] if len(roles) == 1 else "conflicting_roles"
        metrics["attributed_" + role] += 1
        changed.append({"method": method, "paper_id": paper, "candidate_url": url,
                        "same_doi_path": doi, "source_urls": " | ".join(sorted({r["url"] for r in matches})),
                        "source_roles": " | ".join(roles)})

    targets = read_rows(root / "data/matched/targets.csv")
    doi_targets = sum(bool(doi_spelling(r["source_url"])) for r in targets)
    for method, pairs in distinct.items():
        counters[method]["candidates_after_doi_grouping"] = len(pairs)
    return {"doi_spelling_targets_among_all_reference_entries": doi_targets,
            "methods": {method: dict(metrics) for method, metrics in counters.items()}}, changed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", nargs="?", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--rows", type=Path, help="CSV output path for row-by-row comparison")
    parser.add_argument("--summary", type=Path, help="JSON output path")
    args = parser.parse_args()
    report, changed = compare(args.root)
    if args.rows:
        fields = ("method", "paper_id", "candidate_url", "same_doi_path", "source_urls", "source_roles")
        with args.rows.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fields, lineterminator="\n")
            writer.writeheader()
            writer.writerows(changed)
    result = json.dumps(report, indent=2, sort_keys=True) + "\n"
    if args.summary:
        args.summary.write_text(result, encoding="utf-8")
    print(result, end="")


if __name__ == "__main__":
    main()
