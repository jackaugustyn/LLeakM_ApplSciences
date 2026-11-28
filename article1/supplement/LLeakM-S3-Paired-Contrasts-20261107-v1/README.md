# Supplement S3: Paired contrasts

`paired_contrasts.pdf` contains **Supplementary Table S3.1**, the six partial
trace-ablation and ten framing-transformation contrasts from the frozen 96-token
pilots. It addresses revision item REV-R4-R1-W1 using saved numerical records.
There are no new model calls. The original `LLeakM-S2-EOS-20261102-v1` archive is
unchanged; this reporting supplement accompanies it.

## Files

- `paired_contrasts.pdf` and `.tex`: readable table and exact methods.
- `paired_contrasts.csv` and `.json`: all 16 contrasts at Python float round-trip
  precision, including rank sums, effective n, tie correction, raw and adjusted
  p values, effect sizes, mean differences, nominal intervals and integer seeds.
- `paired_differences.csv`: all 480 paired differences, with source record hashes.
- `generate_paired_contrasts.py`: standalone generator, with frozen source hashes.
- `source_bindings.json`: SHA-256 bindings to the samples and both numerical ledgers.
- `verification.json`: checks performed, numerical tolerances, differences and
  actual Python/NumPy/SciPy versions.
- `s2_extraction_reproduction.json`: isolated reproduction from the three input
  files extracted from S2, byte-identical generated outputs, and unchanged S2 hash.
- `validation/`: PDF build logs, rendered pages and a local layout-check receipt.

## Reproduction

Python 3.10.12, NumPy 1.22.0 and SciPy 1.8.0 were used for the verified build.
The script requires NumPy and SciPy, uses no repository imports, model weights,
GPU or network access, and reads its input files without modifying them.

From this supplement directory, using the repository as input:

```sh
python3 generate_paired_contrasts.py --source-root /path/to/LLeakM --output-dir reproduced
pdflatex -halt-on-error -interaction=nonstopmode -output-directory=reproduced reproduced/paired_contrasts.tex
pdflatex -halt-on-error -interaction=nonstopmode -output-directory=reproduced reproduced/paired_contrasts.tex
```

To use the frozen S2 package, extract it separately and pass the extracted
`LLeakM-S2-EOS-20261102-v1` directory (the directory containing
`experiment_validation/`) as `--source-root`:

```sh
python3 generate_paired_contrasts.py --source-root /path/to/LLeakM-S2-EOS-20261102-v1 --output-dir reproduced-from-S2
```

PDF building requires a local LaTeX distribution with `lmodern`, `amsmath`,
`booktabs`, `pdflscape`, `caption`, `microtype`, `geometry` and `hyperref`.
Each command writes only under the chosen output directory. The generator stops
if any of the three input-file hashes differs from the frozen version.

## Statistical definitions

Every paired difference is **condition minus its own suite-specific baseline**.
Controls use `trace_control/real`; transformations use `defense_pilot/baseline`.
These two baselines have different decoder seeds. Pairing uses model and saved
prompt index, with identical prompt and reference checked within every pair.
Prompt indices are sorted before computation. The 600 selected saved pilot
reconstructions form 20 cells (four baselines and 16 contrasted conditions).

Only exact zero differences are discarded for Wilcoxon; all 30 differences enter
the mean and its bootstrap. The statistic is `W = min(W_plus, W_minus)`, with
average ranks for tied nonzero absolute differences. Its normal variance is
`[n(n+1)(2n+1) - sum(t^3-t)/2]/24`, where `t` runs over absolute-value tie-group
sizes. The normal approximation uses the 0.5 continuity correction toward zero
and a directly evaluated two-sided tail through `math.erfc`. The signed
rank-biserial effect is `(W_plus-W_minus)/(W_plus+W_minus)` and therefore has the
same condition-minus-baseline orientation as the mean. SciPy independently checks
the statistic and raw p values. All 16 actual contrasts have n=30, no zero
differences and no tied absolute differences; the tie rule is still implemented.

Holm correction uses separate six-test and ten-test families, each spanning both
models. Four of six controls and ten of ten transformations have Holm p < 0.05.
The nominal mean-difference intervals resample 30 paired differences with
replacement 10,000 times, then take the 2.5th and 97.5th percentiles with linear
interpolation. They are not corrected for multiple comparisons.

Each bootstrap generator is separately initialized with
`H('contrast', suite, label, condition, 'frozen')`, exactly as declared in the
article's Appendix B. `H` applies Python `str` to each argument, joins using
byte `0x1f`, UTF-8 encodes, takes a four-byte BLAKE2s digest, interprets that as
an unsigned big-endian integer, and bitwise-ANDs it with `0x7fffffff`.
`numpy.random.default_rng` draws one `(10000, 30)` array of indices for each
contrast. The integer seed and exact source keys are included in every row.

The two cross-prompt nominal mean intervals exclude zero, while both
Holm-adjusted signed-rank p values are 0.1169 at displayed precision. The mean
interval and the signed-rank test concern different summaries and use different
multiplicity treatment. The signed-rank null is a paired-difference distribution
symmetric about zero, with a zero-location interpretation under a continuous,
symmetric location model. The mean interval is not an inversion of that test.

## Verification scope and limits

The generator verifies the raw bytes of the complete 3900-record samples file
and both existing numerical ledgers. It checks source counts, unique task IDs,
20 complete pilot cells, the 600 pilot record and reference hashes, reconstructed
lexical cosine for those 600 saved reference/prediction pairs, pairing identity,
all 16 numerical contrasts, the independently computed SciPy statistic/p values,
and the frozen 4/6 and 10/10 Holm decisions. Every shared numerical field is
compared with both `secondary/cuda_full/summary.json` and
`validation/secondary_audit.json`, with maximum absolute differences recorded
and tolerance `1e-12`. Both mean differences and bootstrap interval endpoints
reproduce exactly in the verified environment. This check does not rerun the
full S2 verifier or recompute MAP results, candidate evidence, or model inference.
The standalone generator was also run outside the repository using only the
three input files extracted from S2; all six generated CSV, JSON and LaTeX files
were byte-identical. The PDF has one landscape table page and one portrait
methods page, with no LaTeX warnings or overfull/underfull boxes in the final
build log; both rendered pages were visually checked.

These prompt-level intervals omit within-scenario dependence, repeated victim
generations and unresolved measurement error. The pilot uses condition-specific
decoder seeds and one saved realization per condition. Transformations can
change segmentation and retained encoder coverage. The table reports conditional
lexical performance of the frozen reconstructor; it adds no semantic-disclosure,
channel-protection or passive-transport-extraction claim.
