# Real-market option quote trial — SPY and AAPL

This supplementary case study uses four **publicly documented dated historical vendor quote examples**: SPY calls/puts at strike 300 from 2019-09-10 for 2019-12-20 expiry, and AAPL calls/puts at strike 230 from 2025-03-14 for 2025-04-17 expiry. Underlying price, bid, ask and vendor IV are factual values transcribed from the vendor's publicly displayed dataset-format examples. They have not been independently exchange-certified; these are neither a full licensed options-chain dataset nor live quotes.

## Input sourcing and conventions
- [SPY public quote examples](https://historicaloptiondata.com/data-structure/): spot 298.09, call bid/ask 7.96/8.06, put 10.45/10.49.
- [AAPL public quote examples](https://historicaloptiondata.com/data-structure-greeks/): spot 213.49, call bid/ask 1.88/1.93, put 17.70/18.00.
- [FRED DGS3MO](https://fred.stlouisfed.org/data/DGS3MO): 1.95% three-month Treasury constant-maturity rate on 2019-09-10. It is used as a short-dated continuous-rate proxy, not a directly observed zero rate.
- [U.S. Treasury March 2025 curve](https://home.treasury.gov/resource-center/data-chart-center/interest-rates/TextView?field_tdr_date_value=202503&type=daily_treasury_yield_curve): 4.37% one-month par yield on 2025-03-14.
- [SPY distributions](https://chartexchange.com/symbol/nyse-spy/historical/dividends/): trailing four distributions known at quote time (September and December 2018, March and June 2019), summed and divided by quote spot as a continuous dividend yield approximation. Future realized dividends are not used in the model.
- [Apple dividend history](https://investor.apple.com/dividend-history/): regular cash dividend dates in February and May 2025 outside the March–April trial window; zero dividend rate assumed over that short interval.

All input values and source URLs are included in market_data/option_quote_examples.json. ACT/365 calendar-day time-to-expiry is computed from stored dates. Market price reference is bid/ask midpoint rather than the possibly stale last execution.

## Reproduce

Run `node market_trial.js` (or `npm run market`). An optional JSON path can substitute a new set of dated quotes following the same schema. The script compares BSM and a 1,000-step American tree **at vendor-reported IV**, recovers European midpoint implied volatility, compares it with reported IV, and performs a paired call-to-put cross-check using one calibrated volatility. Because this vendor IV may itself be sourced from option prices, that comparison tests model/convention consistency—not independent prediction. The American approximation matters for stock/ETF options, although discrete dividends and exercise conventions are simplified.

## Outputs and interpretation

| Contract | Quote midpoint | BSM at vendor IV | American tree at vendor IV | Recovered European IV | Vendor IV |
|---|---:|---:|---:|---:|---:|
| SPY 2019 call | 8.010 | 8.1387 | 8.1424 | 14.2231% | 14.43% |
| SPY 2019 put | 10.470 | 10.4038 | 10.4203 | 15.2964% | 15.19% |
| AAPL 2025 call | 1.905 | 2.0036 | 2.0038 | 26.5597% | 27.09% |
| AAPL 2025 put | 17.850 | 17.7401 | 17.9719 | 28.5107% | 27.94% |

Mean absolute error to displayed midpoints is **0.10084** per underlying unit for BSM and **0.10068** for the American tree. Only AAPL put lies inside the bid–ask spread under either model using the reported IV. Differences are retained instead of forced to zero and may reflect rate, dividend, exercise and quote-timing assumptions or differences in provider conventions.

For the matched pairs, calibrating volatility on the call alone yields a BSM put price of 9.8024 for SPY versus 10.470 observed midpoint, and 17.4806 for AAPL versus 17.850 observed midpoint. Both fall outside the put spread. The European parity residuals are approximately −0.668 and −0.369, respectively. These are American-style stock/ETF option examples and the continuous dividend approximation can be imperfect, so the residual is a diagnostic rather than a claim of exploitable arbitrage.

The midpoint-fitted volatility is used only for the subsequent hypothetical per-contract shocks. Repricing a quote using its own inferred volatility is calibration, not evidence of forecast accuracy.

## Scope

A small public example is enough for a transparent initial trial; it is not sufficient for production or trading-performance validation. Dated independent observations, a full licensed option chain, forward/dividend curves, appropriate American/discrete-dividend models, and out-of-sample risk analysis would be needed for a larger empirical study. No raw licensed database or bulk quote chain is included. Only the four publicly displayed examples needed for this case study were transcribed and attributed. The original synthetic portfolio and analytic test suite remain as controlled reproducibility assets.
