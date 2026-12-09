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

---

## Key Review Clarifications & Summary Tables

### 1. Distinctive Diagnostic Contribution & ICASSP Precedent Alignment
Our 4-page empirical audit contributes diagnostic failure-mode evidence across 2,775 papers and aligns directly with two established IEEE ICASSP lines of work:
- **Software-reuse & dataset/benchmark quality auditing at ICASSP (Distinctive Contribution):**
  - C. Cannam, L. A. Figueira, and M. D. Plumbley, *"Sound Software: Towards Software Reuse in Audio and Music Research,"* **IEEE ICASSP 2012** (examines scientific code sharing, licensing/reuse barriers, and research reproducibility).
  - B. Weck and X. Serra, *"Data Leakage in Cross-Modal Retrieval Training: A Case Study,"* **IEEE ICASSP 2023** (audits established datasets to expose hidden evaluation flaws that bias prior conclusions).
  - A. Gonzalez-Jimenez et al., *"Representation-Based Data Quality Audits for Audio,"* **IEEE ICASSP 2026** (conducts empirical data-quality audits to surface hidden defects such as duplicates and mislabels).
  - Rather than proposing new low-level extraction primitives, our distinctive contribution follows this ICASSP auditing paradigm: coupling pointer discovery, target recovery, and repository metadata exposes silent false positives (e.g., *P4runpro* returning HTTP 200 on a truncated GitHub account page while missing the intended code repository), extraction-induced false-negative 404s, and venue-ranking shifts caused by paper-track and host-scope choices (`Table S1`). We will clarify this diagnostic framing in Manuscript Sections 1–2.
- **Network traffic & 5G wireless telemetry research at ICASSP (Conference Theme & Artifact Reuse Relevance):**
  - **IEEE ICASSP 2021** *ZYELL-NCTU Network Anomaly Detection Challenge* (million-scale real-world network traffic dataset studying anomaly detection, label noise, and class imbalance).
  - **IEEE ICASSP 2022** *Root Cause Analysis for Wireless Network Faults Localization Challenge* (real-world 5G wireless operational telemetry and causal graphs studying root-cause localization under missing data and insufficient labels)—directly paralleling 5G wireless signal studies in our audited sample such as *Prism5G* (predicting 5G throughput from SS-RSRP synchronization-signal power, whose published artifact URL returned HTTP 404 on 2026-09-23 UTC).
  - These ICASSP network/5G tasks motivate both (i) auditing non-institutional researchers' self-archived artifacts separately from curated challenge traces or dedicated measurement infrastructures, and (ii) low-burden hybrid recovery of scattered code and trace links from two-column PDFs.

### 2. L1 Host Scope (11 General-Purpose Self-Archiving Platforms vs. 5 Measurement Infrastructures) & Track Hygiene (`Table S1`)
L1 purposefully selected **11 general-purpose self-archiving platforms** (GitHub, GitLab, Bitbucket, Zenodo, Figshare, OSF, Dryad, Kaggle, Dataverse, Hugging Face, and Zenodo DOI `10.5281`) to reflect non-institutional researchers' self-hosting behavior—where link rot and missing licenses concentrate—whereas **CAIDA, RIPE Atlas, M-Lab, Censys, and Shodan** are dedicated third-party measurement infrastructures. Adding those five platforms yields **`+183` matching papers corpus-wide (`1,086` to `1,269`)**, while corpus-wide embedded PDF-URI scanning uncovers **`+95` additional papers** (`1,086` to `1,181`). On verified 2022–2025 full papers, fixing path-based short/poster misclassifications and adding the five platforms complements our original motivation without conflict:

| 2022–2025 Selection (`Table S1`) | IMC | SIGCOMM | NSDI |
|---|---:|---:|---:|
| All collected tracks, original 11 patterns | 175/322 (54.3%) | 183/311 (58.8%) | 250/368 (67.9%) |
| Legacy path-labeled full papers, 11 patterns | 151/232 (65.1%) | 169/259 (65.3%) | 250/368 (67.9%) |
| Program-verified full papers, 11 patterns | 111/152 (73.0%) | 169/261 (64.8%) | 250/368 (67.9%) |
| Program-verified full papers + 5 measurement platforms | **120/152 (78.9%)** | **174/261 (66.7%)** | **256/368 (69.6%)** |

`Table S1` provides all 46 venue–year numerators/denominators, pooled era counts, fresh-extraction comparisons, and PDF-URI sensitivity. In the manuscript, we will refine Section 2.2's rationale and withdraw `"full per-cell coverage"` (111/112 NSDI 2024 papers collected), GitHub dataset-share extrapolation, and steady-state/policy-causality claims.

### 3. L2 Paired HTTP 404 Reversal Audit, Conclusion Reliability & L3 GitHub Sample Scope (`Tables S2-S3`)
- **Why HTTP 404 alone never proves permanent loss (`Table S2`):** Our paired source–target audit (Manuscript Sections 2.3 and 3.2) was purposefully designed to demonstrate that string-level HTTP 404s do not establish permanent artifact loss—PDF line-break truncation causes extracted prefixes to return `404` while full embedded targets return `200`. From 347 historical 404 strings (379 paper–URL pairs), 120 unique GitHub prefixes had a single longer embedded GitHub target with matching visible anchor text; probing the top 20 by fixed SHA-256 hash order on **`2026-09-16 UTC`** (`data/source_target/paired_probe_results.json`) produced **17/20 short-404 / exact-200 status reversals**, of which **13/20** additionally passed dual-extractor replay and expected-page identity checks (kept explicitly distinct in `results/source_target_control.csv`).
- **Distinguishing URL accessibility, artifact availability, and legal reuse permissions (`Table S3`):** Because the historical 1,986-URL batch lacks multi-period per-URL timestamps and undetected license strings do not automatically establish legal prohibitions on redistribution, we will revise Section 4 to clearly separate **URL accessibility**, **actual artifact availability**, and **legal permissions for reuse**, dropping `"permanently lost"` and `"legally non-redistributable"` claims. Likewise, while L3 stratifies 199 GitHub repositories (`Table S3`) because GitHub accounts for **95.7% (`1,900/1,986`; `1,896` parsed `github.com` hosts)** of L1's selected pointers, we will explicitly bound L3 conclusions to visible metadata on sampled GitHub pages rather than generalizing reusability to institutional sites or external data archives.

### 4. Two-Tier Experimental Design, Three-Way Hybrid Synthesis (`script` / `LLM` / `mix`) & URL Controls (`Tables S4-S6`)
Deterministic longitudinal checks cover all 2,775 papers, whereas the 24-paper hash-sampled SIGCOMM 2024 cohort evaluates a **three-way synthesis** (`script`, `LLM`, `mix`: `D_mix(p) = N(U(p) U L(p))`) against content-confirmed targets—testing how combining deterministic extraction + PDF-URI repair with LLM suggestions balances role-specific recall and candidate screening volume without claiming universal superiority over `Federer [22]`:

| Workflow on 24 SIGCOMM 2024 Papers (`Table S4`) | Returned Candidate Pairs | Confirmed Author Hits (/11) | Confirmed Used-Data Hits (/11) |
|---|---:|---:|---:|
| `LLM workflow` (standalone saved suggestions) | 15 | 6/11 | 3/11 |
| `script workflow` (11-pattern visible text) | 47 | 8/11 | 2/11 |
| `URI-only control` (script + restricted PDF-URI repair) | 47 | 9/11 | 2/11 |
| **`mix workflow` (`URI-only` + saved LLM union)** | **53** | **10/11** | **5/11** |
| `federer 2022` (whole-PDF adaptation of DAS rules) | 592 | 9/11 | 7/11 |
| Host-agnostic visible text | 593 | 9/11 | 7/11 |
| Host-agnostic visible text + line-break repair | 739 | 9/11 | 10/11 |
| Host-agnostic embedded PDF URIs (recovers *Shale*) | 672 | 10/11 | 11/11 |
| Host-agnostic combined (`text + line-repair + PDF URIs`) | 964 | 11/11 | 11/11 |

All four third-party data differences between `mix` (`5/11`) and `federer 2022` (`7/11`) occur in a single BGP paper (`P23`); excluding contextual/operational metadata (`CIDR Report`, `PeeringDB`) ties both at `5/9`. Full candidate-role and unique-hit breakdowns are in [results/candidate_role_counts.csv](results/candidate_role_counts.csv) and [results/confirmed_target_comparison.csv](results/confirmed_target_comparison.csv). In revising the manuscript, we will refocus the abstract on role-specific recall and candidate volume (dropping overall accuracy/timeliness claims), add `URI-only` to Table 2, clarify `Federer [22]` as a whole-PDF adaptation of structured Data Availability Statement rules, note larger multi-venue precision/recall benchmarks as future work, sharpen the methodological contrast with author-survey-based `Flittner et al. [20]`, and fix Figures 1–2 (removing outdated Wilson caption text; restoring the *Shale* citation and layout credit) and Section 5 (correcting the heading and noting unlogged historical LLM call parameters; `Table S6`).

---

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

## Optional Verification From Publisher-Obtained Source PDFs

If you obtain the conference PDFs separately from ACM Digital Library / USENIX and place them at the relative paths listed in `data/longitudinal/corpus_manifest.csv` (`pdf_relpath`), you can additionally re-verify raw PDF hashes, Poppler `pdftotext` extraction, and PyMuPDF link-annotation scans (requires Python 3.11+ for `hashlib.file_digest`, Poppler `pdftotext`, and `pymupdf`):

```bash
python -B scripts/verify_from_pdfs.py <directory-with-PDFs>
python -B scripts/check_corpus_annotations.py <directory-with-PDFs>
python -B scripts/check_corpus_text.py <directory-with-PDFs>
```

The supplied Federer [adapter](scripts/federer_adapter.py) is based on the linked [2022 PLOS ONE study](https://doi.org/10.1371/journal.pone.0272845) and its [CC0 source](references/federer_data_processing.R). The paper's original comparison used the identifier extraction component on full layout text. The full published survey used structured Data Availability Statements and additional verification steps. Source details and the license are in `references/`.
