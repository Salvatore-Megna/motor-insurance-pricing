# Claims cost forecasting and portfolio risk in motor insurance

[![Aerial view of a motorway interchange](assets/motor-insurance-pricing.jpg)](https://salvatore-megna.github.io/Salvatore-Megna/Insurance/en/index.html)

An insurer can forecast the total cost of claims accurately while overestimating risk for some drivers and underestimating it for others. I measured how much these errors offset each other across 544,206 French policies and what happens when the mix of drivers changes at renewal.

| Language | Dashboard | Full report | Brief |
| --- | --- | --- | --- |
| **English** | [Open](https://salvatore-megna.github.io/Salvatore-Megna/Insurance/en/index.html) | [PDF · 16 pages](reports/motor-insurance-pricing-report-en.pdf) | [PDF · 1 page](reports/motor-insurance-pricing-brief-en.pdf) |
| [Italiano](README.it.md) | [Apri](https://salvatore-megna.github.io/Salvatore-Megna/Insurance/it/index.html) | [PDF · 16 pagine](reports/motor-insurance-pricing-report-it.pdf) | [PDF · 1 pagina](reports/motor-insurance-pricing-brief-it.pdf) |

## Findings

In **Test 11**, the forecast exceeds recorded claims costs by just **€19,473 (+0.20%)**. Across 12 groups defined by driver age and bonus–malus class, absolute errors add up to **31.7%** of recorded costs.

[![In Test 11, ten groups account for €1,575,266 in overestimates and two for €1,555,793 in underestimates. The net overestimate is €19,473. Open the portfolio.](assets/preview-en.svg)](https://salvatore-megna.github.io/Salvatore-Megna/Insurance/en/index.html)

### Test 11 in the context of all 50 tests

I selected Test 11 **after reviewing the results** because it had the smallest absolute percentage error for globally calibrated Gradient Boosting. The median across the 50 tests was **13.39%**. The test sets come from repeated splits of the same portfolio and share some policies.

[![Across 50 tests, absolute percentage error ranges from 0.20% to 161.80%, with a median of 13.39%.](assets/study-en.svg)](https://salvatore-megna.github.io/Salvatore-Megna/Insurance/en/index.html)

## Method

For each split of [freMTPL2](NOTICE.md), I allocated approximately 60% of policies to training, 8% to tuning, 6% to calibration, 6% to selection and 20% to testing. I compared four claim frequency models using a common estimate of claim severity and the same global calibration method.

CatBoost and the Explainable Boosting Machine (EBM) both reduce mean Tweedie deviance relative to Poisson regression with linear splines. **I would retain Gradient Boosting as the benchmark** for this portfolio.

Compared with Gradient Boosting, EBM reduces policy-level deviance in **41 of 50 tests**. In only **13 of those 41** do both the absolute net error and the sum of absolute group errors also fall. The mean reduction in deviance is 0.43%. The 95% confidence interval, adjusted for overlapping samples, runs from −0.22% to +1.08%. These counts describe the observed splits. They do not estimate the probability of success on a new portfolio.

### Portfolio mix and limitations

An insurer may know total exposure at renewal before the breakdown by age becomes available. In **Renewals**, each group’s exposure can vary by up to 10% in either direction. Total policy-years and each group’s error per policy-year stay fixed. The bounds show which net errors are consistent with those assumptions.

These errors do not measure losses or savings. Before changing the tariff, I would check whether group errors persist across several policy years at comparable stages of claims development. Assessing the benefit of switching models would require comparing the average margin per renewal offer, including offers that customers decline, and accounting for premiums, claims, expenses and reinsurance.

## Explore the dashboard

For globally calibrated Gradient Boosting, total exposure alone determines the sign of the error in 46 of 50 tests. The age breakdown resolves three of the four remaining cases. In [Test 1](https://salvatore-megna.github.io/Salvatore-Megna/Insurance/en/index.html#renewals-test=1), only an underestimate is possible once exposure by age band is known. In [Test 11](https://salvatore-megna.github.io/Salvatore-Megna/Insurance/en/index.html#renewals-test=11), the net error can still range from **−€131,927 to +€170,873**. [Method and limitations in the dashboard](https://salvatore-megna.github.io/Salvatore-Megna/Insurance/en/index.html#methods).

## Reproduce the results

To work offline, [download the project](https://github.com/Salvatore-Megna/motor-insurance-pricing/archive/refs/heads/main.zip), extract the ZIP and open `docs/en/index.html` in a browser. Run the commands from the project root.

With Python 3.10 or later and the standard library, check the model comparisons, error measures, renewal outcomes and figures from the [aggregate data](data/).

```sh
python -m src.mtpl
python tools/figure.py --check
python tools/bundle.py check
python -B tools/study_figure.py --check
python -B -m unittest discover -s tests -v
```

In some groups, very few policyholders account for all recorded costs. To protect their privacy, the public data contain only portfolio-level summaries. The [technical guide](TECHNICAL.md) distinguishes checks on those summaries from fitting models on policy records.

[Model fitting](src/fitting/) · [Statistical comparisons](src/mtpl/) · [Errors and renewals](data/renewals.csv) · [Tests](tests/)

---

**Salvatore Megna** · [Report contents](reports/) · [Sources and credits](NOTICE.md) · [Portfolio](https://salvatore-megna.github.io/Salvatore-Megna/en.html)
