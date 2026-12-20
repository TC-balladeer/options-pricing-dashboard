# Options Pricing & Risk Dashboard
**Taha Chouk | Quantitative Finance Lab — Project 02**

A standalone, reproducible options analytics project for European valuation, American exercise comparison, implied-volatility inversion and a signed option book's risk exposures. It replaces the prior simplified call-only demonstration with a complete numerical workflow for a controlled hypothetical experiment.

## Run now
- Extract the project and open **index.html** in any modern browser. It works offline and needs no account, server or market-data API. Reprice the selected contract, solve the implied volatility from an entered European price, compare BSM and binomial models, enter shocks and edit example portfolio quantities.
- Optional CLI with Node.js 22+ (no npm dependencies):
  - `npm test` or `node tests.js`: execute 22 checks.
  - `npm run analyze` or `node run.js`: regenerate all CSV/JSON outputs.

## Real-market trial (added)

See the separate **[SPY and AAPL real-market quote trial](MARKET_VALIDATION.md)** for four dated public vendor-format quotes from 2019 and 2025, historical Treasury rate proxies, dividend assumptions, and observed bid–ask comparisons. Run `node market_trial.js`. The trials preserve quote differences and are distinct from the original synthetic portfolio. Actual example contracts can be selected in the dashboard.

## Research question
How do spot, volatility, remaining maturity, dividend yield and discount rate affect a derivative's fair value and risk, and how accurately do local Greeks approximate exact scenario P&L? How does early exercise affect American put valuation?

## Inputs and provenance
The original controlled experiment uses illustrative contracts, volatilities, positions and scenarios. Separately, the market validation supplement uses four public dated quote examples.

Four European calls and puts share the hypothetical underlying INDEX-X at spot 100. Signed quantities are 10, −5, 8 and −3 contracts, each with a multiplier of 100. Baseline rate is 3% annually, dividend yield 1%, expiries range from 0.5 to 1 year, strikes 90–115, and volatility assumptions 23–30%. Full settings are in sample_positions.json. The nine prescribed scenarios in sample_scenarios.json include independent and joint movements in spot, volatility, rates and elapsed time. The dashboard reproduces these default inputs without external requests.

## Methodology
### Black–Scholes–Merton
For positive time T and volatility σ under continuous compounding, d1 = [ln(S/K)+(r−q+σ²/2)T]/(σ√T), d2=d1−σ√T. Here S is spot, K strike, r risk-free rate, q continuous dividend yield, N the standard normal CDF.

Call price = S exp(−qT)N(d1) − K exp(−rT)N(d2); put price = K exp(−rT)N(−d2) − S exp(−qT)N(−d1).
The engine handles expiry as intrinsic value, zero volatility as the deterministic discounted payoff, and reports Greek sensitivities as undefined at those boundaries. A standard normal approximation is used.

### Greeks and conventions
| Metric | Interpretation / output unit |
|---|---|
| Delta | ∂V/∂S, currency value change per one spot-currency unit |
| Gamma | ∂²V/∂S², change in delta per spot unit |
| Vega | ∂V/∂σ × 0.01, currency per +1 volatility percentage point |
| Theta | −∂V/∂T / 365, currency per one elapsed calendar day |
| Rho | ∂V/∂r × 0.01, currency per +100 bp rate change |

Those are analytic European sensitivities. Values are per underlying unit; they are not per listed option contract until multiplied by its multiplier. Signed portfolio aggregate = sum(quantity × multiplier × metric). Aggregate delta and gamma are meaningful only for positions sharing the same underlying and spot; the engine rejects mixed underlyings.

### Implied volatility and no-arbitrage checks
Let A=S exp(−qT), B=K exp(−rT). Discounted no-arbitrage bounds are [max(A−B,0), A] for calls and [max(B−A,0), B] for puts. Bisection in positive σ inverts a European option price strictly inside its bounds; boundary prices or unbracketed roots are rejected. The supplied sample implied volatilities are round-trip recoveries from modeled prices, not observed market volatility. The solver caps its search at 800% annual volatility.

### Cox–Ross–Rubinstein binomial tree
For each step Δt=T/n, up factor u=exp(σ√Δt), down d=1/u, risk-neutral probability p=[exp((r−q)Δt)−d]/(u−d). Backward induction discounts the expected continuation value at exp(−rΔt). European exercise uses continuation; American exercise takes max(continuation, intrinsic). A 600-step tree is used in the default report. The early exercise premium compares American and European prices **from the same tree**, avoiding confusion from small discretization differences against the analytic European price. A boundary deterministic path is used when σ=0. Invalid tree probabilities prompt reviewing assumptions or increasing steps.

### Scenario risk
The exact stress value is a fresh BSM revaluation at changed spot, volatility, risk-free rate and time (expiry floors at zero). The local European approximation is:

ΔV ≈ Δ·ΔS + ½Γ·(ΔS)² + Vega·ΔvolPoints + Rho·ΔrateBp/100 + Theta·elapsedDays.

All positions are repriced and summed using signed quantities and multipliers. Elapsed days in the approximation are capped at contract expiry. Residual = approximate P&L minus exact P&L. This is a local sensitivity approximation, not a fully hedged trading simulation. American option stresses can be evaluated through the lattice function; there is no analytic American Greek claim.

## Controlled experiment results
### Contract-level analytics (per underlying unit)
| ID | BSM European | Delta | Gamma | Vega per vol pt | CRR American |
|---|---:|---:|---:|---:|---:|
| CALL-ATM | 7.47936 | 0.55485 | 0.02222 | 0.27775 | 7.47645 |
| CALL-OTM | 2.98956 | 0.27814 | 0.01753 | 0.23665 | 2.98705 |
| PUT-OTM | 5.06226 | −0.27447 | 0.01278 | 0.28759 | 5.12190 |
| PUT-ITM | 13.78886 | −0.57830 | 0.01679 | 0.38616 | 14.21478 |

The American call values may be slightly below analytic European values because they are lattice approximations; American price is never below the corresponding European **tree** price under the same discretization. Both puts have a higher American value than their European BSM benchmark in this scenario, consistent with possible early exercise.

### Portfolio snapshot
| Metric | Value |
|---|---:|
| Signed market value | 5,897.73 |
| Delta | +369.69 |
| Gamma | +18.6441 |
| Vega / +1 volatility point | +273.66 |
| Theta / elapsed day | −20.77 |
| Rho / +100 bp | +197.77 |

Positive net delta makes small upward spot movements beneficial in this particular hypothetical book; the opposite move hurts. Positive gamma produces a local convexity effect. At unchanged other inputs, higher volatility raises the value of this positive-vega book, whereas time decay reduces it.

### Portfolio stress P&L (currency units)
| Scenario | Exact | Approximation | Residual |
|---|---:|---:|---:|
| Spot −5% | −1,597.27 | −1,615.41 | −18.13 |
| Spot +5% | +2,061.83 | +2,081.51 | +19.68 |
| Volatility +5 pts | +1,357.58 | +1,368.28 | +10.69 |
| Volatility −5 pts | −1,383.18 | −1,368.28 | +14.91 |
| Rates +100 bp | +198.98 | +197.77 | −1.21 |
| 30 days elapsed | −653.66 | −623.08 | +30.58 |
| Combined downside | −384.16 | −1,116.82 | −732.66 |
| Combined upside | +6,924.25 | +6,165.76 | −758.49 |

The combined downside applies −15% spot, +10 volatility points, −100 bp rates and ten elapsed days. Exact repricing differs materially from the local-Greek estimate, demonstrating why multi-factor stress analysis should not depend solely on linear sensitivities. Different scenarios and exposures can reverse the result; these values establish no empirical profitability or hedge efficacy.

## Validation
22 automated checks passed: a standard numerical BSM benchmark, CDF symmetry, dividend-adjusted put–call parity, discounted price bounds, expiry, zero volatility, five finite-difference Greek checks, IV inversion and bounds, CRR convergence, American early exercise, non-dividend American call parity, deterministic tree behavior, small stress approximation, expiry stress, signed portfolio reconciliation and input rejection. The dashboard's inline JavaScript syntax and default calculation/render logic were also checked under a simulated DOM. See results/TEST_RESULTS.txt. No independent live market or vendor-system comparison was performed.

## Files
- options.js: reusable valuation, implied volatility, lattice, stress and portfolio module
- index.html: offline analysis dashboard
- run.js, package.json: dependency-free batch and test commands
- sample_positions.json, sample_scenarios.json: explicit controlled assumptions
- tests.js: numerical and regression checks
- results/: contract analytics, portfolio and position Greeks, scenario results, spot/vol sensitivity grid, full JSON and test log

## Scope and limitations
Black–Scholes–Merton assumes a constant volatility, rate and dividend yield, a lognormal underlying, and frictionless continuous-market idealization. The CRR lattice discretizes time and can oscillate with steps; it does not model continuous real-world execution. No observed volatility smile/surface, term structure, stochastic volatility, barriers, exotics, discrete dividends, bid/ask, transaction costs, transaction-level lifecycle, margin, hedging operations, or cross-underlying correlation. Very extreme parameters or near-degenerate cases can cause loss of numerical precision; the normal-CDF approximation is not a tail-specialized algorithm. This is a transparent research and learning portfolio, not an actual risk system or recommendation.

## Portfolio-ready description
Implemented and tested a dependency-free derivatives valuation and risk engine with dividend-adjusted BSM, American/European CRR lattice methods, analytic European Greeks, implied-volatility inversion, signed multi-contract exposure aggregation, and exact versus approximate scenario P&L. Verified 22 analytical and numerical checks across benchmark and synthetic contracts.

