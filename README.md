# Artifact-link audit reproduction companion

This repository contains the standalone reproduction package, archived observations, and post-review controls for *From Paper Links to Accessible Artifacts in Networking Research* (ICASSP 2027). The 2,775-paper longitudinal survey, 20 selected URL pairs, and 24-paper workflow benchmark use distinct denominators and are kept explicitly separate.

## Standalone Quickstart (No PDFs or Third-Party Packages Required)

Run the full offline audit replay from the repository root using **Python 3.9+ (standard library only, zero external files or network access)**:

```bash
python -B scripts/replay.py
python -B scripts/check_discovery_channels.py
python -B scripts/check_doi_spellings.py
```

`scripts/replay.py` verifies every packaged input file by SHA-256 (`INPUT_PROVENANCE.json` and `NEW_OBSERVATION_PROVENANCE.json`) and deterministically regenerates all output CSV/JSON tables under `results/` (`Tables S1-S6` below) in under one second. See [METHODS.md](METHODS.md) for full algorithmic and evidence-boundary documentation.

> **Why raw conference PDFs are not included (Copyright & Privacy):** The 2,775 proceedings PDFs from IMC, SIGCOMM, and NSDI (5.13 GiB) are copyrighted ACM Digital Library and USENIX publications and may carry institutional download watermarks/metadata. To respect publisher redistribution licenses and privacy—consistent with our paper's stewardship principles—raw PDFs and raw third-party HTTP response bodies are not redistributed here. Instead, this repository ships complete paper identifiers, official program/DOI links (`data/longitudinal/recent_program_types.csv`), byte counts and SHA-256 PDF checksums (`data/longitudinal/corpus_manifest.csv`), corpus-wide text/annotation extraction flags, and pre-extracted layout tokens and embedded URI records for the 24-paper benchmark (`data/matched/layout_P01.json`–`layout_P24.json`, `data/matched/annotations.json`), enabling complete standalone reproduction of all reported statistics.

## Supplementary tables cited in the author response

| Table | Question | Evidence |
|---|---|---|
| S1 | What was counted each year, and what changes with paper type or extraction? | [All 46 venue–year cells, filter `paper_types=all`](results/l1_venue_year.csv), [pooled eras](results/l1_venue_era.csv), [checked paper types](data/longitudinal/recent_program_types.csv), [recent full-paper counts](results/l1_recent_program_rates.csv), [annotation sensitivity (+95 papers)](results/l1_annotation_sensitivity.csv), [historical text index and checksums](data/longitudinal/historical_layout_index.csv), [changed flags](results/l1_fresh_text_changed_flags.csv), [full transition counts](results/l1_text_transitions.csv) |
| S2 | Which requests failed and which published targets could be recovered? | [Historical statuses](data/longitudinal/l2_per_url.csv), [selection frame](data/source_target/selection_frame.csv), [paired outcomes](results/source_target_control.csv), [identity checks](data/source_target/content_identity_results.json) |
| S3 | Which GitHub pages had metadata a reader could inspect? | [Sampling cells](results/l3_cell_sampling.csv), [era counts](results/l3_metadata.csv), [individual page records](data/longitudinal/l3_repo_audit.csv) |
| S4 | Which extraction channels found which confirmed entries? | [Role-specific scores](results/matched_results.csv), [combined-channel comparisons](results/discovery_channels.csv), [individual targets and methods](results/confirmed_target_comparison.csv), [source and content evidence](data/matched/targets.csv), [role sensitivity](results/used_data_role_sensitivity.csv) |
| S5 | What did the other candidates represent? | [Counts by role](results/candidate_role_counts.csv), [candidate-level classifications](results/candidate_roles_by_method.csv), [DOI spelling matches](results/doi_spelling_matches.csv), [unresolved after DOI matching](results/doi_spelling_summary.json) |
| S6 | What changes when different saved LLM outputs are scored on the same papers? | [Scores from the three complete archives](results/saved_batch_sensitivity.csv), [per-paper literal URLs and original archive fingerprints](data/matched/saved_response_batches.json). The Table 2 archive begins with `ccd648db`, alternate A with `e1ed42e7`, and alternate B with `73eebd89`. |

| Evidence | Read first | Item records |
|---|---|---|
| Longitudinal survey and selection sensitivity | [Venue–year counts](results/l1_venue_year.csv), [era counts](results/l1_venue_era.csv), [full-paper rates from checked program labels](results/l1_recent_program_rates.csv) | [PDF manifest with inclusion, extraction flag and current file hash](data/longitudinal/corpus_manifest.csv), [historical URL observations](data/longitudinal/paper_urls.csv), [per-paper type checks](data/longitudinal/recent_program_types.csv) |
| Independent extraction channels | [Annotation sensitivity](results/l1_annotation_sensitivity.csv), [fresh text flag differences](results/l1_fresh_text_changed_flags.csv) | [Dated/current annotation scan flags](data/longitudinal/corpus_annotation_flags.csv), [current Poppler records](data/longitudinal/current_text_replay.csv) |
| HTTP observations | [Per-class counts in replay summary](results/replay_summary.json), [20 paired target tests](results/source_target_control.csv) | [1,986 historical URLs](data/longitudinal/l2_per_url.csv), [347-URL QA selection frame](data/source_target/selection_frame.csv), [dated paired requests](data/source_target/paired_probe_results.json), [expected page identity](data/source_target/content_identity_results.json) |
| Repository metadata | [Era counts](results/l3_metadata.csv), [sample allocation](results/l3_cell_sampling.csv) | [199 observations](data/longitudinal/l3_repo_audit.csv) |
| Four workflows and the extra controls | [Results by method](results/matched_results.csv), [target-level hits](results/confirmed_target_comparison.csv), [role totals](results/candidate_role_counts.csv) | [Cohort and hashes](data/matched/cohort.json), [948 model-assisted source labels](data/matched/adjudicated_roles.csv), [30 source/access targets](data/matched/targets.csv), [frozen outputs](data/matched/predictions_frozen.json), [redirect equivalence](data/matched/observed_aliases.json), [candidate-level role breakdown](results/candidate_roles_by_method.csv) |
| Shale and deterministic access to the published address | [Text, line repair and URI hits](results/deterministic_target_hits.csv) | [Embedded links](data/matched/annotations.json), [Shale token/line inputs](data/matched/layout_P22.json) |

The checked full-paper comparison covers 2022–2025. It gives 111/152, 169/261 and 250/368 matches under the historical patterns for IMC, SIGCOMM and NSDI. Broadening the same rules to five named network platforms gives 120/152, 174/261 and 256/368. Historical all-paper statistics still use the 2,775 collected records. The PDF manifest preserves the original path-derived label; the recent program file records each source-backed label.

The model-assisted reference includes 11 content-confirmed author entry points and 11 content-confirmed third-party data entry points from the dated access checks. An entry is a paper–URL pair, and two pairs can locate the same dataset. The third-party category includes contextual measurements, comparison data and service metadata used in the paper alongside direct experimental inputs. Precision against a complete human ground truth, reproduction of research experiments, and regeneration of historical LLM outputs require additional evidence. Candidate categories identify reference matches, off-role material, malformed strings and unresolved matches.

## Optional Verification From Publisher-Obtained Source PDFs

If you obtain the conference PDFs separately from ACM Digital Library / USENIX and place them at the relative paths listed in `data/longitudinal/corpus_manifest.csv` (`pdf_relpath`), you can additionally re-verify raw PDF hashes, Poppler `pdftotext` extraction, and PyMuPDF link-annotation scans (requires Python 3.11+ for `hashlib.file_digest`, Poppler `pdftotext`, and `pymupdf`):

```bash
python -B scripts/verify_from_pdfs.py <directory-with-PDFs>
python -B scripts/check_corpus_annotations.py <directory-with-PDFs>
python -B scripts/check_corpus_text.py <directory-with-PDFs>
```

The supplied Federer [adapter](scripts/federer_adapter.py) is based on the linked [2022 PLOS ONE study](https://doi.org/10.1371/journal.pone.0272845) and its [CC0 source](references/federer_data_processing.R). The paper's original comparison used the identifier extraction component on full layout text. The full published survey used structured Data Availability Statements and additional verification steps. Source details and the license are in `references/`.
