# Motor Insurance Pricing and Portfolio Risk

**Python · Actuarial modelling · Motor insurance · Portfolio risk**

An insurer can forecast total claims costs almost exactly while overestimating costs for some drivers and underestimating them for others. If different groups renew at different rates, those errors may no longer cancel out. I studied how much the mix of policyholders matters for a French motor liability portfolio.

## Reports and dashboards

| Resource | English | Italiano |
| --- | --- | --- |
| Dashboard | [Open dashboard](https://salvatore-megna.github.io/Salvatore-Megna/Insurance/en/index.html) | [Apri la dashboard](https://salvatore-megna.github.io/Salvatore-Megna/Insurance/it/index.html) |
| Analysis | [Read the study](README.en.md) | [Leggi lo studio](README.it.md) |
| PDF | [One-page overview](docs/project-page.pdf) | [Scheda di sintesi · 1 pagina](docs/project-page.it.pdf) |

## At a glance

| Study design | Details |
| --- | --- |
| Portfolio | 544,206 French motor liability policies from freMTPL2 |
| Evaluation | 50 overlapping test sets drawn from the same portfolio |
| Groups | 12 combinations of driver age and bonus–malus class |
| Renewal scenario | Each group’s exposure can change by up to 10% while total policy-years remain fixed |

## Key results

**In Test 11, the total forecast exceeded recorded claims costs by just 0.20%.** Overestimates of €1,575,266 almost cancelled out underestimates of €1,555,793. Across the 12 groups, absolute errors added up to 31.7% of recorded costs.

I chose Test 11 after reviewing all 50 results because it had the smallest absolute percentage error for globally calibrated Gradient Boosting. The median was **13.39%**.

[![In Test 11 the difference between total overestimates and underestimates is €19,473.](assets/preview-en.svg)](https://salvatore-megna.github.io/Salvatore-Megna/Insurance/en/index.html)

**At renewal, even the direction of the error can change.** In [Test 11](https://salvatore-megna.github.io/Salvatore-Megna/Insurance/en/index.html#renewals-test=11), the same errors per policy-year were compatible with outcomes ranging from a €131,927 underestimate to a €170,873 overestimate, even with exposure by age band held fixed.

## Methodology

I compared four claim frequency models using a common estimate of average claim severity. I evaluated prediction errors for individual policies, for groups of drivers and for the portfolio as a whole.

The Explainable Boosting Machine reduced policy-level deviance relative to Gradient Boosting in 41 of 50 tests. In only 13 of those 41 did both portfolio measures improve. Before changing tariffs, I would check whether the same groups show persistent errors over several policy years.

## Reproduce the results

Python 3.10 or later is sufficient to check the published aggregates, figures and dashboard bundles.

```sh
python -m src.mtpl
python tools/figure.py --check
python tools/bundle.py check
```

The public files contain aggregate results. The [technical guide](TECHNICAL.md) explains how to fit models with a separate copy of the policy records.

## Repository contents

- [Aggregate data](data/), [model fitting](src/fitting/) and [statistical checks](src/mtpl/)
- [One-page overview in LaTeX](docs/project-page.tex) and [Italian version](docs/project-page.it.tex)
- [Data sources and acknowledgements](NOTICE.md)

For offline use, extract the repository and open `docs/en/index.html` or `docs/it/index.html`.
