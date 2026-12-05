# SAUCIS matched-relay analysis and Figure 4

Reproduction package version 1.0.0. It starts from two CSVs of simulated flow and delivery summaries and reproduces the manuscript's matched-relay analysis and Figure 4.

## Inputs and provenance

- `my-work/day9-20072026-release/release/` contains the frozen v1.1 dataset (285 rows), probes (340 rows), and original release manifest. The manifest records the freeze source commit as `80cd580731b948464771874d011c9ad61d72a74e`. The frozen CSVs entered the study repository at `6a59bbe554a9a86a8f119b1be7a34f116f72a350`.
- The archive captures the manuscript revision's analysis sources from the working tree based on study checkout `2d43d3ca3a0b95bf7fd674a830d9fa77fe5affdf`. The matched-run analysis and the change to `report_numbers.py` to read the manifest's frozen probes were working-tree files at that checkout.
- `my-work/paper-reproduction/expected/` holds the three manuscript analysis CSVs. In the ZIP it also holds the Figure 4 reference PDF. `build_figure4.py` extracts the matched-relay drawing from the manuscript's `paper-kit/build_figures.py`. The ZIP includes a SHA-256 inventory. The input checks use the original manifest hashes and accept the CRLF line endings used by some Git checkouts.

## Reproduce

Run commands from the root of this extracted archive or the study repository. Use a Python environment with the packages in `my-work/paper-reproduction/requirements.txt`. The v1.1 manifest records Python 3.14.4, pandas 3.0.3 and scikit-learn 1.9.0. Matplotlib renders the separate reference charts emitted by the analysis script. ReportLab 4.4.9 builds the manuscript's vector PDF. Once the packages are present, every command runs offline.

```sh
python -X utf8 -B my-work/paper-reproduction/verify.py
python -X utf8 -B my-work/paired_relay_analysis.py --out-dir reproduced
python -X utf8 -B my-work/paper-reproduction/verify.py --outputs reproduced
python -X utf8 -B my-work/paper-reproduction/build_figure4.py --predictions reproduced/paired_relay_predictions.csv --out reproduced/paired_relay_en.pdf
```

The three CSVs give out-of-fold predictions, matched alarm rates and paired alarm changes. The run-level folds keep all observations sharing a run number together. The direct and benign relay comparison has 40 matched pairs, with 6 and 35 alarms. The three-condition comparison has 10 matched triplets, with 2 direct-path, 8 benign-relay and 8 packet-dropping-relay alarms. The two relay conditions agree on every binary alarm in those ten triplets.

To redraw Figure 4 directly from the archived predictions, use pandas and ReportLab:

```sh
python -X utf8 -B my-work/paper-reproduction/build_figure4.py --predictions my-work/paper-reproduction/expected/paired_relay_predictions.csv --out reproduced/paired_relay_en.pdf
```

To regenerate the separate v1.1 report summary after creating `reproduced/` with either workflow:

```sh
python -X utf8 -B my-work/report_numbers.py --out reproduced/report_numbers_v1.1.json
```

## Scope and verification

The results describe the supplied simulated runs and tested relay conditions. The packet-dropping comparison covers ten matched run numbers at a 2% configured drop probability. This package begins after simulation and feature extraction. The analysis fits fresh forests from CSV and needs only the feature list in the manifest's model entry. The standalone report script also includes values quoted from earlier notebook experiments, identified in its JSON output.

## Independent verification of archive v1.0.0

The archive was extracted into a new directory. Its SHA-256 inventory and both frozen input CSVs matched the recorded checksums. An isolated CPython 3.14.4 environment with pandas 3.0.3, scikit-learn 1.9.0, joblib 1.5.3, Matplotlib 3.11.2 and ReportLab 4.4.9 ran the extracted scripts. For v1.0.0, use joblib 1.5.3 and Matplotlib 3.11.2 alongside the requirements shipped in the archive to match that environment.

- The five forests were fitted from the frozen CSVs. All 90 predictions, five alarm-rate rows and three contrasts matched their reference CSVs byte for byte.
- The regenerated v1.1 report summary matched the recorded JSON data, including the grouped mean macro-F1 of 0.788 and binary attack F1 of 0.960.
- Figure 4 from the new predictions matched the reference in its decoded drawing commands and at every pixel when rendered at 300 dpi. A byte comparison also matched when Figure 4 was redrawn in the original figure environment (Python 3.12.14, pandas 3.0.1 and ReportLab 4.4.9).

These checks start from the frozen CSVs after feature extraction. Archive v1.0.0 was verified as packaged and remains unchanged.
