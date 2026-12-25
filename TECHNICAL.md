# Reproducing the motor insurance analysis

[Project](README.md) · [Italiano](TECHNICAL.it.md) · [Full report](reports/motor-insurance-pricing-report-en.pdf) · [Dashboard EN](https://salvatore-megna.github.io/Salvatore-Megna/Insurance/en/index.html) · [Dashboard IT](https://salvatore-megna.github.io/Salvatore-Megna/Insurance/it/index.html) · [Sources and notices](NOTICE.md)

A model can improve its predictions at policy level while increasing the error in the total cost of claims. Even a small net error can conceal large discrepancies across groups. This guide separates what can be checked from the published summaries from what requires the original policy and claim records.

## 1. Run the analysis offline

Extract the project and run these commands from its root with Python 3.10 or later. They require only the standard library.

~~~sh
python -m src.mtpl
python -m unittest discover -s tests -v
python tools/figure.py --check
python tools/bundle.py check
~~~

[The analysis entry point](src/mtpl/__main__.py) prints JSON. The three CSV files use the same test numbers throughout. A test identifies a particular split of the portfolio, irrespective of how a model ranks on that split.

| Input | What can be reproduced |
|---|---|
| [Paired scores](data/paired.csv) | Four comparisons of policy-level deviance, their uncertainty and the counts of joint improvements for EBM |
| [Portfolio errors and renewal outcomes](data/renewals.csv) | The lowest and median absolute percentage errors of calibrated Gradient Boosting, and the number of splits in which the sign of the error can be determined at renewal |
| [Selected examples](data/examples.csv) | The opening chart, the signed totals for Tests 1, 11 and 33, and the illustrated renewal bounds for Tests 1 and 11 |

Scores, comparison flags and renewal classifications are inputs to this analysis. The summaries omit the rows for individual groups within each test. Reconstructing those inputs from scratch requires the underlying claim experience and model predictions.

### Regenerate the opening chart

[The figure generator](tools/figure.py) uses the Test 11 row in the examples file to draw two solid bars on the same euro scale. To write the English and Italian SVGs to a separate directory, run

~~~sh
python tools/figure.py --out regenerated
~~~

The two amounts pool overestimates and underestimates separately. The chart shows the net effect of combining them. All euro amounts in the examples file are rounded to the nearest euro after aggregation. Blank entries indicate details omitted from the table. An explicit zero, as in the underestimates for Test 33, has a different meaning.

### Inspect the dashboards

For offline use, extract the project and open `docs/en/index.html` or `docs/it/index.html` in a browser with JavaScript enabled. Both dashboards include their graphics, fonts, data and scripts. The three views cover the portfolio, renewals and model comparisons. The browser generates the CSV downloads locally.

[The bundle utility](tools/bundle.py) separates a dashboard into its components and reassembles them. Use a fresh directory and an unused output filename.

~~~sh
python tools/bundle.py unpack en extracted-en
python tools/bundle.py build extracted-en rebuilt-en.html
~~~

The `check` command compares both reassembled HTML files with their originals byte for byte. This verifies the packaging of the existing results. Estimating the models requires a separate workflow.

For the optional [browser tests](tests/test_dashboard.py), use Playwright for Python 1.62.0 with Chromium and run `python tests/test_dashboard.py`. Set `CHROMIUM` to the path of a compatible local executable if needed. The tests use desktop, tablet and phone layouts in Chromium. They cover emulated input and screen sizes only.

## 2. Interpreting the results

### When errors offset each other

The study groups policies by driver age and bonus–malus class. The first five age bands end at 21, 25, 40, 60 and 75 years. The sixth covers drivers over 75. Splitting each band at a bonus–malus coefficient of 100 gives twelve groups. These historical boundaries keep the comparisons consistent across analyses.

For group $g$, let $P_g$ be the forecast cost, $O_g$ the recorded cost, $E_g$ exposure in policy-years and $d_g=P_g-O_g$. With $O=\sum_g O_g$, the signed percentage error $b$ and the sum of absolute group errors relative to recorded costs $H$ are

$$
b=100\,\frac{\sum_g d_g}{O}, \qquad
H=100\,\frac{\sum_g |d_g|}{O}.
$$

The model comparison uses $|b|$ and $H$. Offsetting errors across groups can reduce $|b|$ while leaving $H$ large. Errors within a group can still cancel before either measure is calculated.

The [portfolio series](data/renewals.csv) stores $b$ for globally calibrated Gradient Boosting to six decimal places in percentage points. Take the absolute value in each row before computing the median. Test 11 was selected after evaluation because its absolute percentage error was the lowest of the 50, at 0.20% against a median of 13.39%. Its group errors amounted to 31.7% of recorded costs in absolute terms. In Test 33 all twelve groups had errors in the same direction, so the two measures coincide before rounding. These figures measure forecast error. Estimating profitability would also require information on premiums, expenses, reinsurance and the offers accepted or declined.

### Paired deviance and uncertainty

Each row of the [paired comparison table](data/paired.csv) covers one of 50 test sets. The four models predict claim frequency using linear-spline Poisson regression, baseline Gradient Boosting, CatBoost or an Explainable Boosting Machine (EBM). They share the training sample's mean claim severity. Each model has its own global calibration factor estimated on the same calibration sample within that split.

The four numerical scores are exposure-weighted Tweedie deviances at power 1.5. For policy $i$, let $e_i$ denote exposure in policy-years, $y_i$ the recorded cost divided by exposure and $\mu_i$ the positive annual pure premium forecast. The [scoring function](src/fitting/metrics.py) computes

$$
D=\frac{4}{\sum_i e_i}\sum_i e_i
\left(\sqrt{\mu_i}+\frac{y_i}{\sqrt{\mu_i}}-2\sqrt{y_i}\right).
$$

[The comparison code](src/mtpl/comparison.py) computes $100(D_{\mathrm{ref}}-D_{\mathrm{challenger}})/D_{\mathrm{ref}}$ within each test and averages the 50 percentage reductions. A positive value favours the challenger. Recomputing the underlying scores requires individual outcomes, exposures and predictions.

| Challenger | Reference | Mean reduction | 95% interval | Holm-adjusted p |
|---|---|---:|---:|---:|
| CatBoost | Linear-spline Poisson | 1.466% | 0.17% to 2.76% | 0.041 |
| EBM | Linear-spline Poisson | 1.744% | 0.31% to 3.18% | 0.037 |
| CatBoost | Baseline Gradient Boosting | 0.149% | −0.33% to 0.63% | 0.269 |
| EBM | Baseline Gradient Boosting | 0.432% | −0.22% to 1.08% | 0.186 |

The test sets share policies. Treating the reductions as independent would understate uncertainty. For their sample standard deviation $s$, the approximate Nadeau–Bengio standard error is $s\sqrt{1/50+0.20/0.60}$, using the test and training shares. The two-sided 95% intervals use 49 degrees of freedom and cover each contrast individually. Holm's procedure adjusts the four one-sided tests of a positive mean reduction. Both intervals against Gradient Boosting include zero.

The final three columns compare EBM with baseline Gradient Boosting. Each flag equals 1 for a strict reduction on the same test and 0 otherwise. The flags were calculated before rounding.

| Column | Quantity compared |
|---|---|
| `ebm_lower_abs_balance` | Absolute percentage error for the entire portfolio |
| `ebm_lower_group_error` | Sum of absolute group errors relative to recorded costs |
| `ebm_lower_radius_per_year` | Uncertainty radius per policy-year given total exposure alone |

EBM reduces deviance in 41 splits. Of these, 13 also improve on both portfolio measures and nine improve on all four measures. The [tests](tests/test_science.py) reconstruct the intersections from the flags and the scores. Verifying the original flags independently requires the group inputs. These counts describe the observed splits and do not estimate the probability of improvement on a new portfolio.

### Exposure mix at renewal

A change in the portfolio mix can upset the balance between groups. In the central scenario, each historical error per policy-year $r_g=d_g/E_g$ stays fixed while group exposure can change by up to 10%. Write $x_g$ for the change in exposure and $\rho$ for its permitted proportion. With only total exposure known, the feasible shifts satisfy $|x_g|\leq\rho E_g$ and $\sum_g x_g=0$. Knowing the exposure in each age band at its observed value also requires the shifts within each band to sum to zero.

With $S=\sum_g d_g$, symmetry gives the following range for the signed portfolio error in euros under either set of constraints.

$$
R(\rho)=\max_{x\text{ feasible}}\sum_g r_g x_g, \qquad
S-R(\rho)\leq S+\sum_g r_g x_g\leq S+R(\rho).
$$

The midpoint minimises the largest possible absolute error when reconstructing the balance. The radius measures this residual uncertainty. [The optimisation code](src/mtpl/minimax.py) constructs a feasible shift and a matching dual bound. [The method tests](tests/test_methods.py) check the certificate against an independent allocation calculation on synthetic inputs. Reproducing the original radii would require the group exposures and unit errors.

In the renewals file, `sign_total` and `sign_age` refer to the 10% scenario. A value of −1 means that every feasible balance is negative, +1 means that every balance is positive, and 0 means the range includes zero. Count the nonzero entries to obtain 46 tests with a determinate sign using total exposure alone and 49 when the age breakdown is available. Tests 1, 36 and 49 account for the difference.

| Example | Total exposure only | Total and exposure by age |
|---|---:|---:|
| [Test 1](https://salvatore-megna.github.io/Salvatore-Megna/Insurance/en/index.html#renewals-test=1) | −€164,755 to +€22,765 | −€80,112 to −€61,879 |
| [Test 11](https://salvatore-megna.github.io/Salvatore-Megna/Insurance/en/index.html#renewals-test=11) | −€171,738 to +€210,684 | −€131,927 to +€170,873 |

Test 11 remains ambiguous even with the age breakdown. The slider for these two examples varies $\rho$ from 0 to 10%. With the observed exposure totals held fixed, the feasible shifts scale in proportion to $\rho$. The dashboard therefore interpolates between the observed balance and each endpoint at 10%. It uses whole-euro inputs, so intermediate values are approximate, especially near a change of sign. The classifications for the 50 tests use the original unrounded bounds at 10%. The ranges express feasible reallocations under fixed unit errors. They assign no probabilities to renewal outcomes.

## 3. Policy-level estimation

### Cohort and information boundaries

The analysis uses two releases of [CASdatasets](NOTICE.md). A previous study reserved 133,780 of 668,896 reconciled policies for testing. Reconstructing that split identifies the policies to exclude before comparing models again. The study release starts with 677,991 policies. Excluding the earlier holdout leaves 544,211. A further five policies have more than five matched claims. The remaining 544,206 policies include 21,102 claim amounts. Exposure is capped at one year for 974 policies. Claims remain uncapped in the main comparison.

[The input code](src/fitting/cohort.py) aggregates amounts by policy before joining to avoid counting the same exposure several times. The recorded count is the number of matched positive amounts. Policies with no matched claims contribute zero cost. The policy identifier is used for joins and sample allocation. The duration weights the annual rate and converts it to a cost for the covered period. Neither enters the predictors. Recorded costs can differ from ultimate settlements.

| Sample | Target share | First split | Role |
|---|---:|---:|---|
| Training | 60% | 326,642 | Estimate the frequency and severity components |
| Tuning | 8% | 43,580 | Choose complexity within model families |
| Calibration | 6% | 32,564 | Estimate scale and group adjustments |
| Selection | 6% | 33,005 | Apply the prespecified model decision rule |
| Test | 20% | 108,415 | Evaluate the frozen choices |

The [ordered seeds](src/fitting/design.py) are 20261212, 20261213, 20261214 and the integers 270001 through 270047. The identifiers are mixed deterministically using unsigned 32-bit arithmetic. A second allocation using the seed XOR 0x5EED partitions the middle 20% into the tuning, calibration and selection samples. A policy has one role within a split and may have different roles across splits. This design evaluates sensitivity to sampling within one portfolio. Generalisation to another insurer or period requires independent evidence.

### Model specifications

The [estimators](src/fitting/predictors.py) model annual frequency using claim count divided by exposure, with exposure as the Poisson weight. Pooled severity is the total recorded claims cost in the training sample divided by the number of matched claims in that sample. Multiplying the frequency prediction by this pooled severity gives an annual pure premium before calibration.

- The actuarial reference uses [linear splines](src/fitting/spline.py) with fixed knots and a ridge penalty of 0.0005 except on the intercept. The linear segments meet at each knot, where their slopes may change. The knots serve a different purpose from the age bands used to assess group errors.
- The predictive baseline uses histogram gradient boosting with Poisson loss, 120 iterations, up to 15 leaves and seed 42. A [separate sensitivity analysis](src/fitting/tuned.py) uses external tuning weights and selects between 15 and 31 leaves.
- CatBoost uses categorical predictors directly, Plain boosting, depths 4 and 6 and early stopping on the tuning set. In a separate severity experiment, the custom [Gamma objective](src/fitting/gamma.py) supplies the negative first and second derivatives of $\eta+y\exp(-\eta)$ with respect to the log prediction $\eta$.
- EBM selects between zero and ten interactions. Early stopping uses 15% of the training sample internally. The external tuning set chooses the interaction specification.

Global calibration scales the forecast by the ratio of recorded to forecast claims costs on the calibration sample. The four models in the comparison table use this adjustment. A separate group variant adds a credibility factor shrunk towards one with a prior of 2,000 policy-years. The factor is constrained to [0.95, 1.15].

The [selection rule](src/fitting/metrics.py) compares ten potential replacements with the linear-spline Poisson reference. It requires a deviance reduction of at least 1%, deterioration in each portfolio error of at most two percentage points and a Gini decline of at most 0.01. The qualifying model with the lowest deviance is selected. If none qualify, the reference is retained. The paired comparisons above evaluate fixed model specifications independently of this selection rule.

### Optional replay using local source data

The following procedure requires the original policy and claim data. Review [the source terms](NOTICE.md) before obtaining them. Use the two pinned source trees below, each containing `freMTPL2freq.rda` and `freMTPL2sev.rda`. Store the four files outside the project under the local filenames in the table. The loader verifies SHA-256 hashes before parsing, then checks the earlier split and final cohort membership.

| Release | CASdatasets repository at the recorded revision | Local filenames |
|---|---|---|
| Earlier holdout | [324c15c · pkg/data](https://github.com/dutangc/CASdatasets/tree/324c15c9995df24c5a36a99087406c526d24c534/pkg/data) | `legacy-freq.rda`, `legacy-sev.rda` |
| Study | [227fb56 · data](https://github.com/dutangc/CASdatasets/tree/227fb56b8734bdb7c0327a41180e01d2ddaeaf26/data) | `current-freq.rda`, `current-sev.rda` |

The [direct dependency pins](requirements-fit.txt) reflect the original Python 3.13 environment. The [policy-level entry point](src/fitting/__main__.py) fits, calibrates and scores models for one split. From an isolated environment with those dependencies installed, this example expects the four files under `../cas-inputs`. It performs actual fitting and may be computationally expensive.

~~~sh
python -m src.fitting ../cas-inputs --test 11
~~~

The command returns the selected configuration, pooled severity and test metrics for five frequency models with common severity under three calibration variants. The fifth model is the separately tuned boosting specification. It falls outside the eleven-way selection rule and the four-model comparison. The JSON gives deviance and signed percentage error for each of the fifteen combinations.

**Verification scope.** The release checks ran `cohort.prepare` on all four source files and reconciled policy counts, exposure and recorded cost for each of the 600 test-by-group combinations. The repository excludes individual records, fitted objects, policy predictions and the underlying group rows. No models were retrained for this release. The optional single-split fitting command has not been validated end to end as part of these checks.
