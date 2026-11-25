# EXPLORATORY, NOT PRE-REGISTERED follow-up checks

Requested after the final verdicts; they do not change any pre-registered verdict.

## A. H3 regions per replicate (uniform-cp, E2, p <= 1%)

vacuous: CP cannot fail; theorem: failures only at K = 0, covered by the corollary (docs/math.md §10); conjecture: k* >= 1.

| family              |      p |   n | region             |   replicates |   coverage |   failure |   mean_theorem_bound |
|:--------------------|-------:|----:|:-------------------|-------------:|-----------:|----------:|---------------------:|
| base                | 0.0050 |  25 | vacuous            |         9000 |     1.0000 |    0.0000 |             nan      |
| base                | 0.0050 |  50 | vacuous            |         9000 |     1.0000 |    0.0000 |             nan      |
| base                | 0.0050 | 100 | vacuous            |         9000 |     1.0000 |    0.0000 |             nan      |
| base                | 0.0050 | 200 | theorem (k*=0)     |           14 |     1.0000 |    0.0000 |               0.0364 |
| base                | 0.0050 | 200 | vacuous            |         8986 |     1.0000 |    0.0000 |             nan      |
| base                | 0.0050 | 400 | conjecture (k*>=1) |           71 |     0.9859 |    0.0141 |             nan      |
| base                | 0.0050 | 400 | theorem (k*=0)     |          725 |     0.9738 |    0.0262 |               0.0309 |
| base                | 0.0050 | 400 | vacuous            |         8204 |     1.0000 |    0.0000 |             nan      |
| base                | 0.0100 |  25 | vacuous            |         9000 |     1.0000 |    0.0000 |             nan      |
| base                | 0.0100 |  50 | vacuous            |         9000 |     1.0000 |    0.0000 |             nan      |
| base                | 0.0100 | 100 | theorem (k*=0)     |            1 |     1.0000 |    0.0000 |               0.0354 |
| base                | 0.0100 | 100 | vacuous            |         8999 |     1.0000 |    0.0000 |             nan      |
| base                | 0.0100 | 200 | conjecture (k*>=1) |            9 |     1.0000 |    0.0000 |             nan      |
| base                | 0.0100 | 200 | theorem (k*=0)     |          470 |     0.9681 |    0.0319 |               0.0336 |
| base                | 0.0100 | 200 | vacuous            |         8521 |     1.0000 |    0.0000 |             nan      |
| base                | 0.0100 | 400 | conjecture (k*>=1) |         1533 |     0.9700 |    0.0300 |             nan      |
| base                | 0.0100 | 400 | theorem (k*=0)     |         6149 |     0.9831 |    0.0169 |               0.0211 |
| base                | 0.0100 | 400 | vacuous            |         1318 |     1.0000 |    0.0000 |             nan      |
| conditional         | 0.0036 |  25 | vacuous            |         1000 |     1.0000 |    0.0000 |             nan      |
| conditional         | 0.0036 |  50 | vacuous            |         1000 |     1.0000 |    0.0000 |             nan      |
| conditional         | 0.0036 | 100 | vacuous            |         1000 |     1.0000 |    0.0000 |             nan      |
| conditional         | 0.0036 | 200 | vacuous            |         1000 |     1.0000 |    0.0000 |             nan      |
| conditional         | 0.0036 | 400 | vacuous            |         1000 |     1.0000 |    0.0000 |             nan      |
| conditional         | 0.0058 |  25 | vacuous            |         1000 |     1.0000 |    0.0000 |             nan      |
| conditional         | 0.0058 |  50 | vacuous            |         1000 |     1.0000 |    0.0000 |             nan      |
| conditional         | 0.0058 | 100 | vacuous            |         1000 |     1.0000 |    0.0000 |             nan      |
| conditional         | 0.0058 | 200 | vacuous            |         1000 |     1.0000 |    0.0000 |             nan      |
| conditional         | 0.0058 | 400 | vacuous            |         1000 |     1.0000 |    0.0000 |             nan      |
| conditional         | 0.0100 |  25 | vacuous            |         1000 |     1.0000 |    0.0000 |             nan      |
| conditional         | 0.0100 |  50 | vacuous            |         1000 |     1.0000 |    0.0000 |             nan      |
| conditional         | 0.0100 | 100 | vacuous            |         1000 |     1.0000 |    0.0000 |             nan      |
| conditional         | 0.0100 | 200 | vacuous            |         1000 |     1.0000 |    0.0000 |             nan      |
| conditional         | 0.0100 | 400 | theorem (k*=0)     |         1000 |     0.9780 |    0.0220 |               0.0180 |
| conditional         | 0.0104 |  25 | vacuous            |         1000 |     1.0000 |    0.0000 |             nan      |
| conditional         | 0.0104 |  50 | vacuous            |         1000 |     1.0000 |    0.0000 |             nan      |
| conditional         | 0.0104 | 100 | vacuous            |         1000 |     1.0000 |    0.0000 |             nan      |
| conditional         | 0.0104 | 200 | vacuous            |         1000 |     1.0000 |    0.0000 |             nan      |
| conditional         | 0.0104 | 400 | theorem (k*=0)     |         1000 |     0.9950 |    0.0050 |               0.0152 |
| informative-bands   | 0.0100 |  25 | vacuous            |         1000 |     1.0000 |    0.0000 |             nan      |
| informative-bands   | 0.0100 |  50 | vacuous            |         1000 |     1.0000 |    0.0000 |             nan      |
| informative-bands   | 0.0100 | 100 | vacuous            |         1000 |     1.0000 |    0.0000 |             nan      |
| informative-bands   | 0.0100 | 200 | theorem (k*=0)     |           26 |     0.9615 |    0.0385 |               0.0399 |
| informative-bands   | 0.0100 | 200 | vacuous            |          974 |     1.0000 |    0.0000 |             nan      |
| informative-bands   | 0.0100 | 400 | conjecture (k*>=1) |          217 |     0.9631 |    0.0369 |             nan      |
| informative-bands   | 0.0100 | 400 | theorem (k*=0)     |          659 |     0.9712 |    0.0288 |               0.0237 |
| informative-bands   | 0.0100 | 400 | vacuous            |          124 |     1.0000 |    0.0000 |             nan      |
| informative-refusal | 0.0050 |  25 | vacuous            |         9000 |     1.0000 |    0.0000 |             nan      |
| informative-refusal | 0.0050 |  50 | vacuous            |         9000 |     1.0000 |    0.0000 |             nan      |
| informative-refusal | 0.0050 | 100 | vacuous            |         9000 |     1.0000 |    0.0000 |             nan      |
| informative-refusal | 0.0050 | 200 | theorem (k*=0)     |           13 |     0.9231 |    0.0769 |               0.0397 |
| informative-refusal | 0.0050 | 200 | vacuous            |         8987 |     1.0000 |    0.0000 |             nan      |
| informative-refusal | 0.0050 | 400 | conjecture (k*>=1) |           80 |     0.9250 |    0.0750 |             nan      |
| informative-refusal | 0.0050 | 400 | theorem (k*=0)     |          765 |     0.9765 |    0.0235 |               0.0314 |
| informative-refusal | 0.0050 | 400 | vacuous            |         8155 |     1.0000 |    0.0000 |             nan      |
| informative-refusal | 0.0100 |  25 | vacuous            |         9000 |     1.0000 |    0.0000 |             nan      |
| informative-refusal | 0.0100 |  50 | vacuous            |         9000 |     1.0000 |    0.0000 |             nan      |
| informative-refusal | 0.0100 | 100 | theorem (k*=0)     |            2 |     1.0000 |    0.0000 |               0.0461 |
| informative-refusal | 0.0100 | 100 | vacuous            |         8998 |     1.0000 |    0.0000 |             nan      |
| informative-refusal | 0.0100 | 200 | conjecture (k*>=1) |            6 |     1.0000 |    0.0000 |             nan      |
| informative-refusal | 0.0100 | 200 | theorem (k*=0)     |          482 |     0.9751 |    0.0249 |               0.0343 |
| informative-refusal | 0.0100 | 200 | vacuous            |         8512 |     1.0000 |    0.0000 |             nan      |
| informative-refusal | 0.0100 | 400 | conjecture (k*>=1) |         1592 |     0.9717 |    0.0283 |             nan      |
| informative-refusal | 0.0100 | 400 | theorem (k*=0)     |         6172 |     0.9830 |    0.0170 |               0.0211 |
| informative-refusal | 0.0100 | 400 | vacuous            |         1236 |     1.0000 |    0.0000 |             nan      |
| judge-seed          | 0.0050 |  25 | vacuous            |         9000 |     1.0000 |    0.0000 |             nan      |
| judge-seed          | 0.0050 |  50 | vacuous            |         9000 |     1.0000 |    0.0000 |             nan      |
| judge-seed          | 0.0050 | 100 | vacuous            |         9000 |     1.0000 |    0.0000 |             nan      |
| judge-seed          | 0.0050 | 200 | theorem (k*=0)     |            9 |     1.0000 |    0.0000 |               0.0351 |
| judge-seed          | 0.0050 | 200 | vacuous            |         8991 |     1.0000 |    0.0000 |             nan      |
| judge-seed          | 0.0050 | 400 | conjecture (k*>=1) |           96 |     0.9896 |    0.0104 |             nan      |
| judge-seed          | 0.0050 | 400 | theorem (k*=0)     |          760 |     0.9750 |    0.0250 |               0.0307 |
| judge-seed          | 0.0050 | 400 | vacuous            |         8144 |     1.0000 |    0.0000 |             nan      |
| judge-seed          | 0.0100 |  25 | vacuous            |         9000 |     1.0000 |    0.0000 |             nan      |
| judge-seed          | 0.0100 |  50 | vacuous            |         9000 |     1.0000 |    0.0000 |             nan      |
| judge-seed          | 0.0100 | 100 | theorem (k*=0)     |            2 |     1.0000 |    0.0000 |               0.0384 |
| judge-seed          | 0.0100 | 100 | vacuous            |         8998 |     1.0000 |    0.0000 |             nan      |
| judge-seed          | 0.0100 | 200 | conjecture (k*>=1) |           16 |     1.0000 |    0.0000 |             nan      |
| judge-seed          | 0.0100 | 200 | theorem (k*=0)     |          467 |     0.9807 |    0.0193 |               0.0339 |
| judge-seed          | 0.0100 | 200 | vacuous            |         8517 |     1.0000 |    0.0000 |             nan      |
| judge-seed          | 0.0100 | 400 | conjecture (k*>=1) |         1528 |     0.9771 |    0.0229 |             nan      |
| judge-seed          | 0.0100 | 400 | theorem (k*=0)     |         6108 |     0.9805 |    0.0195 |               0.0209 |
| judge-seed          | 0.0100 | 400 | vacuous            |         1364 |     1.0000 |    0.0000 |             nan      |

Pooled over families (mean_theorem_bound: mean of (1 - p̄)^n, theorem region):

| region             |   replicates |   coverage |   observed_failure |   mean_theorem_bound |
|:-------------------|-------------:|-----------:|-------------------:|---------------------:|
| conjecture (k*>=1) |    5148.0000 |     0.9724 |             0.0276 |             nan      |
| theorem (k*=0)     |   24824.0000 |     0.9811 |             0.0189 |               0.0224 |
| vacuous            |  265028.0000 |     1.0000 |             0.0000 |             nan      |

## B. neyman / ht-bonferroni-jeffreys: decisive stratum in the failing replicates

Level-2 re-run data (R = 4000). Window: U_Jeffreys < K_h <= U_exact at the same alpha' (the exact bound would have covered that stratum). Zero-event thresholds on n_h p_h (Jeffreys chi2_1(1-a')/2, CP ln(1/a')):

|   alpha_h |   jeffreys_np |   cp_np |   max_fail_prob |
|----------:|--------------:|--------:|----------------:|
|     0.050 |         1.921 |   2.996 |           0.147 |
|     0.025 |         2.512 |   3.689 |           0.081 |
|     0.017 |         2.866 |   4.094 |           0.057 |
|     0.013 |         3.119 |   4.382 |           0.044 |

Exact window with the FPC (n_eff corrects the variance, not the zero-event tail: P(x_h = 0) = C(N_h - M, n_h)/C(N_h, n_h) > exp(-n_eff pi)):

|     N_h |     n_h |   alpha_h |   M_min |   M_max |   lower_edge_neff_pi |   upper_edge_neff_pi |   max_failure |
|--------:|--------:|----------:|--------:|--------:|---------------------:|---------------------:|--------------:|
| 825.000 |  50.000 |     0.050 |  30.000 |  46.000 |                1.878 |                2.964 |         0.148 |
| 825.000 | 200.000 |     0.050 |   6.000 |  10.000 |                1.912 |                3.196 |         0.188 |
| 825.000 | 350.000 |     0.050 |   3.000 |   5.000 |                1.917 |                3.680 |         0.190 |
| 825.000 |  50.000 |     0.013 |  47.000 |  67.000 |                3.016 |                4.317 |         0.048 |
| 825.000 | 200.000 |     0.013 |  10.000 |  15.000 |                3.098 |                4.794 |         0.061 |
| 825.000 | 350.000 |     0.013 |   5.000 |   7.000 |                3.110 |                5.152 |         0.063 |

| cell                                |    R |   failures |   decisive_stratum |   share_decisive_mode |     N_h |     n_h |   alpha_h |   share_x_h_0 |   x_h_median |   n_h_p_h_median |   n_eff_p_h_median |   n_h_p_h_q10 |   n_h_p_h_q90 |   share_in_window |
|:------------------------------------|-----:|-----------:|-------------------:|----------------------:|--------:|--------:|----------:|--------------:|-------------:|-----------------:|-------------------:|--------------:|--------------:|------------------:|
| base_p0.05_se0.7_sp0.95_rho0.1_n200 | 4000 |        245 |                  1 |                 1.000 | 783.000 | 118.000 |     0.050 |         0.992 |        0.000 |            1.912 |              2.253 |         1.688 |         2.494 |             0.963 |
| base_p0.05_se0.7_sp0.95_rho0.1_n400 | 4000 |        250 |                  1 |                 1.000 | 781.000 | 316.000 |     0.050 |         0.100 |        2.000 |            4.901 |              8.273 |         3.186 |         7.499 |             0.568 |
| base_p0.05_se0.7_sp0.95_rho0_n200   | 4000 |        278 |                  1 |                 1.000 | 781.000 | 116.000 |     0.050 |         0.996 |        0.000 |            1.973 |              2.314 |         1.682 |         2.545 |             0.946 |
| base_p0.05_se0.9_sp0.98_rho0.1_n400 | 4000 |        375 |                  1 |                 1.000 | 795.000 | 330.000 |     0.050 |         0.901 |        0.000 |            1.649 |              2.801 |         1.232 |         2.947 |             0.939 |
| base_p0.05_se0.9_sp0.98_rho0.3_n400 | 4000 |        316 |                  1 |                 1.000 | 796.000 | 331.000 |     0.050 |         0.940 |        0.000 |            1.294 |              2.271 |         1.234 |         2.669 |             0.899 |
| base_p0.05_se0.9_sp0.98_rho0_n400   | 4000 |        347 |                  1 |                 1.000 | 796.000 | 331.000 |     0.050 |         0.919 |        0.000 |            1.640 |              2.775 |         1.233 |         2.906 |             0.911 |
| base_p0.2_se0.97_sp0.995_rho0_n400  | 4000 |        271 |                  1 |                 1.000 | 685.000 | 220.000 |     0.050 |         0.967 |        0.000 |            1.611 |              2.373 |         1.316 |         2.350 |             0.948 |
| base_p0.2_se0.9_sp0.98_rho0.1_n400  | 4000 |        242 |                  1 |                 1.000 | 684.000 | 219.000 |     0.050 |         0.087 |        2.000 |            5.177 |              7.537 |         3.555 |         6.908 |             0.583 |

## C. p = 20%, rho = 0.1: best stratified option vs uniform-hypergeom (paired)

|   sens |   spec |   n | comparison              | option                          |   E_U_uniform |   E_U_option |   paired_diff_points |   mcse_points |        z |
|-------:|-------:|----:|:------------------------|:--------------------------------|--------------:|-------------:|---------------------:|--------------:|---------:|
|  0.900 |  0.980 |  25 | best of 12              | min-upper/ht-uits               |         0.372 |        0.382 |               -0.958 |         0.317 |   -3.022 |
|  0.900 |  0.980 |  25 | neyman/bonferroni-exact | neyman/ht-bonferroni-exact      |         0.372 |        0.985 |              -61.269 |         0.292 | -209.496 |
|  0.900 |  0.980 |  50 | best of 12              | min-upper/ht-uits               |         0.311 |        0.316 |               -0.485 |         0.221 |   -2.198 |
|  0.900 |  0.980 |  50 | neyman/bonferroni-exact | neyman/ht-bonferroni-exact      |         0.311 |        0.980 |              -66.861 |         0.201 | -331.969 |
|  0.900 |  0.980 | 100 | best of 12              | uits-greedy/ht-bonferroni-exact |         0.272 |        0.269 |                0.247 |         0.148 |    1.672 |
|  0.900 |  0.980 | 100 | neyman/bonferroni-exact | neyman/ht-bonferroni-exact      |         0.272 |        0.972 |              -70.000 |         0.142 | -492.816 |
|  0.900 |  0.980 | 200 | best of 12              | uits-greedy/ht-bonferroni-exact |         0.245 |        0.242 |                0.277 |         0.093 |    2.973 |
|  0.900 |  0.980 | 200 | neyman/bonferroni-exact | neyman/ht-bonferroni-exact      |         0.245 |        0.403 |              -15.792 |         0.621 |  -25.422 |
|  0.900 |  0.980 | 400 | best of 12              | neyman/ht-bonferroni-exact      |         0.226 |        0.215 |                1.042 |         0.055 |   19.056 |
|  0.900 |  0.980 | 400 | neyman/bonferroni-exact | neyman/ht-bonferroni-exact      |         0.226 |        0.215 |                1.042 |         0.055 |   19.056 |
|  0.700 |  0.950 |  25 | best of 12              | min-upper/ht-uits               |         0.373 |        0.422 |               -4.892 |         0.361 |  -13.568 |
|  0.700 |  0.950 |  25 | neyman/bonferroni-exact | neyman/ht-bonferroni-exact      |         0.373 |        0.977 |              -60.395 |         0.293 | -206.383 |
|  0.700 |  0.950 |  50 | best of 12              | min-upper/ht-uits               |         0.312 |        0.357 |               -4.453 |         0.271 |  -16.401 |
|  0.700 |  0.950 |  50 | neyman/bonferroni-exact | neyman/ht-bonferroni-exact      |         0.312 |        0.967 |              -65.505 |         0.202 | -323.969 |
|  0.700 |  0.950 | 100 | best of 12              | uits-greedy/ht-bonferroni-exact |         0.270 |        0.310 |               -3.915 |         0.206 |  -19.018 |
|  0.700 |  0.950 | 100 | neyman/bonferroni-exact | neyman/ht-bonferroni-exact      |         0.270 |        0.954 |              -68.405 |         0.136 | -503.428 |
|  0.700 |  0.950 | 200 | best of 12              | min-upper/ht-fisher             |         0.246 |        0.264 |               -1.850 |         0.113 |  -16.337 |
|  0.700 |  0.950 | 200 | neyman/bonferroni-exact | neyman/ht-bonferroni-exact      |         0.246 |        0.311 |               -6.544 |         0.281 |  -23.272 |
|  0.700 |  0.950 | 400 | best of 12              | neyman/ht-bonferroni-exact      |         0.225 |        0.221 |                0.388 |         0.064 |    6.089 |
|  0.700 |  0.950 | 400 | neyman/bonferroni-exact | neyman/ht-bonferroni-exact      |         0.225 |        0.221 |                0.388 |         0.064 |    6.089 |
|  0.970 |  0.995 |  25 | best of 12              | min-upper/ht-uits               |         0.371 |        0.363 |                0.769 |         0.292 |    2.635 |
|  0.970 |  0.995 |  25 | neyman/bonferroni-exact | neyman/ht-bonferroni-exact      |         0.371 |        0.987 |              -61.569 |         0.288 | -213.766 |
|  0.970 |  0.995 |  50 | best of 12              | min-upper/ht-uits               |         0.313 |        0.302 |                1.081 |         0.203 |    5.329 |
|  0.970 |  0.995 |  50 | neyman/bonferroni-exact | neyman/ht-bonferroni-exact      |         0.313 |        0.984 |              -67.087 |         0.204 | -329.378 |
|  0.970 |  0.995 | 100 | best of 12              | uits-greedy/ht-bonferroni-exact |         0.271 |        0.248 |                2.349 |         0.134 |   17.552 |
|  0.970 |  0.995 | 100 | neyman/bonferroni-exact | neyman/ht-bonferroni-exact      |         0.271 |        0.979 |              -70.752 |         0.138 | -511.747 |
|  0.970 |  0.995 | 200 | best of 12              | uits-greedy/ht-bonferroni-exact |         0.245 |        0.224 |                2.116 |         0.088 |   24.165 |
|  0.970 |  0.995 | 200 | neyman/bonferroni-exact | neyman/ht-bonferroni-exact      |         0.245 |        0.420 |              -17.520 |         0.707 |  -24.763 |
|  0.970 |  0.995 | 400 | best of 12              | neyman/ht-bonferroni-exact      |         0.227 |        0.212 |                1.487 |         0.052 |   28.692 |
|  0.970 |  0.995 | 400 | neyman/bonferroni-exact | neyman/ht-bonferroni-exact      |         0.227 |        0.212 |                1.487 |         0.052 |   28.692 |

## D. Neyman at n >= 200, main panel (p = 1%, 0.90/0.98, rho = 0.1)

|        n |    W_1 |   n_1_mean |   transcripts_outside_band_1 |     n_c |   approx |   observed_E_U |
|---------:|-------:|-----------:|-----------------------------:|--------:|---------:|---------------:|
| 100.0000 | 0.9549 |    60.9767 |                      39.0233 | 39.0000 |   0.0548 |         0.0544 |
| 200.0000 | 0.9544 |   160.5500 |                      39.4500 | 39.0000 |   0.0266 |         0.0261 |
| 400.0000 | 0.9551 |   361.1767 |                      38.8233 | 39.0000 |   0.0169 |         0.0160 |

## F. PPI++ / cluster-PPI++, base cells with n p <= 4

| method        |     p |   n |   n_p |   p_no_positive |   cells |   failed |   coverage_min |   coverage_max |
|:--------------|------:|----:|------:|----------------:|--------:|---------:|---------------:|---------------:|
| cluster-ppi++ | 0.005 |  25 | 0.125 |           0.882 |       9 |        9 |          0.135 |          0.595 |
| cluster-ppi++ | 0.005 |  50 | 0.250 |           0.778 |       9 |        9 |          0.198 |          0.384 |
| cluster-ppi++ | 0.005 | 100 | 0.500 |           0.606 |       9 |        9 |          0.367 |          0.422 |
| cluster-ppi++ | 0.005 | 200 | 1.000 |           0.367 |       9 |        9 |          0.545 |          0.633 |
| cluster-ppi++ | 0.005 | 400 | 2.000 |           0.135 |       9 |        9 |          0.737 |          0.869 |
| cluster-ppi++ | 0.010 |  25 | 0.250 |           0.778 |       9 |        9 |          0.194 |          0.504 |
| cluster-ppi++ | 0.010 |  50 | 0.500 |           0.605 |       9 |        9 |          0.365 |          0.453 |
| cluster-ppi++ | 0.010 | 100 | 1.000 |           0.366 |       9 |        9 |          0.578 |          0.638 |
| cluster-ppi++ | 0.010 | 200 | 2.000 |           0.134 |       9 |        9 |          0.786 |          0.879 |
| cluster-ppi++ | 0.010 | 400 | 4.000 |           0.018 |       9 |        9 |          0.791 |          0.899 |
| cluster-ppi++ | 0.050 |  25 | 1.250 |           0.277 |       9 |        9 |          0.635 |          0.731 |
| cluster-ppi++ | 0.050 |  50 | 2.500 |           0.077 |       9 |        9 |          0.816 |          0.874 |
| ppi++         | 0.005 |  25 | 0.125 |           0.882 |       9 |        9 |          0.106 |          0.121 |
| ppi++         | 0.005 |  50 | 0.250 |           0.778 |       9 |        9 |          0.200 |          0.233 |
| ppi++         | 0.005 | 100 | 0.500 |           0.606 |       9 |        9 |          0.355 |          0.409 |
| ppi++         | 0.005 | 200 | 1.000 |           0.367 |       9 |        9 |          0.543 |          0.632 |
| ppi++         | 0.005 | 400 | 2.000 |           0.135 |       9 |        9 |          0.727 |          0.870 |
| ppi++         | 0.010 |  25 | 0.250 |           0.778 |       9 |        9 |          0.192 |          0.229 |
| ppi++         | 0.010 |  50 | 0.500 |           0.605 |       9 |        9 |          0.368 |          0.398 |
| ppi++         | 0.010 | 100 | 1.000 |           0.366 |       9 |        9 |          0.581 |          0.635 |
| ppi++         | 0.010 | 200 | 2.000 |           0.134 |       9 |        9 |          0.782 |          0.876 |
| ppi++         | 0.010 | 400 | 4.000 |           0.018 |       9 |        9 |          0.846 |          0.907 |
| ppi++         | 0.050 |  25 | 1.250 |           0.277 |       9 |        9 |          0.657 |          0.719 |
| ppi++         | 0.050 |  50 | 2.500 |           0.077 |       9 |        9 |          0.806 |          0.856 |

## E. Crossing n, rho = 0.1: best of 12 stratified options vs fixed neyman/bonferroni

Empty interpolated value with first n = 25: stratified already better at n = 25.

|     p |   sens |   spec |   rho |   crossing_n_interpolated_best_of_12 |   first_n_stratified_better_best_of_12 |   crossing_n_interpolated_neyman_bonferroni |   first_n_stratified_better_neyman_bonferroni |
|------:|-------:|-------:|------:|-------------------------------------:|---------------------------------------:|--------------------------------------------:|----------------------------------------------:|
| 0.005 |   0.7  |  0.95  |   0.1 |                                  353 |                                    400 |                                         353 |                                           400 |
| 0.005 |   0.9  |  0.98  |   0.1 |                                  212 |                                    400 |                                         212 |                                           400 |
| 0.005 |   0.97 |  0.995 |   0.1 |                                  171 |                                    200 |                                         171 |                                           200 |
| 0.01  |   0.7  |  0.95  |   0.1 |                                  312 |                                    400 |                                         312 |                                           400 |
| 0.01  |   0.9  |  0.98  |   0.1 |                                  192 |                                    200 |                                         192 |                                           200 |
| 0.01  |   0.97 |  0.995 |   0.1 |                                  157 |                                    200 |                                         157 |                                           200 |
| 0.05  |   0.7  |  0.95  |   0.1 |                                  199 |                                    200 |                                         200 |                                           200 |
| 0.05  |   0.9  |  0.98  |   0.1 |                                  176 |                                    200 |                                         187 |                                           200 |
| 0.05  |   0.97 |  0.995 |   0.1 |                                  134 |                                    200 |                                         169 |                                           200 |
| 0.2   |   0.7  |  0.95  |   0.1 |                                  365 |                                    400 |                                         389 |                                           400 |
| 0.2   |   0.9  |  0.98  |   0.1 |                                   83 |                                    100 |                                         388 |                                           400 |
| 0.2   |   0.97 |  0.995 |   0.1 |                                  nan |                                     25 |                                         384 |                                           400 |
