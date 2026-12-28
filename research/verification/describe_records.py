"""Descriptive reaggregation of recorded measurements from a fixed evaluation."""
import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

plt.rcParams["pdf.fonttype"] = 42
import numpy as np
import pandas as pd

METRICS = [
    "entropy_cipher", "npcr_controlled", "uaci_controlled", "npcr_fresh_baseline",
    "uaci_fresh_baseline", "corr_h_cipher", "corr_v_cipher", "corr_d_cipher",
    "abs_corr_h_cipher", "abs_corr_v_cipher", "abs_corr_d_cipher",
    "chi2_cipher", "chi2_pass_5pct",
]


def describe(groups, unit):
    for labels, frame in groups:
        for metric in METRICS:
            raw = pd.to_numeric(frame[metric], errors="coerce").astype(float)
            values = raw[np.isfinite(raw)]
            quantiles = values.quantile([.05, .25, .50, .75, .95])
            yield dict(unit=unit, group=labels, metric=metric, n=len(values),
                       missing=int(frame[metric].isna().sum()),
                       invalid=int((~np.isfinite(raw) & frame[metric].notna()).sum()),
                       mean=values.mean(), median=quantiles[.50], minimum=values.min(),
                       maximum=values.max(), sd=values.std(), variance=values.var(),
                       p05=quantiles[.05], p25=quantiles[.25], p75=quantiles[.75],
                       p95=quantiles[.95], iqr=quantiles[.75]-quantiles[.25])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("exports", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.mkdir(exist_ok=True, parents=True)
    images = pd.read_csv(args.exports / "individual_results.csv")
    channels = pd.read_csv(args.exports / "per_channel_results.csv")
    if not images.status.eq("ok").all():
        raise ValueError("Historical success-only table expected; inspect failed records.")
    source_summary = pd.read_csv(args.exports / "dataset_summary.csv").set_index("dataset")
    if not source_summary.index.is_unique or set(source_summary.index) != set(images.dataset):
        raise ValueError("collection roster mismatch in dataset_summary.csv")
    for field in source_summary.columns:
        metric, _, summary = field.rpartition("_")
        if summary not in {"mean", "sd", "n"}:
            continue
        statistic = {"mean": "mean", "sd": "std", "n": "count"}[summary]
        values = images.groupby("dataset")[metric].agg(statistic)
        np.testing.assert_allclose(values.loc[source_summary.index], source_summary[field],
                                   atol=1e-12, rtol=1e-9, err_msg=field)
    for axis in "hvd":
        name = f"corr_{axis}_cipher"
        channels["abs_" + name] = channels[name].abs()
        expected = images.image_id.map(channels.groupby("image_id")["abs_" + name].mean())
        np.testing.assert_allclose(images["abs_" + name], expected, atol=1e-14)
    rows = []
    for data, unit, category in [(images,"image","mode"), (channels,"channel","channel")]:
        groups = [("all", data), *data.groupby("dataset"), *data.groupby(category)]
        groups.extend(("/".join(key), part) for key, part in data.groupby(["dataset",category]))
        rows.extend(describe(groups, unit))
    pd.DataFrame(rows).to_csv(args.output / "distributions.csv", index=False)
    weighted = []
    for metric in METRICS:
        valid = images[np.isfinite(images[metric])]
        weighted.append(dict(metric=metric, images=len(valid), bytes=int(valid.raw_bytes.sum()),
                             image_mean=valid[metric].mean(), dataset_mean=valid.groupby("dataset")[metric].mean().mean(),
                             size_weighted_image_score=np.average(valid[metric],weights=valid.raw_bytes),
                             channel_mean=channels[metric].mean()))
    print(pd.DataFrame(weighted).to_csv(index=False), end="")
    figure, axes = plt.subplots(2, 3, figsize=(12, 7), layout="constrained")
    collections = list(images.groupby("dataset"))
    for ax, (metric, title) in zip(axes.flat, [
        ("entropy_cipher","Entropy (bits per byte)"), ("npcr_controlled","Controlled NPCR (%)"),
        ("npcr_fresh_baseline","Fresh NPCR (%)"), ("uaci_controlled","Controlled UACI (%)"),
        ("uaci_fresh_baseline","Fresh UACI (%)"), ("abs_corr_h_cipher","Absolute horizontal correlation")
    ]):
        ax.boxplot([d[metric] for _, d in collections], flierprops={"markersize":1}, widths=.55)
        ax.set_xticks(range(1, len(collections)+1), [name for name,_ in collections], rotation=65, ha="right")
        ax.set_title(title)
    figure.savefig(args.output / "recorded-distributions.pdf", metadata={"CreationDate": None})
    plt.close(figure)


if __name__ == "__main__":
    main()
