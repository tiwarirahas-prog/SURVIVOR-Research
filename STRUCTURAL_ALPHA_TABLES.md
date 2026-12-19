# Structural V2 | verified performance tables

USD research sleeves. All percent gaps in this report are percentage points when subtracted. Annualization of the partial discovery window is unreliable. All other scenarios refer to the common evaluation within each candidate. Full precision paths and block tests are in reports/structural_v2.json. No promotion.

## D | 2022-01-01 through 2026-07-31

Scenario | Signal CAGR | Bills | Passive | Buy/hold | Exposure | DD | Sharpe | Round trips | Turnover ×/yr
---|---:|---:|---:|---:|---:|---:|---:|---:|---:
discovery | -4.335% | 0.043% | 0.659% | 10.542% | 3.023% | 12.284% | -0.165 | 3 | 4.518
gross | 4.502% | 4.125% | 4.547% | -0.864% | 1.014% | 4.563% | 0.109 | 7 | 1.488
15 | 4.274% | 4.125% | 4.537% | -0.929% | 1.013% | 4.604% | 0.055 | 7 | 1.486
25 | 4.122% | 4.125% | 4.531% | -0.973% | 1.013% | 4.634% | 0.019 | 7 | 1.485
30 | 4.046% | 4.125% | 4.528% | -0.994% | 1.012% | 4.649% | 0.002 | 7 | 1.484
50 | 3.745% | 4.125% | 4.515% | -1.081% | 1.011% | 4.708% | -0.069 | 7 | 1.481
delay | 5.845% | 4.125% | 4.528% | -0.994% | 1.241% | 4.807% | 0.359 | 7 | 1.511
no_yield | -0.033% | 4.125% | 4.528% | -0.994% | 1.013% | 4.682% | -0.976 | 7 | 1.484
p0_80 | 4.853% | 4.125% | 4.528% | -0.994% | 0.598% | 3.412% | 0.277 | 4 | 0.880
p0_120 | 3.004% | 4.125% | 4.528% | -0.994% | 1.175% | 8.885% | -0.220 | 8 | 1.722
p1_80 | 5.288% | 4.125% | 4.528% | -0.994% | 3.705% | 15.777% | 0.154 | 25 | 5.403
p1_120 | 3.896% | 4.125% | 4.528% | -0.994% | 0.443% | 4.903% | -0.089 | 3 | 0.645
p2_80 | 2.457% | 4.125% | 4.528% | -0.994% | 0.813% | 3.965% | -0.530 | 7 | 1.490
p2_120 | 3.475% | 4.125% | 4.528% | -0.994% | 1.214% | 4.409% | -0.121 | 7 | 1.483

30 bp risk and controls

Arm | Vol | Sharpe | Sortino | Calmar | IR | DD | Exposure | Turnover ×/yr
---|---:|---:|---:|---:|---:|---:|---:|---:
signal | 4.081% | 0.002 | 0.003 | 0.870 | -0.092 | 4.649% | 1.012% | 1.484
passive | 1.665% | 0.241 | 0.347 | 1.841 | — | 2.459% | 3.084% | 0.060
buy_hold | 55.170% | 0.185 | 0.264 | -0.014 | 0.183 | 68.918% | 100.000% | 0.436
bills | 0.081% | — | — | — | -0.241 | 0.000% | 0.000% | 0.000
zero | 0.000% | -49.677 | -17.832 | — | -2.665 | 0.000% | 0.000% | 0.000

Window at 30 bp | Signal | Bills | Passive | Buy/hold
---|---:|---:|---:|---:
2021 | -2.918% | 0.029% | 0.439% | 6.925%
2022 | 1.668% | 1.668% | -0.846% | -65.958%
2023 | 5.661% | 5.274% | 8.219% | 124.881%
2024 | 3.523% | 5.429% | 8.021% | 90.547%
2025 | 5.523% | 4.359% | 4.378% | -7.710%
2026 | 2.183% | 2.183% | 1.231% | -29.040%
validation | 7.423% | 7.030% | 7.303% | -23.446%
internal | 11.625% | 12.426% | 14.138% | 24.787%

Trade statistics at 30 bp (calendar days, net fractions).

days 5.000 · win_rate 57.143% · avg_win 3.993% · avg_loss -5.537% · pf 0.961 · expectancy -0.092% · largest3_share 99.461% · loss_streak 1.000

Tail metrics at 30 bp. worst_day -2.570%, worst_week -3.821%, worst_month -3.557%, es5 -0.207%. Underwater 291 days. Worst held gap -0.006%.

Crash-day correction from stored marks, 47 sessions. Signal / passive / bills compounded on those dates 0.393% / -9.991% / 0.393%. These are conditional diagnostics only.

Regime | Sessions | Signal | Bills | Passive
---|---:|---:|---:|---:
sideways | 375 | 4.575% | 4.575% | 2.643%
bull | 624 | 8.195% | 8.572% | 11.679%
bear | 674 | 5.980% | 5.980% | 6.842%
high_vol | 250 | 1.894% | 1.894% | 2.695%

Worst 63-session DD 4.649%. Worst rolling gap against passive -3.922%, bills -4.736%.

Failed gates — 15, 25, 30, 50, p0_120, p1_120, p2_80, p2_120, sharpe, statistics, segments, years, winners, sample.

## E | 2022-01-03 through 2026-07-31

Scenario | Signal CAGR | Bills | Passive | Buy/hold | Exposure | DD | Sharpe | Round trips | Turnover ×/yr
---|---:|---:|---:|---:|---:|---:|---:|---:|---:
discovery | -2.356% | 0.043% | 3.215% | 27.544% | 12.426% | 4.757% | -0.415 | 14 | 42.194
gross | 9.868% | 4.130% | 5.490% | 13.257% | 15.168% | 10.604% | 0.597 | 101 | 44.186
15 | 2.824% | 4.130% | 5.472% | 13.183% | 15.168% | 12.330% | -0.079 | 101 | 44.153
25 | -1.619% | 4.130% | 5.460% | 13.134% | 15.168% | 13.462% | -0.522 | 101 | 44.131
30 | -3.768% | 4.130% | 5.454% | 13.109% | 15.168% | 19.364% | -0.740 | 101 | 44.120
50 | -11.905% | 4.130% | 5.430% | 13.011% | 15.168% | 45.014% | -1.574 | 101 | 44.076
delay | 0.919% | 4.130% | 5.454% | 13.109% | 19.698% | 21.628% | -0.238 | 88 | 38.462
no_yield | -6.998% | 4.130% | 5.454% | 13.109% | 15.168% | 30.269% | -1.082 | 101 | 44.117
p0_80 | -3.471% | 4.130% | 5.454% | 13.109% | 13.250% | 18.218% | -0.743 | 85 | 37.130
p0_120 | -4.328% | 4.130% | 5.454% | 13.109% | 17.347% | 21.487% | -0.742 | 113 | 49.378
p1_80 | -4.157% | 4.130% | 5.454% | 13.109% | 14.472% | 20.841% | -0.808 | 101 | 44.129
p1_120 | -1.517% | 4.130% | 5.454% | 13.109% | 17.522% | 15.405% | -0.398 | 99 | 43.215

30 bp risk and controls

Arm | Vol | Sharpe | Sortino | Calmar | IR | DD | Exposure | Turnover ×/yr
---|---:|---:|---:|---:|---:|---:|---:|---:
signal | 10.023% | -0.740 | -1.002 | -0.195 | -0.952 | 19.364% | 15.168% | 44.120
passive | 2.862% | 0.460 | 0.653 | 1.256 | — | 4.343% | 12.393% | 0.114
buy_hold | 23.193% | 0.474 | 0.678 | 0.377 | 0.476 | 34.779% | 98.884% | 0.435
bills | 0.193% | — | — | — | -0.460 | 0.000% | 0.000% | 0.000
zero | 0.000% | -21.009 | -12.667 | — | -1.877 | 0.000% | 0.000% | 0.000

Window at 30 bp | Signal | Bills | Passive | Buy/hold
---|---:|---:|---:|---:
2021 | -1.567% | 0.029% | 2.119% | 17.492%
2022 | -10.921% | 1.656% | -3.022% | -32.933%
2023 | 2.017% | 5.253% | 10.604% | 54.360%
2024 | -0.964% | 5.461% | 7.837% | 25.306%
2025 | -5.410% | 4.359% | 6.390% | 20.464%
2026 | -1.454% | 2.183% | 3.595% | 12.394%
validation | -9.124% | 6.997% | 7.261% | 3.524%
internal | -7.684% | 12.461% | 18.853% | 69.657%

Trade statistics at 30 bp (calendar days, net fractions).

days 2.713 · win_rate 40.594% · avg_win 1.203% · avg_loss -1.349% · pf 0.609 · expectancy -0.313% · largest3_share 17.363% · loss_streak 6.000

Tail metrics at 30 bp. worst_day -4.650%, worst_week -6.949%, worst_month -8.078%, es5 -1.817%. Underwater 1659 days. Worst held gap -3.315%.

Crash-day correction from stored marks, 4 sessions. Signal / passive / bills compounded on those dates -3.788% / -2.714% / 0.032%. These are conditional diagnostics only.

Regime | Sessions | Signal | Bills | Passive
---|---:|---:|---:|---:
sideways | 528 | -3.899% | 8.483% | 12.569%
bear | 143 | 2.088% | 1.208% | 2.614%
high_vol | 159 | 0.043% | 1.352% | 2.791%
bull | 477 | -14.489% | 9.596% | 10.363%

Worst 63-session DD 10.155%. Worst rolling gap against passive -9.928%, bills -10.094%.

Failed gates — 15, 25, 30, 50, delay, p0_80, p0_120, p1_80, p1_120, sharpe, drawdown, statistics, segments, years.
