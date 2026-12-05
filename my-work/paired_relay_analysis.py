#!/usr/bin/env python3
"""Compare relay conditions on common held-out v1.1 simulation run numbers.

Run with: python my-work/paired_relay_analysis.py --out-dir ../paper-results
Requires the v1.1 analysis dependencies and Matplotlib.
"""

import argparse
from pathlib import Path

import matplotlib
import pandas as pd
from sklearn.ensemble import RandomForestClassifier

from report_numbers import RELEASE, RF, VERSION, build_X, check_against_release, training_rows

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter


DIRECT = "Direct path"
BENIGN = "Benign relay"
DROP = "Packet-dropping relay"
PAIRS = "Common direct and benign runs"
TRIPLETS = "Common runs across all three conditions"
N_FOLDS = 5


def evaluate(dataset, probes):
    train = training_rows(dataset)
    conditions = {
        DIRECT: dataset.loc[dataset.scenario.eq("normal")],
        BENIGN: probes.loc[probes.scenario.eq("relay")],
        DROP: dataset.loc[dataset.scenario.eq("greyhole") & dataset.intensity.eq(0.02)],
    }
    for condition, rows in conditions.items():
        if rows.empty or rows.run.duplicated().any():
            raise ValueError(f"Expected exactly one row per run in {condition}")

    evaluation = pd.concat(
        [rows.assign(condition=condition) for condition, rows in conditions.items()],
        ignore_index=True,
    )
    # Round-robin by sorted run number keeps all scenarios with that number in
    # the same fold while distributing the low-numbered runs across folds.
    runs = sorted(set(train.run) | set(evaluation.run))
    fold_by_run = {run: index % N_FOLDS + 1 for index, run in enumerate(runs)}
    evaluation["fold"] = evaluation.run.map(fold_by_run)
    train_folds = train.run.map(fold_by_run)
    predictions = []
    for fold in range(1, N_FOLDS + 1):
        fit = train.loc[train_folds.ne(fold)]
        test = evaluation.loc[evaluation.fold.eq(fold)].copy()
        model = RandomForestClassifier(**RF).fit(build_X(fit), fit.label_class)
        test["predicted_class"] = model.predict(build_X(test))
        test["alarm"] = test.predicted_class.ne("normal")
        test["training_rows"] = len(fit)
        predictions.append(test)
    columns = ["condition", "run", "run_id", "intensity", "fold", "training_rows",
               "predicted_class", "alarm", "delivery_ratio"]
    return pd.concat(predictions, ignore_index=True)[columns].sort_values(["run", "condition"])


def summarize(predictions):
    alarms = predictions.pivot(index="run", columns="condition", values="alarm")
    cohorts = {
        PAIRS: [DIRECT, BENIGN],
        TRIPLETS: [DIRECT, BENIGN, DROP],
    }
    rates, contrasts = [], []
    for cohort, conditions in cohorts.items():
        matched = alarms[conditions].dropna().astype(bool)
        if matched.empty:
            raise ValueError(f"No matched records for {cohort}")
        for condition in conditions:
            rates.append({"cohort": cohort, "condition": condition,
                          "runs": len(matched), "alarms": int(matched[condition].sum()),
                          "alarm_rate": matched[condition].mean()})
        for first, second in zip(conditions, conditions[1:]):
            added = int((~matched[first] & matched[second]).sum())
            removed = int((matched[first] & ~matched[second]).sum())
            contrasts.append({"cohort": cohort, "first": first, "second": second,
                              "runs": len(matched), "alarms_added": added, "alarms_removed": removed,
                              "difference_percentage_points": 100 * (added - removed) / len(matched)})
    return pd.DataFrame(rates), pd.DataFrame(contrasts)


def plot_rates(rates, out_dir):
    labels = {DIRECT: "Direct\npath", BENIGN: "Benign\nrelay", DROP: "Packet-dropping\nrelay"}
    colors = {DIRECT: "#516e82", BENIGN: "#007d77", DROP: "#b65720"}
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.4), sharey=True, layout="constrained")
    for ax, cohort, title in zip(
        axes, (PAIRS, TRIPLETS), ("A. All direct–relay pairs", "B. Matched three-condition subset")
    ):
        rows = rates.loc[rates.cohort.eq(cohort)]
        bars = ax.bar(rows.condition.map(labels), rows.alarm_rate, color=rows.condition.map(colors), width=0.58)
        ax.bar_label(bars, labels=[f"{row.alarms}/{row.runs}" for row in rows.itertuples()], padding=5)
        ax.set_title(title, loc="left", fontsize=10)
        ax.set_ylim(0, 1.15)
        ax.set_yticks([0, .25, .50, .75, 1])
        ax.yaxis.set_major_formatter(PercentFormatter(xmax=1))
        ax.set_axisbelow(True)
        ax.grid(axis="y", color="#dfe5ea")
        ax.spines[["top", "right"]].set_visible(False)
        ax.tick_params(axis="both", length=0)
    axes[0].set_ylabel("Runs flagged as attacks")
    fig.savefig(out_dir / "paired_relay_rates.pdf")
    fig.savefig(out_dir / "paired_relay_rates.png", dpi=250)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", type=Path, required=True)
    args = parser.parse_args()

    release = check_against_release(VERSION)
    dataset = pd.read_csv(RELEASE / release["dataset"]["file"])
    probes = pd.read_csv(RELEASE / release["probes"]["file"])
    predictions = evaluate(dataset, probes)
    rates, contrasts = summarize(predictions)

    args.out_dir.mkdir(parents=True, exist_ok=True)
    predictions.to_csv(args.out_dir / "paired_relay_predictions.csv", index=False)
    rates.to_csv(args.out_dir / "paired_relay_rates.csv", index=False)
    contrasts.to_csv(args.out_dir / "paired_relay_contrasts.csv", index=False)
    plot_rates(rates, args.out_dir)
    print(rates.to_string(index=False))
    print(contrasts.to_string(index=False))


if __name__ == "__main__":
    main()
