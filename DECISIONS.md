# Decision log

Every choice that shapes the result, with the alternatives that were considered and the reason for the one taken. The notebooks refer to these decisions by number. Numbers follow the order in which the decisions were made, so they are grouped here by theme.

## Data

| # | Decision | Alternatives considered | Reason |
| --- | --- | --- | --- |
| 1 | The target is Swissgrid's end-user consumption ("Summe endverbrauchte Energie Regelblock Schweiz"). | Total consumption including pumping and grid losses, or the hourly vertical load. | End-user consumption measures what households and firms draw from the grid. Pumping at storage plants follows hydro trading, not behaviour. |
| 2 | The analysis is daily. | 15-minute or hourly data. | Weather data is daily, and about 4,000 days are enough for every method. The 15-minute data is still used to build the night-time series. |
| 3 | Models are trained on 2015-2021 only. | Training up to August 2022. | Energy prices were already moving in 2022. Keeping 2022 out of training also gives a free test window from January to August 2022. |
| 4 | The main analysis ends on 31 March 2026. | Using the data up to September 2026. | Swissgrid figures can be revised for about six months. Four complete winters make a clean unit. |
| 6 | Days with a clock change are scaled to a 24-hour equivalent. | Keeping raw totals, or adding an hours feature. | A single rule that is easy to explain, with a negligible effect on winter totals. |
| 7 | Where MeteoSwiss "historical" and "recent" files overlap, the historical value is kept. | Keeping the latest value. | Historical values are quality-checked. In practice the two files did not overlap. |
| 18 | The Swissgrid timestamp convention is set per file. Up to 2024 a timestamp marks the end of its quarter-hour, and from 2025 it marks the start. | One rule for every file. | The first and last rows of the files show that Swissgrid changed its convention in 2025. A single rule created a day with 97 quarter-hours on 31 December 2024 and one with 95 on 30 September 2026. |
| 19 | Holidays enter as a holiday share, the fraction of the 26 cantons with a public holiday that day. | A national 0/1 holiday flag. | Public holidays are cantonal. Good Friday has a share of 0.88 and St Stephen's Day 0.5, and a 0/1 flag would treat them like 1 August. |
| 20 | The sunshine index uses the four stations north of the Alps. | Filling Lugano's gap from the other stations. | Lugano's sunshine is missing for 285 days in 2019, and weather south of the Alps differs too much to fill it from the north. Ticino holds about 4% of the population. |
| 21 | Night consumption is the sum of the quarter-hours starting between 22:00 and 05:59 of the same calendar day, scaled to 8 hours. | A night from 22:00 to 06:00 across midnight. | This keeps each night on the same date as its weather. Solar output is zero in both windows. |

## Design of the answer

| # | Decision | Alternatives considered | Reason |
| --- | --- | --- | --- |
| 5 | The answer is given per winter (1 October to 31 March). | Days or months. | Daily errors are autocorrelated (notebook 04), so single days say little. One number per winter can be tested and is the unit energy policy uses. |
| 11 | No model uses past consumption as an input. | Autoregressive models. | A model fed yesterday's consumption would learn the saving from its own inputs after 2022 and push the gap towards zero. |
| 12 | Cross-validation uses calendar years as folds. | Random k-fold, as in Lecture 4. | Neighbouring days are almost identical, so random folds would leak information and make errors look smaller than they are on a new year. |
| 16 | The result is reported as a saving relative to pre-crisis behaviour, not as the effect of the campaign. | Causal language. | The campaign, higher prices, rooftop solar and efficiency gains all pushed consumption down at the same time, and the design cannot fully separate them. |
| 17 | The decision rule was fixed before any post-2022 number was looked at. | Deciding after seeing the results. | This protects against seeing what one hopes to see (Requirement 7.3). |

## Models

| # | Decision | Alternatives considered | Reason |
| --- | --- | --- | --- |
| 8 | The temperature index is the equal-weight average of the five stations, justified by PCA. | Population weights, or the five stations as separate inputs. | The first principal component of the raw temperatures keeps 97.5% of the variance and is the plain average (correlation 1.000). On daily anomalies a north-south second component keeps 9.6%, so it was tested as a feature in notebook 04 and did not help. Population weights would need extra data for little gain. |
| 9 | Temperature enters through heating and cooling hinges, with knots chosen by cross-validation. | Raw temperature, or a polynomial. | Heating and cooling are separate mechanisms with a comfort zone in between, as figure F2 shows. |
| 10 | The linear models use a ridge penalty. | Plain least squares. | Many inputs are correlated (lags, seasonal terms). Cross-validation chose λ = 0.1, so the penalty barely binds and the fit is close to least squares. |
| 13 | The Gaussian process models M2's errors, with M2 as its mean function. | A Gaussian process on the raw inputs. | This keeps the explainable model in front and lets the Gaussian process describe only what M2 misses. |
| 14 | Every result is computed with and without a linear trend, and both are reported. | Choosing one. | It is the most consequential assumption for a four-year extrapolation. Cross-validation cannot separate the two (RMSE 3.66 against 3.64 GWh/day). The fitted trend is -0.35 GWh/day per year and lowers the 2025 counterfactual by about 1.6%. The headline has no trend, as the grid selected, and the trend variant is reported as the cautious version. |
| 15 | The COVID lockdown enters as an indicator during training and is set to 0 in the counterfactual. | Dropping March to June 2020. | This keeps the data. Dropping the months instead is reported as a sensitivity check and changes nothing. |
| 22 | The linear models use 12 seasonal harmonics, a heating knot at 14 °C and a cooling knot at 20 °C. | 2 to 10 harmonics, or other knots. | These were chosen by year-fold cross-validation over 648 specifications. The RMSE falls from 4.77 (2 harmonics) to 3.95 GWh/day (12 harmonics), with gains below 1% per step at the top. Twelve harmonics resolve features of about a month, such as school holidays. |
| 23 | The calendar was refined after the residual check, with holidays by day type, bridge days and a Christmas break from 23 December. | Keeping the first calendar. | The first model's largest errors were Sunday holidays, bridge days and the days before Christmas. The refinement cut the RMSE from 4.38 to 3.95 GWh/day. |
| 24 | M2 gives the headline. The LSTM and the average of M2 and the LSTM are robustness checks. | A headline from the LSTM or from the average. | Without 2020 the LSTM is slightly more accurate (RMSE 2.85 against 3.02, and 2.62 for the average) and has a tighter placebo range. But it fails on the unseen lockdown, varies with the random seed and the processor, and cannot be read, and the Gaussian process band is built on M2. |
| 25 | The LSTM size is chosen without the 2020 fold. The final model has 32 units, 39 epochs and 5 seeds. | Choosing on all folds. | The 2020 fold tests an input that the post-2022 counterfactual never meets, since the final model has seen the lockdown. The number of epochs is the cross-validation median, because no year is left for early stopping. |
| 26 | The Gaussian process runs over time on M2's errors, with a kernel made of a short Matérn part, a slow RBF part and noise. | A Gaussian process over the weather inputs. | What M2 misses is autocorrelation over time (notebook 04), not weather. A kernel with one time scale only caught the 2-day memory, and the second part captures the slow drift that makes whole winters deviate. |
| 27 | The headline band is the Gaussian process's band around M2. The Gaussian process's mean correction is reported as a variant only. | Using the posterior mean and band. | The correction carries the error level of late 2021, a year of COVID recovery, into winter 2022-23 and raises that counterfactual by 1.3%, which would mechanically enlarge the saving. |

## Reading the results

| # | Decision | Alternatives considered | Reason |
| --- | --- | --- | --- |
| 28 | The monthly placebo range leaves out 2020. | Using all 84 training months. | In the 2020 fold the model never saw a lockdown, so spring 2020 (up to +8.6%) measures the COVID shock rather than normal variation. Without 2020, 95% of months lie between -2.1% and +1.6%. |
| 29 | Summer gaps are attributed to rooftop solar and are not counted as a saving. | Reporting an annual saving. | In summer the daytime gap exceeds the night gap by 2.5 to 4 points and grows every year, while in winter the two are equal. An annual figure would count solar power used on site as a saving. |
| 30 | The run on Nuvolos is the reference run, and every number in the notebooks and the paper comes from it. | Reporting the results from the author's laptop. | The teacher reproduces the project on Nuvolos. M2, the Gaussian process and every check give the same results on every machine, but the LSTM's savings are about 0.2 points lower on Nuvolos than on another processor, because the order of floating-point operations differs. Repeated runs on Nuvolos are identical. |
