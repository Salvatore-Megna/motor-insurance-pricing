# Motor insurance · When forecast errors cancel out

[Italiano](README.md) · **English** · [Dashboard EN](https://salvatore-megna.github.io/Salvatore-Megna/Insurance/en/index.html) · [Dashboard IT](https://salvatore-megna.github.io/Salvatore-Megna/Insurance/it/index.html) · [Methods and code](TECHNICAL.md)

For a French motor liability portfolio, Gradient Boosting overestimated total claims costs by just **0.20%**. Yet across 12 groups defined by driver age and bonus–malus class, absolute errors added up to **31.7%** of recorded claims costs. If the mix of drivers changes at renewal, the net error can change sign even when each group’s error per policy-year stays the same.

I chose this example **after reviewing the results**. Of 50 overlapping test sets drawn from the same 544,206 freMTPL2 policies, Test 11 had the smallest absolute percentage error for globally calibrated Gradient Boosting. The median was **13.39%**.

[![In Test 11, ten groups account for €1,575,266 in overestimates and two for €1,555,793 in underestimates. The net overestimate is €19,473. Open the portfolio.](assets/preview-en.svg)](https://salvatore-megna.github.io/Salvatore-Megna/Insurance/en/index.html)

*The bars compare total overestimates and underestimates on the same scale. To explore the data offline, extract the folder and open either dashboard in a browser.*

## Is it worth replacing Gradient Boosting?

I would **retain Gradient Boosting as the benchmark** for this portfolio. I compared claim frequency models using a common estimate of claim severity and the same global calibration method. CatBoost and the Explainable Boosting Machine (EBM) both reduce mean Tweedie deviance relative to Poisson regression with linear splines. Their advantage over Gradient Boosting is less certain.

Compared with Gradient Boosting, EBM reduces policy-level deviance in **41 of 50 tests**. In only **13 of those 41** do both the absolute net error and the sum of absolute group errors also fall. The mean reduction in deviance is 0.43%. The 95% confidence interval, adjusted for overlapping samples, runs from −0.22% to +1.08%. These counts describe the observed splits. They do not estimate the probability of success on a new portfolio.

## How much does the renewal mix matter?

An insurer may know total exposure at renewal before the breakdown by age becomes available. In **Renewals**, each group’s exposure can vary by up to 10% in either direction. Total policy-years and each group’s error per policy-year stay fixed. The bounds show which net errors are consistent with those assumptions.

For globally calibrated Gradient Boosting, total exposure alone determines the sign of the error in 46 of 50 tests. The age breakdown resolves three of the four remaining cases. In [Test 1](https://salvatore-megna.github.io/Salvatore-Megna/Insurance/en/index.html#renewals-test=1), only an underestimate is possible once exposure by age band is known. In [Test 11](https://salvatore-megna.github.io/Salvatore-Megna/Insurance/en/index.html#renewals-test=11), the net error can still range from **−€131,927 to +€170,873**.

These errors do not measure losses or savings. Before changing the tariff, I would check whether group errors persist across several policy years at comparable stages of claims development. Assessing the benefit of switching models would require comparing the average margin per renewal offer, including offers that customers decline, and accounting for premiums, claims, expenses and reinsurance.

## Verify the results

Run these commands from the project root using Python 3.10 or later. No additional packages are needed. The first command reproduces the model comparisons, the median error and the number of tests in which the sign of the error can be determined. The second checks both charts against the [Test 11 totals](data/examples.csv).

```sh
python -m src.mtpl
python tools/figure.py --check
```

The [technical guide](TECHNICAL.md) distinguishes verification of the aggregates from fitting models on policy records. This release covers the French portfolio. In some groups, very few policies account for all recorded costs. The data are therefore limited to portfolio summaries. The guide explains which results can be checked with those summaries.

**Salvatore Megna** · [Sources, contributions and third-party software](NOTICE.md)
