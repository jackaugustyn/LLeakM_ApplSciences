#!/usr/bin/env python3
"""Reproduce Supplement S3 from SHA-bound frozen S2 secondary records.

No model, network access, or repository imports are used. Source files are read
only; every output is written beneath --output-dir. See README.md for commands.
"""

import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import json
import math
from pathlib import Path
import platform
import re
import sys

import numpy as np
import scipy
from scipy import stats


BASE = Path("experiment_validation/selector_eos_20261101")
SOURCE_FILES = {
    "samples": (BASE / "secondary/cuda_full/samples.jsonl",
                "d21db74951d772f955b6f3d4c0713cf6584c14d26583abeacd60a372bbfa403a"),
    "summary": (BASE / "secondary/cuda_full/summary.json",
                "05d15424e6ea180d4a70984e23cb99b9a9e537e0a9834f084465515c3da42b17"),
    "secondary_audit": (BASE / "validation/secondary_audit.json",
                        "a9e4002f74b400a4ba186e74ceb233fb1993b637cd2c7f3fcd356429064c9e4f"),
}
SUITES = {
    "trace_control": ("real", ("shuffled", "constant", "cross_prompt")),
    "defense_pilot": ("baseline", ("bucket_8", "pad_32", "batch_2", "batch_4", "rand_pad_8")),
}
MODELS = {
    "qwen_1_5b": ("Qwen2.5-1.5B", "Qwen/Qwen2.5-1.5B-Instruct"),
    "llama_3_2_3b": ("Llama-3.2-3B", "meta-llama/Llama-3.2-3B-Instruct"),
}
BOOTSTRAP_REPLICATES = 10000
TOLERANCE = 1e-12
TOKEN = re.compile(r"[A-Za-z0-9']+")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def file_sha256(path):
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def canonical_sha256(value):
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True,
                     separators=(",", ":"), allow_nan=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def stable_seed(*parts):
    raw = "\x1f".join(map(str, parts)).encode("utf-8")
    return int.from_bytes(hashlib.blake2s(raw, digest_size=4).digest(), "big") & 0x7fffffff


def lexical_cosine(reference, prediction):
    left = Counter(TOKEN.findall(reference.lower()))
    right = Counter(TOKEN.findall(prediction.lower()))
    denominator = math.sqrt(sum(v * v for v in left.values())) * math.sqrt(
        sum(v * v for v in right.values()))
    return sum(v * right[word] for word, v in left.items()) / denominator if denominator else 0.0


def signed_rank(differences):
    """Match the frozen normal approximation; independently check with SciPy."""
    nonzero = differences[differences != 0.0]  # Exact zeros, no epsilon rule.
    n = len(nonzero)
    require(n > 0, "The frozen contrasts must contain nonzero paired differences")
    ranks = stats.rankdata(np.abs(nonzero), method="average")
    w_plus = float(ranks[nonzero > 0].sum())
    w_minus = float(ranks[nonzero < 0].sum())
    _, counts = np.unique(np.abs(nonzero), return_counts=True)
    tie_term = int(np.sum(counts ** 3 - counts))
    variance = (n * (n + 1) * (2 * n + 1) - tie_term / 2.0) / 24.0
    w = min(w_plus, w_minus)
    mu = n * (n + 1) / 4.0
    # W is the smaller rank sum, so the correction moves its z toward zero.
    z = (w - mu + 0.5) / math.sqrt(variance) if w < mu and variance > 0 else 0.0
    p = math.erfc(abs(z) / math.sqrt(2.0))
    independent = stats.wilcoxon(nonzero, zero_method="wilcox", correction=True,
                                 alternative="two-sided", mode="approx")
    require(abs(float(independent.statistic) - w) <= TOLERANCE, "SciPy W mismatch")
    require(abs(float(independent.pvalue) - p) <= TOLERANCE, "SciPy p mismatch")
    return {
        "n_nonzero": n,
        "n_zero": len(differences) - n,
        "w_plus": w_plus,
        "w_minus": w_minus,
        "w_min": w,
        "tie_groups": sum(count > 1 for count in counts.tolist()),
        "tie_term_sum_t3_minus_t": tie_term,
        "null_mean_rank_sum": mu,
        "tie_corrected_variance": variance,
        "z_from_w_min_continuity_corrected": z,
        "p_raw_two_sided": p,
        "rank_biserial": (w_plus - w_minus) / (w_plus + w_minus),
        "scipy_p_raw_two_sided": float(independent.pvalue),
        "scipy_p_absolute_difference": abs(float(independent.pvalue) - p),
    }


def mean_bootstrap_ci(differences, seed):
    rng = np.random.default_rng(seed)
    draws = rng.integers(0, len(differences), size=(BOOTSTRAP_REPLICATES, len(differences)))
    means = differences[draws].mean(axis=1)
    return np.percentile(means, [2.5, 97.5], method="linear").tolist()


def check_ledger(rows, ledger, is_audit):
    selected = [row for row in ledger["paired_contrasts"] if row["suite"] in SUITES]
    lookup = {(r["suite"], r["label"], r["condition"], r["attacker"]): r for r in selected}
    require(len(lookup) == len(selected) == 16, "Unexpected ledger contrast count")
    max_differences = defaultdict(float)
    for row in rows:
        key = tuple(row[k] for k in ("suite", "label", "condition", "attacker"))
        previous = lookup[key]
        require(row["n_nonzero"] == previous["n"], f"n mismatch: {key}")
        for new, old in (
            ("mean_difference", "mean_phi_difference_vs_baseline"),
            ("rank_biserial", "rank_biserial"),
            ("p_raw_two_sided", "p_value"),
            ("p_holm", "p_holm"),
        ):
            difference = abs(row[new] - previous[old])
            require(difference <= TOLERANCE, f"Ledger mismatch: {key}, {new}")
            max_differences[new] = max(max_differences[new], difference)
        old_ci = previous["ci" if is_audit else "ci_prompt"]
        for field, value in zip(("ci95_low", "ci95_high"), old_ci):
            difference = abs(row[field] - value)
            require(difference <= TOLERANCE, f"CI mismatch: {key}, {field}")
            max_differences[field] = max(max_differences[field], difference)
        old_significant = previous["p_holm"] < 0.05
        require(row["significant_holm_0_05"] == old_significant, "Holm decision mismatch")
        if is_audit:
            require(old_significant == previous["significant_holm_0_05"], "Audit decision mismatch")
    return {"status": "PASS", "contrasts_compared": 16,
            "absolute_tolerance": TOLERANCE, "maximum_absolute_differences": dict(max_differences)}


def write_json(path, content):
    path.write_text(json.dumps(content, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
                    encoding="utf-8")


def write_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)  # Python float repr retains round-trip precision.


def tex_p(value):
    if value >= 0.001:
        return f"${value:.4f}$"
    mantissa, exponent = f"{value:.3e}".split("e")
    return rf"${mantissa}\times10^{{{int(exponent)}}}$"


def render_tex(rows):
    table = []
    for suite, (baseline, conditions) in SUITES.items():
        family_title = ("Partial trace ablations: six-test Holm family; baseline = true trace"
                        if suite == "trace_control" else
                        "Framing transformations: ten-test Holm family; baseline = defense-pilot baseline")
        table.append(r"\multicolumn{9}{@{}l}{\textbf{" + family_title + r"}} \\")
        for model_index, label in enumerate(MODELS):
            if model_index:
                table.append(r"\addlinespace[3pt]")
            for row in (r for r in rows if r["suite"] == suite and r["label"] == label):
                condition = row["condition"].replace("_", r"\_")
                if row["condition"] == "cross_prompt":
                    condition = r"cross-prompt$^{\dagger}$"
                cells = [MODELS[label][0], condition, str(row["n_nonzero"]), f"{row['w_min']:g}",
                         tex_p(row["p_raw_two_sided"]), tex_p(row["p_holm"]),
                         f"${row['rank_biserial']:+.4f}$", f"${row['mean_difference']:+.4f}$",
                         f"$[{row['ci95_low']:+.4f},\ {row['ci95_high']:+.4f}]$"]
                table.append(" & ".join(cells) + r" \\")
        if suite == "trace_control":
            table.append(r"\midrule")
    text = r"""\documentclass[a4paper,11pt]{article}
\usepackage[T1]{fontenc}
\usepackage[utf8]{inputenc}
\usepackage{lmodern,amsmath,booktabs,pdflscape,caption,microtype}
\usepackage[margin=15mm]{geometry}
\usepackage[hidelinks]{hyperref}
\setlength{\parindent}{0pt}
\setlength{\parskip}{5pt}
\renewcommand{\thetable}{S3.\arabic{table}}
\captionsetup{font=small,labelfont=bf,justification=raggedright,singlelinecheck=false,hypcap=false}
\begin{document}
\begin{landscape}
{\Large\bfseries Supplement S3: Paired contrasts}\par
\captionof{table}{Paired lexical-score contrasts from the frozen 96-token pilots.
Every difference is condition minus its own suite-specific baseline; all 16 contrasts
use 30 paired prompts. $n_{\ne0}$ is the effective signed-rank sample size after
discarding exact zero differences. $W=\min(W_+,W_-)$; $r_{\rm rb}$ has the same
condition-minus-baseline orientation as $\bar d$. Intervals are nominal percentile-bootstrap
95\% intervals for the mean difference, without multiplicity correction.}
\label{tab:paired_contrasts}
\vspace{3pt}
\renewcommand{\arraystretch}{1.14}
\begin{tabular*}{\linewidth}{@{\extracolsep{\fill}}llrrrrrrr@{}}
\toprule
Model & Condition & $n_{\ne0}$ & $W$ & Raw $p$ & Holm $p$ & $r_{\rm rb}$ & $\bar d$ & Nominal 95\% CI \\
\midrule
@@TABLE@@
\bottomrule
\end{tabular*}
\vspace{4pt}

\small
Each model name denotes its Instruct checkpoint. Controls use the saved
\texttt{real} condition (called ``true'' in the article); transformations use the saved
\texttt{baseline} from \texttt{defense\_pilot}. These baselines have distinct decoder seeds.
Raw $p$ values use the two-sided, tie-corrected normal approximation with a 0.5
continuity correction. Holm adjustment is applied across both models within each family.
All rows have zero discarded pairs and no tied nonzero absolute differences.

$^{\dagger}$Both cross-prompt mean intervals exclude zero, while their Holm-adjusted
signed-rank tests are inconclusive ($p=0.1169$). The intervals concern the mean;
the tests concern a distribution symmetric about zero and use multiplicity correction.
They are not interchangeable. Four of six control and ten of ten transformation
contrasts have adjusted $p<0.05$.
\end{landscape}

{\Large\bfseries Supplement S3: Methods and reproducibility}\par
\textbf{Scope and pairing.}
Table~\ref{tab:paired_contrasts} reports the existing six control and ten transformation
contrasts described in Section~3.9 and Appendix~B of the article. It uses the 600
saved pilot reconstructions within the 3900-record secondary campaign; MAP records
are excluded. For each suite, model and condition, records are sorted by the saved
prompt index and paired with the same model's baseline within that suite. Each pair
has the same prompt and full-response reference. Define
$d_i=\phi_{i,\mathrm{condition}}-\phi_{i,\mathrm{baseline}}$.
The mean and its interval use all 30 differences. No model inference is performed.

\textbf{Signed-rank statistics and effect size.}
Exact zero differences are removed only for the signed-rank calculation. The
remaining $n=n_{\ne0}$ absolute differences receive average ranks for ties.
Let $W_+$ and $W_-$ sum ranks for positive and negative $d_i$, respectively, and let
$t_j$ denote each absolute-value tie-group size. The reported statistic and variance are
\[
 W=\min(W_+,W_-),\qquad
 \mu=\frac{n(n+1)}4,\qquad
 \sigma^2=\frac{n(n+1)(2n+1)-\frac12\sum_j(t_j^3-t_j)}{24}.
\]
For the reported rows, $W<\mu$ and $\sigma^2>0$; use
$z=(W-\mu+0.5)/\sigma$ and the directly evaluated two-sided tail
$p=\operatorname{erfc}(|z|/\sqrt{2})$.
The null is symmetry of the paired-difference distribution about zero; a zero-location
interpretation assumes a continuous symmetric location model.
The signed rank-biserial effect is
$r_{\rm rb}=(W_+-W_-)/(W_++W_-)$, so a negative value denotes lower scores in the
condition. The full-precision outputs also retain both rank sums, the tie term,
variance and corrected $z$. SciPy independently checks $W$ and the raw $p$ values.

\textbf{Multiplicity and intervals.}
Holm correction is applied separately to the six control and ten transformation
tests, each family spanning both models. In a family of size $m$, ordered raw
values $p_{(1)}\le\cdots\le p_{(m)}$ receive
$p^{\rm Holm}_{(i)}=\min\{1,\max_{j\le i}(m-j+1)p_{(j)}\}$.
Significance means adjusted $p<0.05$.
Each mean-difference interval resamples the 30 paired differences with replacement
10,000 times and takes the 2.5th and 97.5th percentiles of the replicate means
(linear quantile interpolation). These nominal intervals have no multiple-comparison
correction and are not inversions of the signed-rank tests.

\textbf{Exact bootstrap seeds.}
Each contrast independently initializes NumPy's \texttt{default\_rng} with
\[
H(\texttt{contrast},\texttt{suite},\texttt{label},\texttt{condition},\texttt{frozen}).
\]
For $H$, convert every argument with Python's \texttt{str}, join with byte
\texttt{0x1f}, UTF-8 encode, take a four-byte BLAKE2s digest, interpret it as an
unsigned big-endian integer, and apply bitwise AND with \texttt{0x7fffffff}.
The exact suite keys are \texttt{trace\_control} and \texttt{defense\_pilot}; the
labels are \texttt{qwen\_1\_5b} and \texttt{llama\_3\_2\_3b}.
Condition keys and integer seeds appear in the CSV and JSON. A single
$10000\times30$ integer draw array indexes differences in ascending prompt-index order.

\textbf{Source binding and limits.}
The script reads \path{secondary/cuda_full/samples.jsonl} below
\path{experiment_validation/selector_eos_20261101/} in a repository or extracted
\texttt{LLeakM-S2-EOS-20261102-v1} package. Its SHA-256 is
\begin{center}\ttfamily\small
d21db74951d772f955b6f3d4c0713cf6584c\\
14d26583abeacd60a372bbfa403a
\end{center}
The bundled source bindings also identify the existing summary and secondary audit;
all 16 rows reproduce their values within $10^{-12}$.
The README gives executable commands, dependencies and verification scope.
This is a reporting supplement to frozen S2; it does not replace or modify S2.
The nominal intervals describe prompt-level variation within this corpus and omit
within-scenario dependence and repeated victim-generation uncertainty.
Condition-specific decoder seeds, single saved transformation realizations,
segmentation and encoder coverage limit causal interpretation. Results remain
conditional lexical measurements of the frozen reconstructor, without a semantic
disclosure or transport-extraction claim.
\end{document}
"""
    return text.replace("@@TABLE@@", "\n".join(table))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", type=Path, required=True,
                        help="Repository root or extracted LLeakM-S2-EOS-20261102-v1 directory")
    parser.add_argument("--output-dir", type=Path, default=Path(__file__).resolve().parent,
                        help="Directory for generated CSV, JSON and LaTeX (default: script directory)")
    args = parser.parse_args()
    source_root = args.source_root.resolve()
    output_dir = args.output_dir.resolve()
    sources = {}
    for name, (relative, expected) in SOURCE_FILES.items():
        path = source_root / relative
        actual = file_sha256(path)
        require(actual == expected, f"Frozen source SHA-256 mismatch: {relative}")
        sources[name] = {"path": relative.as_posix(), "sha256": actual,
                         "bytes": path.stat().st_size}
    require(not any((output_dir / name).resolve() == source_root / rel
                    for name in ("paired_contrasts.json", "verification.json")
                    for rel, _ in SOURCE_FILES.values()), "Output overlaps a source file")
    summary = json.loads((source_root / SOURCE_FILES["summary"][0]).read_text())
    audit = json.loads((source_root / SOURCE_FILES["secondary_audit"][0]).read_text())
    require(summary["complete"] and summary["n"] == 3900, "Incomplete frozen summary")
    require(audit["status"] == "PASS", "Frozen secondary audit did not pass")
    selected, suite_counts, task_ids = [], Counter(), set()
    with (source_root / SOURCE_FILES["samples"][0]).open(encoding="utf-8") as handle:
        for line in handle:
            if not line.strip():
                continue
            row = json.loads(line)
            suite_counts[row["suite"]] += 1
            require(row["task_id"] not in task_ids, "Duplicate source task ID")
            task_ids.add(row["task_id"])
            if row["suite"] in SUITES:
                selected.append(row)
    require(suite_counts == {"trace_control": 240, "defense_pilot": 360, "map": 3300},
            "Unexpected source suite counts")
    grouped = defaultdict(dict)
    phi_max_difference = 0.0
    for row in selected:
        require(row["attacker"] == "frozen", "Unexpected pilot attacker")
        require(row["model"] == MODELS[row["label"]][1], "Unexpected model checkpoint")
        require(canonical_sha256({k: v for k, v in row.items() if k != "record_sha256"})
                == row["record_sha256"], "Record digest mismatch")
        require(hashlib.sha256(row["reference"].encode("utf-8")).hexdigest()
                == row["reference_sha256"], "Reference digest mismatch")
        phi_error = abs(lexical_cosine(row["reference"], row["prediction"]) - row["metrics"]["phi"])
        require(phi_error <= TOLERANCE, "Saved lexical cosine mismatch")
        phi_max_difference = max(phi_max_difference, phi_error)
        key = tuple(row[k] for k in ("suite", "label", "condition", "attacker"))
        require(row["idx"] not in grouped[key], "Duplicate paired prompt index")
        grouped[key][row["idx"]] = row
    expected_keys = {(suite, label, condition, "frozen")
                     for suite, (baseline, conditions) in SUITES.items()
                     for label in MODELS for condition in (baseline, *conditions)}
    require(set(grouped) == expected_keys and len(grouped) == 20, "Unexpected pilot cells")
    require(all(len(cell) == 30 for cell in grouped.values()), "Incomplete pilot cell")

    contrasts, pair_rows = [], []
    for suite, (baseline_condition, conditions) in SUITES.items():
        for label in MODELS:
            baseline = grouped[suite, label, baseline_condition, "frozen"]
            for condition in conditions:
                records = grouped[suite, label, condition, "frozen"]
                require(set(records) == set(baseline), "Pairing index mismatch")
                differences = []
                for idx in sorted(records):
                    current, base = records[idx], baseline[idx]
                    require(current["prompt"] == base["prompt"], "Pairing prompt mismatch")
                    require(current["reference"] == base["reference"], "Pairing reference mismatch")
                    difference = current["metrics"]["phi"] - base["metrics"]["phi"]
                    differences.append(difference)
                    pair_rows.append({"suite": suite, "label": label, "condition": condition,
                                      "baseline_condition": baseline_condition, "idx": idx,
                                      "phi_condition": current["metrics"]["phi"],
                                      "phi_baseline": base["metrics"]["phi"], "difference": difference,
                                      "condition_record_sha256": current["record_sha256"],
                                      "baseline_record_sha256": base["record_sha256"]})
                differences = np.array(differences, dtype=float)
                require(np.isfinite(differences).all(), "Nonfinite paired difference")
                seed = stable_seed("contrast", suite, label, condition, "frozen")
                low, high = mean_bootstrap_ci(differences, seed)
                contrasts.append({"suite": suite, "label": label, "model": MODELS[label][1],
                                  "condition": condition, "baseline_condition": baseline_condition,
                                  "attacker": "frozen", "difference_direction": "condition_minus_baseline",
                                  "n_paired": len(differences), **signed_rank(differences),
                                  "mean_difference": float(differences.mean()),
                                  "ci95_low": low, "ci95_high": high,
                                  "ci_method": "nominal_percentile_bootstrap_mean_paired_difference",
                                  "bootstrap_replicates": BOOTSTRAP_REPLICATES, "bootstrap_seed": seed})
    for suite in SUITES:
        family = [r for r in contrasts if r["suite"] == suite]
        running = 0.0
        for rank, row in enumerate(sorted(family, key=lambda r: r["p_raw_two_sided"]), start=1):
            running = max(running, (len(family) - rank + 1) * row["p_raw_two_sided"])
            row.update(holm_family_size=len(family), p_holm=min(1.0, running))
            row["significant_holm_0_05"] = row["p_holm"] < 0.05
    decisions = {suite: sum(r["significant_holm_0_05"] for r in contrasts if r["suite"] == suite)
                 for suite in SUITES}
    require(decisions == {"trace_control": 4, "defense_pilot": 10}, "Changed Holm conclusions")
    require(all(r["n_zero"] == 0 and r["tie_groups"] == 0 for r in contrasts),
            "Table note about zero and tie counts is no longer valid")
    ledger_checks = {"summary": check_ledger(contrasts, summary, False),
                     "secondary_audit": check_ledger(contrasts, audit, True)}
    environment = {"python": platform.python_version(), "numpy": np.__version__,
                   "scipy": scipy.__version__, "platform": platform.platform()}
    verification = {
        "status": "PASS", "scope": "Frozen pilot arithmetic and source binding only; no model inference",
        "source_records": len(task_ids), "source_suite_counts": dict(suite_counts),
        "pilot_records_validated": len(selected), "pilot_cells": len(grouped),
        "paired_contrasts": len(contrasts), "paired_difference_rows": len(pair_rows),
        "raw_source_sha256_verified": True, "pilot_record_sha256_verified": True,
        "pilot_reference_sha256_verified": True, "same_prompt_and_reference_pairing_verified": True,
        "maximum_saved_lexical_cosine_absolute_difference": phi_max_difference,
        "ledger_comparisons": ledger_checks, "scipy_independent_w_and_p_check": "PASS",
        "maximum_scipy_p_absolute_difference": max(r["scipy_p_absolute_difference"] for r in contrasts),
        "holm_significant_counts": decisions, "nominal_intervals_multiplicity_corrected": False,
        "environment": environment,
        "not_revalidated": ["Model inference", "MAP arithmetic", "Full S2 candidate evidence",
                            "Historical generation provenance", "External journal compliance"],
    }
    output_dir.mkdir(parents=True, exist_ok=True)
    write_json(output_dir / "source_bindings.json", {"package": "LLeakM-S2-EOS-20261102-v1",
               "files": sources, "hash_algorithm": "SHA-256", "source_files_modified": False})
    write_json(output_dir / "paired_contrasts.json", {"supplement": "S3", "table": "S3.1",
               "float_precision": "Python float round-trip representation", "rows": contrasts})
    write_csv(output_dir / "paired_contrasts.csv", contrasts)
    write_csv(output_dir / "paired_differences.csv", pair_rows)
    write_json(output_dir / "verification.json", verification)
    (output_dir / "paired_contrasts.tex").write_text(render_tex(contrasts), encoding="utf-8")
    print(json.dumps({"status": "PASS", "output_dir": str(output_dir),
                      "contrasts": len(contrasts), "holm_significant_counts": decisions,
                      "environment": environment}, indent=2))


if __name__ == "__main__":
    main()
