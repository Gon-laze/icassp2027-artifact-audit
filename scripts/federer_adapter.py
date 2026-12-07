"""Port the identifier extraction component of Federer (PLOS ONE, 2022).

Source: data_processing.R, retrieved from the paper-linked OSF Code component.
DOI: 10.1371/journal.pone.0272845. Original code: CC0.

The original input is publisher Data Availability Statement text. Passing
pdftotext -layout full text is an explicitly labelled input adaptation. This
module does not implement the study's manual resource verification, HTTP
retries, statement collection, or full survey. No case folding, URL joining,
domain filtering, scheme repair, or benchmark-specific adjustment is added.
"""
from __future__ import annotations

import json
from pathlib import Path
import re

# R string-literal escapes decoded; the unusual [$-_@.&+] range is intentional.
URL_PATTERN = r"http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\(\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))*"
DOI_PATTERN = r"10\.[0-9]*/[a-zA-Z0-9_\.\-\/:]*"

def extract_records(text: str) -> list[dict[str, str]]:
    """Return URLs first, then DOI resolver URLs; preserve source duplicates."""
    records = []
    for match in re.finditer(URL_PATTERN, text):
        raw = match.group(0)
        if "doi" in raw:  # Original grepl is case-sensitive and precedes trim.
            continue
        value = raw
        for pattern in (r"\.$", r",$", r";$", r"\]$", r"\)$"):
            value = re.sub(pattern, "", value)
        records.append({"kind": "url", "raw": raw, "url": value})
    for match in re.finditer(DOI_PATTERN, text):
        raw = match.group(0)
        doi = re.sub(r"\.$", "", raw)
        records.append({"kind": "doi", "raw": raw, "identifier": doi,
                        "url": "http://dx.doi.org/" + doi})
    return records

def extract_urls(text: str) -> list[str]:
    """Return candidates without adding normalization or deduplication."""
    return [record["url"] for record in extract_records(text)]

def self_check() -> dict:
    """Focused rule tests derived from source code, never benchmark outputs."""
    cases = [
        ("plain", "https://example.org/repo", ["https://example.org/repo"]),
        ("duplicates_preserved", "http://example.org/x http://example.org/x",
         ["http://example.org/x", "http://example.org/x"]),
        ("sequential_trim_not_rstrip", "https://example.org/x.)",
         ["https://example.org/x."]),
        ("doi_url_excluded_and_separate_doi_extracted", "https://doi.org/10.1234/ABC.",
         ["http://dx.doi.org/10.1234/ABC"]),
        ("bare_doi", "identifier 10.5678/a-b_c:v1.",
         ["http://dx.doi.org/10.5678/a-b_c:v1"]),
        ("case_sensitive_scheme", "HTTPS://example.org/x", []),
        ("case_sensitive_doi_exclusion", "https://DOI.org/10.1234/x",
         ["https://DOI.org/10.1234/x", "http://dx.doi.org/10.1234/x"]),
        ("substring_doi_exclusion", "https://example.org/doing", []),
        ("line_break_not_repaired", "https://example.org/long\n-name",
         ["https://example.org/long"]),
        ("no_www_scheme_inference", "www.example.org/data", []),
        ("no_semantic_repository_filter", "https://university.example/data",
         ["https://university.example/data"]),
        ("fragments_stopped_by_original_character_class", "https://example.org/data#part",
         ["https://example.org/data"]),
    ]
    results=[]
    for name, value, expected in cases:
        actual=extract_urls(value)
        assert actual==expected, (name, actual, expected)
        results.append({"case":name,"input":value,"expected":expected,"actual":actual,"pass":True})
    return {"status":"PASS","tests":results,
            "scope":"Source-derived rule tests; not a claim of R/ICU interpreter byte-equivalence over arbitrary Unicode, nor full-study reproduction."}

if __name__ == "__main__":
    report=self_check()
    Path(__file__).with_name("adapter_rule_checks.json").write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({"status":report['status'],"tests":len(report['tests'])}))
