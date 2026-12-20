# Options Pricing & Risk Dashboard
**Taha Chouk | Quantitative Finance Lab - Project 02**

A **Python 3.12** derivatives analytics engine and Matplotlib risk dashboard. Prices European options via Black-Scholes-Merton, values American and European exercise using a Cox-Ross-Rubinstein binomial tree, recovers implied volatility, measures analytical Greeks, and aggregates signed book exposures and stress scenarios.

![Quoted option prices versus models](results/market_quote_chart.svg)

## Quick start

```powershell
py -3.12 -m pip install -r requirements.txt
py -3.12 run.py
py -3.12 -m unittest -v
```

On macOS/Linux use `python3` in place of `py -3.12`. The analysis loads the included JSON input datasets and generates all results and charts without external API keys.

## Historical quote trial

Four dated public vendor-format historical quote examples are included: SPY calls/puts (September 2019) and AAPL calls/puts (March 2025). They are public examples, not independently exchange-certified or a live chain. Historical Treasury rate proxies and dividend assumptions are sourced in [market_data/option_quote_examples.json](market_data/option_quote_examples.json). Read the [detailed empirical validation](MARKET_VALIDATION.md).

| Contract | Quote midpoint | BSM at vendor IV | American CRR at vendor IV |
|---|---:|---:|---:|
| SPY call | 8.010 | 8.1387 | 8.1424 |
| SPY put | 10.470 | 10.4038 | 10.4203 |
| AAPL call | 1.905 | 2.0036 | 2.0038 |
| AAPL put | 17.850 | 17.7401 | 17.9719 |

Mean absolute pricing discrepancies: **$0.100838 (BSM)** and **$0.100676 (American CRR)** per underlying unit. Prices use reported vendor IV rather than volatility fitted to the same midpoint. A separate midpoint IV calibration and paired call-to-put cross-check are included. These small-example diagnostics are not out-of-sample predictive performance.

![Portfolio stress and sensitivity dashboard](results/portfolio_dashboard.svg)

## Methodology
- BSM with continuous dividend yield, exact standard normal CDF via Python's math.erfc, and discounted no-arbitrage bounds.
- Analytic delta, gamma, vega (per volatility point), theta (per calendar day), rho (per 100 bp). Greeks are undefined at expiry or zero volatility.
- Bisection-based European implied-volatility solver with 800% search ceiling; reject prices outside strict bounds.
- NumPy-vectorized recombining CRR tree, with immediate-exercise comparison at each American node.
- Spot, volatility, rate and time stress tests. Exact repricing vs second-order spot and first-order other Greek approximations.
- Signed quantity � multiplier portfolio aggregation for one common underlying. The illustrative book and hypothetical scenarios are separate from historical quote examples.

## Use from Python

```python
from options import bsm, implied_vol, crr, stress

contract = dict(type="call", spot=100, strike=100, years=1,
                rate=.05, dividend=0, volatility=.20)
print(bsm(contract))
print(implied_vol(contract, 10.45058))
print(crr(contract, steps=1000, exercise="american"))
print(stress(contract, {"spotPct": -.05, "volPoints": 5}))
```

## Interactive desktop calculator

Launch with `py -3.12 dashboard.py` (Windows) or `python3 dashboard.py` (macOS/Linux). The native Tkinter/Matplotlib interface allows selecting example instruments, changing parameters, repricing, and visualizing sensitivities. No browser or JavaScript is needed. The numerical engine and batch figures were tested; the desktop GUI was import-checked but not interactively QA-tested.

## Repository guide

| File | Purpose |
|---|---|
| `options.py` | Core Python pricing models, IV, Greeks and risk |
| `run.py` | Reproducible sample analysis, market trial and Matplotlib visualization |
| `dashboard.py` | Native Python interactive calculator |
| `test_options.py` | 22 analytic/numerical tests and 4 dated quote checks |
| `market_data/` | Public historical quote examples with references |
| `sample_positions.json`, `sample_scenarios.json` | Illustrative option book and shocks |
| `results/` | Reproduced CSV, JSON, charts and test log |

**Validation:** all 26 tests passed on Python 3.12.10. Dependencies: NumPy and Matplotlib, pinned in requirements.txt.

## Scope
The market sample is intentionally small. Rate and continuous-dividend proxies, American exercise and quote timing may cause differences from vendor marks; the observed IV may itself be derived from market prices. There is no portfolio trading or forecast evaluation. Earlier browser/JavaScript versions remain in Git history; Python is the canonical implementation.


