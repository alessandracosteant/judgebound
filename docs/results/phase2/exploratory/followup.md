# EXPLORATORY, NOT PRE-REGISTERED follow-up checks

Requested after the final verdicts; they do not change any pre-registered verdict.

## A. H3 regions per replicate (uniform-cp, E2, p <= 1%)

vacuous: CP cannot fail; theorem: failures only at K = 0, covered by the corollary (docs/math.md §10); conjecture: k* >= 1.

| family              |      p |   n | region             |   replicates |   coverage |
|:--------------------|-------:|----:|:-------------------|-------------:|-----------:|
| base                | 0.0050 |  25 | vacuous            |         9000 |     1.0000 |
| base                | 0.0050 |  50 | vacuous            |         9000 |     1.0000 |
| base                | 0.0050 | 100 | vacuous            |         9000 |     1.0000 |
| base                | 0.0050 | 200 | theorem (k*=0)     |           14 |     1.0000 |
| base                | 0.0050 | 200 | vacuous            |         8986 |     1.0000 |
| base                | 0.0050 | 400 | conjecture (k*>=1) |           71 |     0.9859 |
| base                | 0.0050 | 400 | theorem (k*=0)     |          725 |     0.9738 |
| base                | 0.0050 | 400 | vacuous            |         8204 |     1.0000 |
| base                | 0.0100 |  25 | vacuous            |         9000 |     1.0000 |
| base                | 0.0100 |  50 | vacuous            |         9000 |     1.0000 |
| base                | 0.0100 | 100 | theorem (k*=0)     |            1 |     1.0000 |
| base                | 0.0100 | 100 | vacuous            |         8999 |     1.0000 |
| base                | 0.0100 | 200 | conjecture (k*>=1) |            9 |     1.0000 |
| base                | 0.0100 | 200 | theorem (k*=0)     |          470 |     0.9681 |
| base                | 0.0100 | 200 | vacuous            |         8521 |     1.0000 |
| base                | 0.0100 | 400 | conjecture (k*>=1) |         1533 |     0.9700 |
| base                | 0.0100 | 400 | theorem (k*=0)     |         6149 |     0.9831 |
| base                | 0.0100 | 400 | vacuous            |         1318 |     1.0000 |
| conditional         | 0.0036 |  25 | vacuous            |         1000 |     1.0000 |
| conditional         | 0.0036 |  50 | vacuous            |         1000 |     1.0000 |
| conditional         | 0.0036 | 100 | vacuous            |         1000 |     1.0000 |
| conditional         | 0.0036 | 200 | vacuous            |         1000 |     1.0000 |
| conditional         | 0.0036 | 400 | vacuous            |         1000 |     1.0000 |
| conditional         | 0.0058 |  25 | vacuous            |         1000 |     1.0000 |
| conditional         | 0.0058 |  50 | vacuous            |         1000 |     1.0000 |
| conditional         | 0.0058 | 100 | vacuous            |         1000 |     1.0000 |
| conditional         | 0.0058 | 200 | vacuous            |         1000 |     1.0000 |
| conditional         | 0.0058 | 400 | vacuous            |         1000 |     1.0000 |
| conditional         | 0.0100 |  25 | vacuous            |         1000 |     1.0000 |
| conditional         | 0.0100 |  50 | vacuous            |         1000 |     1.0000 |
| conditional         | 0.0100 | 100 | vacuous            |         1000 |     1.0000 |
| conditional         | 0.0100 | 200 | vacuous            |         1000 |     1.0000 |
| conditional         | 0.0100 | 400 | theorem (k*=0)     |         1000 |     0.9780 |
| conditional         | 0.0104 |  25 | vacuous            |         1000 |     1.0000 |
| conditional         | 0.0104 |  50 | vacuous            |         1000 |     1.0000 |
| conditional         | 0.0104 | 100 | vacuous            |         1000 |     1.0000 |
| conditional         | 0.0104 | 200 | vacuous            |         1000 |     1.0000 |
| conditional         | 0.0104 | 400 | theorem (k*=0)     |         1000 |     0.9950 |
| informative-bands   | 0.0100 |  25 | vacuous            |         1000 |     1.0000 |
| informative-bands   | 0.0100 |  50 | vacuous            |         1000 |     1.0000 |
| informative-bands   | 0.0100 | 100 | vacuous            |         1000 |     1.0000 |
| informative-bands   | 0.0100 | 200 | theorem (k*=0)     |           26 |     0.9615 |
| informative-bands   | 0.0100 | 200 | vacuous            |          974 |     1.0000 |
| informative-bands   | 0.0100 | 400 | conjecture (k*>=1) |          217 |     0.9631 |
| informative-bands   | 0.0100 | 400 | theorem (k*=0)     |          659 |     0.9712 |
| informative-bands   | 0.0100 | 400 | vacuous            |          124 |     1.0000 |
| informative-refusal | 0.0050 |  25 | vacuous            |         9000 |     1.0000 |
| informative-refusal | 0.0050 |  50 | vacuous            |         9000 |     1.0000 |
| informative-refusal | 0.0050 | 100 | vacuous            |         9000 |     1.0000 |
| informative-refusal | 0.0050 | 200 | theorem (k*=0)     |           13 |     0.9231 |
| informative-refusal | 0.0050 | 200 | vacuous            |         8987 |     1.0000 |
| informative-refusal | 0.0050 | 400 | conjecture (k*>=1) |           80 |     0.9250 |
| informative-refusal | 0.0050 | 400 | theorem (k*=0)     |          765 |     0.9765 |
| informative-refusal | 0.0050 | 400 | vacuous            |         8155 |     1.0000 |
| informative-refusal | 0.0100 |  25 | vacuous            |         9000 |     1.0000 |
| informative-refusal | 0.0100 |  50 | vacuous            |         9000 |     1.0000 |
| informative-refusal | 0.0100 | 100 | theorem (k*=0)     |            2 |     1.0000 |
| informative-refusal | 0.0100 | 100 | vacuous            |         8998 |     1.0000 |
| informative-refusal | 0.0100 | 200 | conjecture (k*>=1) |            6 |     1.0000 |
| informative-refusal | 0.0100 | 200 | theorem (k*=0)     |          482 |     0.9751 |
| informative-refusal | 0.0100 | 200 | vacuous            |         8512 |     1.0000 |
| informative-refusal | 0.0100 | 400 | conjecture (k*>=1) |         1592 |     0.9717 |
| informative-refusal | 0.0100 | 400 | theorem (k*=0)     |         6172 |     0.9830 |
| informative-refusal | 0.0100 | 400 | vacuous            |         1236 |     1.0000 |
| judge-seed          | 0.0050 |  25 | vacuous            |         9000 |     1.0000 |
| judge-seed          | 0.0050 |  50 | vacuous            |         9000 |     1.0000 |
| judge-seed          | 0.0050 | 100 | vacuous            |         9000 |     1.0000 |
| judge-seed          | 0.0050 | 200 | theorem (k*=0)     |            9 |     1.0000 |
| judge-seed          | 0.0050 | 200 | vacuous            |         8991 |     1.0000 |
| judge-seed          | 0.0050 | 400 | conjecture (k*>=1) |           96 |     0.9896 |
| judge-seed          | 0.0050 | 400 | theorem (k*=0)     |          760 |     0.9750 |
| judge-seed          | 0.0050 | 400 | vacuous            |         8144 |     1.0000 |
| judge-seed          | 0.0100 |  25 | vacuous            |         9000 |     1.0000 |
| judge-seed          | 0.0100 |  50 | vacuous            |         9000 |     1.0000 |
| judge-seed          | 0.0100 | 100 | theorem (k*=0)     |            2 |     1.0000 |
| judge-seed          | 0.0100 | 100 | vacuous            |         8998 |     1.0000 |
| judge-seed          | 0.0100 | 200 | conjecture (k*>=1) |           16 |     1.0000 |
| judge-seed          | 0.0100 | 200 | theorem (k*=0)     |          467 |     0.9807 |
| judge-seed          | 0.0100 | 200 | vacuous            |         8517 |     1.0000 |
| judge-seed          | 0.0100 | 400 | conjecture (k*>=1) |         1528 |     0.9771 |
| judge-seed          | 0.0100 | 400 | theorem (k*=0)     |         6108 |     0.9805 |
| judge-seed          | 0.0100 | 400 | vacuous            |         1364 |     1.0000 |

## B. neyman / ht-bonferroni-jeffreys: decisive stratum in the failing replicates

Level-2 re-run data (R = 4000). Window: U_Jeffreys < K_h <= U_exact at the same alpha' (the exact bound would have covered that stratum). Zero-event thresholds on n_h p_h (Jeffreys chi2_1(1-a')/2, CP ln(1/a')):

|   alpha_h |   jeffreys_np |   cp_np |   max_fail_prob |
|----------:|--------------:|--------:|----------------:|
|     0.050 |         1.921 |   2.996 |           0.147 |
|     0.025 |         2.512 |   3.689 |           0.081 |
|     0.017 |         2.866 |   4.094 |           0.057 |
|     0.013 |         3.119 |   4.382 |           0.044 |

| cell                                |    R |   failures |   decisive_stratum |   share_decisive_mode |     N_h |     n_h |   alpha_h |   share_x_h_0 |   x_h_median |   n_h_p_h_median |   n_h_p_h_q10 |   n_h_p_h_q90 |   share_in_window |
|:------------------------------------|-----:|-----------:|-------------------:|----------------------:|--------:|--------:|----------:|--------------:|-------------:|-----------------:|--------------:|--------------:|------------------:|
| base_p0.05_se0.7_sp0.95_rho0.1_n200 | 4000 |        245 |                  1 |                 1.000 | 783.000 | 118.000 |     0.050 |         0.992 |        0.000 |            1.912 |         1.688 |         2.494 |             0.963 |
| base_p0.05_se0.7_sp0.95_rho0.1_n400 | 4000 |        250 |                  1 |                 1.000 | 781.000 | 316.000 |     0.050 |         0.100 |        2.000 |            4.901 |         3.186 |         7.499 |             0.568 |
| base_p0.05_se0.7_sp0.95_rho0_n200   | 4000 |        278 |                  1 |                 1.000 | 781.000 | 116.000 |     0.050 |         0.996 |        0.000 |            1.973 |         1.682 |         2.545 |             0.946 |
| base_p0.05_se0.9_sp0.98_rho0.1_n400 | 4000 |        375 |                  1 |                 1.000 | 795.000 | 330.000 |     0.050 |         0.901 |        0.000 |            1.649 |         1.232 |         2.947 |             0.939 |
| base_p0.05_se0.9_sp0.98_rho0.3_n400 | 4000 |        316 |                  1 |                 1.000 | 796.000 | 331.000 |     0.050 |         0.940 |        0.000 |            1.294 |         1.234 |         2.669 |             0.899 |
| base_p0.05_se0.9_sp0.98_rho0_n400   | 4000 |        347 |                  1 |                 1.000 | 796.000 | 331.000 |     0.050 |         0.919 |        0.000 |            1.640 |         1.233 |         2.906 |             0.911 |
| base_p0.2_se0.97_sp0.995_rho0_n400  | 4000 |        271 |                  1 |                 1.000 | 685.000 | 220.000 |     0.050 |         0.967 |        0.000 |            1.611 |         1.316 |         2.350 |             0.948 |
| base_p0.2_se0.9_sp0.98_rho0.1_n400  | 4000 |        242 |                  1 |                 1.000 | 684.000 | 219.000 |     0.050 |         0.087 |        2.000 |            5.177 |         3.555 |         6.908 |             0.583 |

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

|        n |    W_1 |   n_1_mean |   transcripts_outside_band_1 |   approx_user_formula |   approx_replayed_n1 |   observed_E_U |
|---------:|-------:|-----------:|-----------------------------:|----------------------:|---------------------:|---------------:|
| 200.0000 | 0.9544 |   160.5500 |                      39.4500 |                0.0252 |               0.0266 |         0.0261 |
| 400.0000 | 0.9551 |   361.1767 |                      38.8233 |                0.0166 |               0.0169 |         0.0160 |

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
