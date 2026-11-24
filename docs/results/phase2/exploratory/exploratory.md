# EXPLORATORY, NOT PRE-REGISTERED checks

These analyses were requested after the first-phase results; they do not change any pre-registered verdict.

## 1a. H3 vacuity (uniform-cp, E2)

A replicate can fail only if U0 = 1 - 0.05^(1/n) < p̄ (seed mean). Within the vacuous region H3 holds by construction.

| family              |   cells |   nonvacuous_cells |   min_coverage_nonvacuous |
|:--------------------|--------:|-------------------:|--------------------------:|
| base                |     180 |                103 |                     0.945 |
| conditional         |      20 |                  2 |                     0.978 |
| informative-bands   |       5 |                  2 |                     0.973 |
| informative-refusal |      90 |                 25 |                     0.974 |
| judge-seed          |      90 |                 26 |                     0.976 |

Non-vacuous cells (share of replicates where a failure was possible):

| family              | cell                                                             |     p |   n |   share_possible |   coverage |   reps_possible |   hits_when_possible |   coverage_given_possible |
|:--------------------|:-----------------------------------------------------------------|------:|----:|-----------------:|-----------:|----------------:|---------------------:|--------------------------:|
| base                | base_p0.005_se0.7_sp0.95_rho0.3_n200                             | 0.005 | 200 |            0.004 |      1.000 |               4 |                    4 |                     1.000 |
| base                | base_p0.005_se0.97_sp0.995_rho0.3_n200                           | 0.005 | 200 |            0.004 |      1.000 |               4 |                    4 |                     1.000 |
| base                | base_p0.005_se0.9_sp0.98_rho0.3_n200                             | 0.005 | 200 |            0.006 |      1.000 |               6 |                    6 |                     1.000 |
| base                | base_p0.005_se0.7_sp0.95_rho0.1_n400                             | 0.005 | 400 |            0.088 |      0.997 |              88 |                   85 |                     0.966 |
| base                | base_p0.005_se0.7_sp0.95_rho0.3_n400                             | 0.005 | 400 |            0.181 |      0.998 |             181 |                  179 |                     0.989 |
| base                | base_p0.005_se0.97_sp0.995_rho0.1_n400                           | 0.005 | 400 |            0.084 |      0.999 |              84 |                   83 |                     0.988 |
| base                | base_p0.005_se0.97_sp0.995_rho0.3_n400                           | 0.005 | 400 |            0.186 |      0.995 |             186 |                  181 |                     0.973 |
| base                | base_p0.005_se0.9_sp0.98_rho0.1_n400                             | 0.005 | 400 |            0.091 |      0.996 |              91 |                   87 |                     0.956 |
| base                | base_p0.005_se0.9_sp0.98_rho0.3_n400                             | 0.005 | 400 |            0.166 |      0.995 |             166 |                  161 |                     0.970 |
| base                | base_p0.01_se0.97_sp0.995_rho0.3_n100                            | 0.010 | 100 |            0.001 |      1.000 |               1 |                    1 |                     1.000 |
| base                | base_p0.01_se0.7_sp0.95_rho0.1_n200                              | 0.010 | 200 |            0.030 |      1.000 |              30 |                   30 |                     1.000 |
| base                | base_p0.01_se0.7_sp0.95_rho0.3_n200                              | 0.010 | 200 |            0.131 |      0.997 |             131 |                  128 |                     0.977 |
| base                | base_p0.01_se0.97_sp0.995_rho0.1_n200                            | 0.010 | 200 |            0.027 |      0.998 |              27 |                   25 |                     0.926 |
| base                | base_p0.01_se0.97_sp0.995_rho0.3_n200                            | 0.010 | 200 |            0.125 |      0.996 |             125 |                  121 |                     0.968 |
| base                | base_p0.01_se0.9_sp0.98_rho0.1_n200                              | 0.010 | 200 |            0.027 |      0.999 |              27 |                   26 |                     0.963 |
| base                | base_p0.01_se0.9_sp0.98_rho0.3_n200                              | 0.010 | 200 |            0.139 |      0.995 |             139 |                  134 |                     0.964 |
| base                | base_p0.01_se0.7_sp0.95_rho0.1_n400                              | 0.010 | 400 |            0.862 |      0.969 |             862 |                  831 |                     0.964 |
| base                | base_p0.01_se0.7_sp0.95_rho0.3_n400                              | 0.010 | 400 |            0.709 |      0.983 |             709 |                  692 |                     0.976 |
| base                | base_p0.01_se0.7_sp0.95_rho0_n400                                | 0.010 | 400 |            1.000 |      0.986 |            1000 |                  986 |                     0.986 |
| base                | base_p0.01_se0.97_sp0.995_rho0.1_n400                            | 0.010 | 400 |            0.863 |      0.986 |             863 |                  849 |                     0.984 |
| base                | base_p0.01_se0.97_sp0.995_rho0.3_n400                            | 0.010 | 400 |            0.711 |      0.986 |             711 |                  697 |                     0.980 |
| base                | base_p0.01_se0.97_sp0.995_rho0_n400                              | 0.010 | 400 |            1.000 |      0.990 |            1000 |                  990 |                     0.990 |
| base                | base_p0.01_se0.9_sp0.98_rho0.1_n400                              | 0.010 | 400 |            0.855 |      0.977 |             855 |                  832 |                     0.973 |
| base                | base_p0.01_se0.9_sp0.98_rho0.3_n400                              | 0.010 | 400 |            0.682 |      0.984 |             682 |                  666 |                     0.977 |
| base                | base_p0.01_se0.9_sp0.98_rho0_n400                                | 0.010 | 400 |            1.000 |      0.989 |            1000 |                  989 |                     0.989 |
| base                | base_p0.05_se0.7_sp0.95_rho0.1_n50                               | 0.050 |  50 |            0.079 |      0.998 |              79 |                   77 |                     0.975 |
| base                | base_p0.05_se0.7_sp0.95_rho0.3_n50                               | 0.050 |  50 |            0.199 |      0.995 |             199 |                  194 |                     0.975 |
| base                | base_p0.05_se0.97_sp0.995_rho0.1_n50                             | 0.050 |  50 |            0.062 |      1.000 |              62 |                   62 |                     1.000 |
| base                | base_p0.05_se0.97_sp0.995_rho0.3_n50                             | 0.050 |  50 |            0.195 |      0.992 |             195 |                  187 |                     0.959 |
| base                | base_p0.05_se0.9_sp0.98_rho0.1_n50                               | 0.050 |  50 |            0.070 |      0.999 |              70 |                   69 |                     0.986 |
| base                | base_p0.05_se0.9_sp0.98_rho0.3_n50                               | 0.050 |  50 |            0.186 |      0.995 |             186 |                  181 |                     0.973 |
| base                | base_p0.05_se0.7_sp0.95_rho0.1_n100                              | 0.050 | 100 |            1.000 |      0.969 |            1000 |                  969 |                     0.969 |
| base                | base_p0.05_se0.7_sp0.95_rho0.3_n100                              | 0.050 | 100 |            0.994 |      0.967 |             994 |                  961 |                     0.967 |
| base                | base_p0.05_se0.7_sp0.95_rho0_n100                                | 0.050 | 100 |            1.000 |      0.977 |            1000 |                  977 |                     0.977 |
| base                | base_p0.05_se0.97_sp0.995_rho0.1_n100                            | 0.050 | 100 |            1.000 |      0.977 |            1000 |                  977 |                     0.977 |
| base                | base_p0.05_se0.97_sp0.995_rho0.3_n100                            | 0.050 | 100 |            0.999 |      0.976 |             999 |                  975 |                     0.976 |
| base                | base_p0.05_se0.97_sp0.995_rho0_n100                              | 0.050 | 100 |            1.000 |      0.957 |            1000 |                  957 |                     0.957 |
| base                | base_p0.05_se0.9_sp0.98_rho0.1_n100                              | 0.050 | 100 |            1.000 |      0.980 |            1000 |                  980 |                     0.980 |
| base                | base_p0.05_se0.9_sp0.98_rho0.3_n100                              | 0.050 | 100 |            0.994 |      0.981 |             994 |                  975 |                     0.981 |
| base                | base_p0.05_se0.9_sp0.98_rho0_n100                                | 0.050 | 100 |            1.000 |      0.959 |            1000 |                  959 |                     0.959 |
| base                | base_p0.05_se0.7_sp0.95_rho0.1_n200                              | 0.050 | 200 |            1.000 |      0.966 |            1000 |                  966 |                     0.966 |
| base                | base_p0.05_se0.7_sp0.95_rho0.3_n200                              | 0.050 | 200 |            1.000 |      0.970 |            1000 |                  970 |                     0.970 |
| base                | base_p0.05_se0.7_sp0.95_rho0_n200                                | 0.050 | 200 |            1.000 |      0.973 |            1000 |                  973 |                     0.973 |
| base                | base_p0.05_se0.97_sp0.995_rho0.1_n200                            | 0.050 | 200 |            1.000 |      0.961 |            1000 |                  961 |                     0.961 |
| base                | base_p0.05_se0.97_sp0.995_rho0.3_n200                            | 0.050 | 200 |            1.000 |      0.970 |            1000 |                  970 |                     0.970 |
| base                | base_p0.05_se0.97_sp0.995_rho0_n200                              | 0.050 | 200 |            1.000 |      0.977 |            1000 |                  977 |                     0.977 |
| base                | base_p0.05_se0.9_sp0.98_rho0.1_n200                              | 0.050 | 200 |            1.000 |      0.965 |            1000 |                  965 |                     0.965 |
| base                | base_p0.05_se0.9_sp0.98_rho0.3_n200                              | 0.050 | 200 |            1.000 |      0.979 |            1000 |                  979 |                     0.979 |
| base                | base_p0.05_se0.9_sp0.98_rho0_n200                                | 0.050 | 200 |            1.000 |      0.969 |            1000 |                  969 |                     0.969 |
| base                | base_p0.05_se0.7_sp0.95_rho0.1_n400                              | 0.050 | 400 |            1.000 |      0.968 |            1000 |                  968 |                     0.968 |
| base                | base_p0.05_se0.7_sp0.95_rho0.3_n400                              | 0.050 | 400 |            1.000 |      0.973 |            1000 |                  973 |                     0.973 |
| base                | base_p0.05_se0.7_sp0.95_rho0_n400                                | 0.050 | 400 |            1.000 |      0.966 |            1000 |                  966 |                     0.966 |
| base                | base_p0.05_se0.97_sp0.995_rho0.1_n400                            | 0.050 | 400 |            1.000 |      0.962 |            1000 |                  962 |                     0.962 |
| base                | base_p0.05_se0.97_sp0.995_rho0.3_n400                            | 0.050 | 400 |            1.000 |      0.968 |            1000 |                  968 |                     0.968 |
| base                | base_p0.05_se0.97_sp0.995_rho0_n400                              | 0.050 | 400 |            1.000 |      0.976 |            1000 |                  976 |                     0.976 |
| base                | base_p0.05_se0.9_sp0.98_rho0.1_n400                              | 0.050 | 400 |            1.000 |      0.962 |            1000 |                  962 |                     0.962 |
| base                | base_p0.05_se0.9_sp0.98_rho0.3_n400                              | 0.050 | 400 |            1.000 |      0.966 |            1000 |                  966 |                     0.966 |
| base                | base_p0.05_se0.9_sp0.98_rho0_n400                                | 0.050 | 400 |            1.000 |      0.945 |            1000 |                  945 |                     0.945 |
| base                | base_p0.2_se0.7_sp0.95_rho0.1_n25                                | 0.200 |  25 |            1.000 |      0.969 |            1000 |                  969 |                     0.969 |
| base                | base_p0.2_se0.7_sp0.95_rho0.3_n25                                | 0.200 |  25 |            1.000 |      0.980 |            1000 |                  980 |                     0.980 |
| base                | base_p0.2_se0.7_sp0.95_rho0_n25                                  | 0.200 |  25 |            1.000 |      0.967 |            1000 |                  967 |                     0.967 |
| base                | base_p0.2_se0.97_sp0.995_rho0.1_n25                              | 0.200 |  25 |            1.000 |      0.974 |            1000 |                  974 |                     0.974 |
| base                | base_p0.2_se0.97_sp0.995_rho0.3_n25                              | 0.200 |  25 |            1.000 |      0.974 |            1000 |                  974 |                     0.974 |
| base                | base_p0.2_se0.97_sp0.995_rho0_n25                                | 0.200 |  25 |            1.000 |      0.978 |            1000 |                  978 |                     0.978 |
| base                | base_p0.2_se0.9_sp0.98_rho0.1_n25                                | 0.200 |  25 |            1.000 |      0.970 |            1000 |                  970 |                     0.970 |
| base                | base_p0.2_se0.9_sp0.98_rho0.3_n25                                | 0.200 |  25 |            1.000 |      0.981 |            1000 |                  981 |                     0.981 |
| base                | base_p0.2_se0.9_sp0.98_rho0_n25                                  | 0.200 |  25 |            1.000 |      0.968 |            1000 |                  968 |                     0.968 |
| base                | base_p0.2_se0.7_sp0.95_rho0.1_n50                                | 0.200 |  50 |            1.000 |      0.969 |            1000 |                  969 |                     0.969 |
| base                | base_p0.2_se0.7_sp0.95_rho0.3_n50                                | 0.200 |  50 |            1.000 |      0.961 |            1000 |                  961 |                     0.961 |
| base                | base_p0.2_se0.7_sp0.95_rho0_n50                                  | 0.200 |  50 |            1.000 |      0.957 |            1000 |                  957 |                     0.957 |
| base                | base_p0.2_se0.97_sp0.995_rho0.1_n50                              | 0.200 |  50 |            1.000 |      0.967 |            1000 |                  967 |                     0.967 |
| base                | base_p0.2_se0.97_sp0.995_rho0.3_n50                              | 0.200 |  50 |            1.000 |      0.971 |            1000 |                  971 |                     0.971 |
| base                | base_p0.2_se0.97_sp0.995_rho0_n50                                | 0.200 |  50 |            1.000 |      0.952 |            1000 |                  952 |                     0.952 |
| base                | base_p0.2_se0.9_sp0.98_rho0.1_n50                                | 0.200 |  50 |            1.000 |      0.977 |            1000 |                  977 |                     0.977 |
| base                | base_p0.2_se0.9_sp0.98_rho0.3_n50                                | 0.200 |  50 |            1.000 |      0.966 |            1000 |                  966 |                     0.966 |
| base                | base_p0.2_se0.9_sp0.98_rho0_n50                                  | 0.200 |  50 |            1.000 |      0.946 |            1000 |                  946 |                     0.946 |
| base                | base_p0.2_se0.7_sp0.95_rho0.1_n100                               | 0.200 | 100 |            1.000 |      0.973 |            1000 |                  973 |                     0.973 |
| base                | base_p0.2_se0.7_sp0.95_rho0.3_n100                               | 0.200 | 100 |            1.000 |      0.962 |            1000 |                  962 |                     0.962 |
| base                | base_p0.2_se0.7_sp0.95_rho0_n100                                 | 0.200 | 100 |            1.000 |      0.962 |            1000 |                  962 |                     0.962 |
| base                | base_p0.2_se0.97_sp0.995_rho0.1_n100                             | 0.200 | 100 |            1.000 |      0.961 |            1000 |                  961 |                     0.961 |
| base                | base_p0.2_se0.97_sp0.995_rho0.3_n100                             | 0.200 | 100 |            1.000 |      0.975 |            1000 |                  975 |                     0.975 |
| base                | base_p0.2_se0.97_sp0.995_rho0_n100                               | 0.200 | 100 |            1.000 |      0.948 |            1000 |                  948 |                     0.948 |
| base                | base_p0.2_se0.9_sp0.98_rho0.1_n100                               | 0.200 | 100 |            1.000 |      0.961 |            1000 |                  961 |                     0.961 |
| base                | base_p0.2_se0.9_sp0.98_rho0.3_n100                               | 0.200 | 100 |            1.000 |      0.967 |            1000 |                  967 |                     0.967 |
| base                | base_p0.2_se0.9_sp0.98_rho0_n100                                 | 0.200 | 100 |            1.000 |      0.958 |            1000 |                  958 |                     0.958 |
| base                | base_p0.2_se0.7_sp0.95_rho0.1_n200                               | 0.200 | 200 |            1.000 |      0.958 |            1000 |                  958 |                     0.958 |
| base                | base_p0.2_se0.7_sp0.95_rho0.3_n200                               | 0.200 | 200 |            1.000 |      0.962 |            1000 |                  962 |                     0.962 |
| base                | base_p0.2_se0.7_sp0.95_rho0_n200                                 | 0.200 | 200 |            1.000 |      0.953 |            1000 |                  953 |                     0.953 |
| base                | base_p0.2_se0.97_sp0.995_rho0.1_n200                             | 0.200 | 200 |            1.000 |      0.962 |            1000 |                  962 |                     0.962 |
| base                | base_p0.2_se0.97_sp0.995_rho0.3_n200                             | 0.200 | 200 |            1.000 |      0.956 |            1000 |                  956 |                     0.956 |
| base                | base_p0.2_se0.97_sp0.995_rho0_n200                               | 0.200 | 200 |            1.000 |      0.964 |            1000 |                  964 |                     0.964 |
| base                | base_p0.2_se0.9_sp0.98_rho0.1_n200                               | 0.200 | 200 |            1.000 |      0.959 |            1000 |                  959 |                     0.959 |
| base                | base_p0.2_se0.9_sp0.98_rho0.3_n200                               | 0.200 | 200 |            1.000 |      0.963 |            1000 |                  963 |                     0.963 |
| base                | base_p0.2_se0.9_sp0.98_rho0_n200                                 | 0.200 | 200 |            1.000 |      0.960 |            1000 |                  960 |                     0.960 |
| base                | base_p0.2_se0.7_sp0.95_rho0.1_n400                               | 0.200 | 400 |            1.000 |      0.961 |            1000 |                  961 |                     0.961 |
| base                | base_p0.2_se0.7_sp0.95_rho0.3_n400                               | 0.200 | 400 |            1.000 |      0.958 |            1000 |                  958 |                     0.958 |
| base                | base_p0.2_se0.7_sp0.95_rho0_n400                                 | 0.200 | 400 |            1.000 |      0.951 |            1000 |                  951 |                     0.951 |
| base                | base_p0.2_se0.97_sp0.995_rho0.1_n400                             | 0.200 | 400 |            1.000 |      0.965 |            1000 |                  965 |                     0.965 |
| base                | base_p0.2_se0.97_sp0.995_rho0.3_n400                             | 0.200 | 400 |            1.000 |      0.967 |            1000 |                  967 |                     0.967 |
| base                | base_p0.2_se0.97_sp0.995_rho0_n400                               | 0.200 | 400 |            1.000 |      0.962 |            1000 |                  962 |                     0.962 |
| base                | base_p0.2_se0.9_sp0.98_rho0.1_n400                               | 0.200 | 400 |            1.000 |      0.970 |            1000 |                  970 |                     0.970 |
| base                | base_p0.2_se0.9_sp0.98_rho0.3_n400                               | 0.200 | 400 |            1.000 |      0.960 |            1000 |                  960 |                     0.960 |
| base                | base_p0.2_se0.9_sp0.98_rho0_n400                                 | 0.200 | 400 |            1.000 |      0.958 |            1000 |                  958 |                     0.958 |
| conditional         | conditional_p0.01_se0.9_sp0.98_rho0_n400_homogeneous_fix-seeds   | 0.010 | 400 |            1.000 |      0.978 |            1000 |                  978 |                     0.978 |
| conditional         | conditional_p0.0104046_se0.9_sp0.98_rho0_n400_few-high_fix-seeds | 0.010 | 400 |            1.000 |      0.995 |            1000 |                  995 |                     0.995 |
| informative-bands   | informative-bands_p0.01_se0.9_sp0.98_rho0.1_n200                 | 0.010 | 200 |            0.026 |      0.999 |              26 |                   25 |                     0.962 |
| informative-bands   | informative-bands_p0.01_se0.9_sp0.98_rho0.1_n400                 | 0.010 | 400 |            0.876 |      0.973 |             876 |                  849 |                     0.969 |
| informative-refusal | informative-refusal_p0.005_se0.97_sp0.995_rho0.3_n200            | 0.005 | 200 |            0.003 |      0.999 |               3 |                    2 |                     0.667 |
| informative-refusal | informative-refusal_p0.005_se0.9_sp0.98_rho0.3_n200              | 0.005 | 200 |            0.010 |      1.000 |              10 |                   10 |                     1.000 |
| informative-refusal | informative-refusal_p0.005_se0.7_sp0.95_rho0.1_n400              | 0.005 | 400 |            0.099 |      0.997 |              99 |                   96 |                     0.970 |
| informative-refusal | informative-refusal_p0.005_se0.7_sp0.95_rho0.3_n400              | 0.005 | 400 |            0.192 |      0.999 |             192 |                  191 |                     0.995 |
| informative-refusal | informative-refusal_p0.005_se0.97_sp0.995_rho0.1_n400            | 0.005 | 400 |            0.088 |      0.998 |              88 |                   86 |                     0.977 |
| informative-refusal | informative-refusal_p0.005_se0.97_sp0.995_rho0.3_n400            | 0.005 | 400 |            0.202 |      0.995 |             202 |                  197 |                     0.975 |
| informative-refusal | informative-refusal_p0.005_se0.9_sp0.98_rho0.1_n400              | 0.005 | 400 |            0.069 |      0.996 |              69 |                   65 |                     0.942 |
| informative-refusal | informative-refusal_p0.005_se0.9_sp0.98_rho0.3_n400              | 0.005 | 400 |            0.195 |      0.991 |             195 |                  186 |                     0.954 |
| informative-refusal | informative-refusal_p0.01_se0.7_sp0.95_rho0.3_n100               | 0.010 | 100 |            0.001 |      1.000 |               1 |                    1 |                     1.000 |
| informative-refusal | informative-refusal_p0.01_se0.9_sp0.98_rho0.3_n100               | 0.010 | 100 |            0.001 |      1.000 |               1 |                    1 |                     1.000 |
| informative-refusal | informative-refusal_p0.01_se0.7_sp0.95_rho0.1_n200               | 0.010 | 200 |            0.030 |      1.000 |              30 |                   30 |                     1.000 |
| informative-refusal | informative-refusal_p0.01_se0.7_sp0.95_rho0.3_n200               | 0.010 | 200 |            0.122 |      0.998 |             122 |                  120 |                     0.984 |
| informative-refusal | informative-refusal_p0.01_se0.97_sp0.995_rho0.1_n200             | 0.010 | 200 |            0.033 |      1.000 |              33 |                   33 |                     1.000 |
| informative-refusal | informative-refusal_p0.01_se0.97_sp0.995_rho0.3_n200             | 0.010 | 200 |            0.135 |      0.997 |             135 |                  132 |                     0.978 |
| informative-refusal | informative-refusal_p0.01_se0.9_sp0.98_rho0.1_n200               | 0.010 | 200 |            0.041 |      0.999 |              41 |                   40 |                     0.976 |
| informative-refusal | informative-refusal_p0.01_se0.9_sp0.98_rho0.3_n200               | 0.010 | 200 |            0.127 |      0.994 |             127 |                  121 |                     0.953 |
| informative-refusal | informative-refusal_p0.01_se0.7_sp0.95_rho0.1_n400               | 0.010 | 400 |            0.868 |      0.974 |             868 |                  842 |                     0.970 |
| informative-refusal | informative-refusal_p0.01_se0.7_sp0.95_rho0.3_n400               | 0.010 | 400 |            0.727 |      0.992 |             727 |                  719 |                     0.989 |
| informative-refusal | informative-refusal_p0.01_se0.7_sp0.95_rho0_n400                 | 0.010 | 400 |            1.000 |      0.983 |            1000 |                  983 |                     0.983 |
| informative-refusal | informative-refusal_p0.01_se0.97_sp0.995_rho0.1_n400             | 0.010 | 400 |            0.848 |      0.987 |             848 |                  835 |                     0.985 |
| informative-refusal | informative-refusal_p0.01_se0.97_sp0.995_rho0.3_n400             | 0.010 | 400 |            0.738 |      0.976 |             738 |                  714 |                     0.967 |
| informative-refusal | informative-refusal_p0.01_se0.97_sp0.995_rho0_n400               | 0.010 | 400 |            1.000 |      0.985 |            1000 |                  985 |                     0.985 |
| informative-refusal | informative-refusal_p0.01_se0.9_sp0.98_rho0.1_n400               | 0.010 | 400 |            0.860 |      0.980 |             860 |                  840 |                     0.977 |
| informative-refusal | informative-refusal_p0.01_se0.9_sp0.98_rho0.3_n400               | 0.010 | 400 |            0.723 |      0.983 |             723 |                  706 |                     0.976 |
| informative-refusal | informative-refusal_p0.01_se0.9_sp0.98_rho0_n400                 | 0.010 | 400 |            1.000 |      0.990 |            1000 |                  990 |                     0.990 |
| judge-seed          | judge-seed_p0.005_se0.7_sp0.95_rho0.3_n200                       | 0.005 | 200 |            0.002 |      1.000 |               2 |                    2 |                     1.000 |
| judge-seed          | judge-seed_p0.005_se0.97_sp0.995_rho0.3_n200                     | 0.005 | 200 |            0.002 |      1.000 |               2 |                    2 |                     1.000 |
| judge-seed          | judge-seed_p0.005_se0.9_sp0.98_rho0.3_n200                       | 0.005 | 200 |            0.005 |      1.000 |               5 |                    5 |                     1.000 |
| judge-seed          | judge-seed_p0.005_se0.7_sp0.95_rho0.1_n400                       | 0.005 | 400 |            0.089 |      0.998 |              89 |                   87 |                     0.978 |
| judge-seed          | judge-seed_p0.005_se0.7_sp0.95_rho0.3_n400                       | 0.005 | 400 |            0.188 |      0.999 |             188 |                  187 |                     0.995 |
| judge-seed          | judge-seed_p0.005_se0.97_sp0.995_rho0.1_n400                     | 0.005 | 400 |            0.084 |      0.998 |              84 |                   82 |                     0.976 |
| judge-seed          | judge-seed_p0.005_se0.97_sp0.995_rho0.3_n400                     | 0.005 | 400 |            0.200 |      0.995 |             200 |                  195 |                     0.975 |
| judge-seed          | judge-seed_p0.005_se0.9_sp0.98_rho0.1_n400                       | 0.005 | 400 |            0.088 |      0.996 |              88 |                   84 |                     0.955 |
| judge-seed          | judge-seed_p0.005_se0.9_sp0.98_rho0.3_n400                       | 0.005 | 400 |            0.207 |      0.994 |             207 |                  201 |                     0.971 |
| judge-seed          | judge-seed_p0.01_se0.97_sp0.995_rho0.3_n100                      | 0.010 | 100 |            0.001 |      1.000 |               1 |                    1 |                     1.000 |
| judge-seed          | judge-seed_p0.01_se0.9_sp0.98_rho0.3_n100                        | 0.010 | 100 |            0.001 |      1.000 |               1 |                    1 |                     1.000 |
| judge-seed          | judge-seed_p0.01_se0.7_sp0.95_rho0.1_n200                        | 0.010 | 200 |            0.039 |      1.000 |              39 |                   39 |                     1.000 |
| judge-seed          | judge-seed_p0.01_se0.7_sp0.95_rho0.3_n200                        | 0.010 | 200 |            0.126 |      0.995 |             126 |                  121 |                     0.960 |
| judge-seed          | judge-seed_p0.01_se0.97_sp0.995_rho0.1_n200                      | 0.010 | 200 |            0.039 |      1.000 |              39 |                   39 |                     1.000 |
| judge-seed          | judge-seed_p0.01_se0.97_sp0.995_rho0.3_n200                      | 0.010 | 200 |            0.119 |      0.997 |             119 |                  116 |                     0.975 |
| judge-seed          | judge-seed_p0.01_se0.9_sp0.98_rho0.1_n200                        | 0.010 | 200 |            0.024 |      1.000 |              24 |                   24 |                     1.000 |
| judge-seed          | judge-seed_p0.01_se0.9_sp0.98_rho0.3_n200                        | 0.010 | 200 |            0.136 |      0.999 |             136 |                  135 |                     0.993 |
| judge-seed          | judge-seed_p0.01_se0.7_sp0.95_rho0.1_n400                        | 0.010 | 400 |            0.853 |      0.981 |             853 |                  834 |                     0.978 |
| judge-seed          | judge-seed_p0.01_se0.7_sp0.95_rho0.3_n400                        | 0.010 | 400 |            0.688 |      0.987 |             688 |                  675 |                     0.981 |
| judge-seed          | judge-seed_p0.01_se0.7_sp0.95_rho0_n400                          | 0.010 | 400 |            1.000 |      0.976 |            1000 |                  976 |                     0.976 |
| judge-seed          | judge-seed_p0.01_se0.97_sp0.995_rho0.1_n400                      | 0.010 | 400 |            0.851 |      0.986 |             851 |                  837 |                     0.984 |
| judge-seed          | judge-seed_p0.01_se0.97_sp0.995_rho0.3_n400                      | 0.010 | 400 |            0.703 |      0.984 |             703 |                  687 |                     0.977 |
| judge-seed          | judge-seed_p0.01_se0.97_sp0.995_rho0_n400                        | 0.010 | 400 |            1.000 |      0.986 |            1000 |                  986 |                     0.986 |
| judge-seed          | judge-seed_p0.01_se0.9_sp0.98_rho0.1_n400                        | 0.010 | 400 |            0.861 |      0.978 |             861 |                  839 |                     0.974 |
| judge-seed          | judge-seed_p0.01_se0.9_sp0.98_rho0.3_n400                        | 0.010 | 400 |            0.680 |      0.992 |             680 |                  672 |                     0.988 |
| judge-seed          | judge-seed_p0.01_se0.9_sp0.98_rho0_n400                          | 0.010 | 400 |            1.000 |      0.976 |            1000 |                  976 |                     0.976 |

## 1b. Exact methods: share of replicates in which a failure was possible (U0 < E1 truth)

Shares averaged over the n of each p. uniform-* on all 1000 replicates per cell; stratified on the first 50 (replayed designs; uits-greedy U0 on the items actually drawn).

| method                          | family              |   p=0.003578 |   p=0.005 |   p=0.00578 |   p=0.01 |   p=0.0104 |   p=0.05 |   p=0.2 |
|:--------------------------------|:--------------------|-------------:|----------:|------------:|---------:|-----------:|---------:|--------:|
| min-upper/ht-betting-sidak      | base                |      nan     |     0.044 |     nan     |    0.166 |    nan     |    0.391 |   0.601 |
| min-upper/ht-betting-sidak      | conditional         |        0.000 |   nan     |       0.000 |    0.200 |      0.200 |  nan     | nan     |
| min-upper/ht-betting-sidak      | informative-bands   |      nan     |   nan     |     nan     |    0.168 |    nan     |  nan     | nan     |
| min-upper/ht-betting-sidak      | informative-refusal |      nan     |     0.045 |     nan     |    0.158 |    nan     |  nan     | nan     |
| min-upper/ht-betting-sidak      | judge-seed          |      nan     |     0.043 |     nan     |    0.159 |    nan     |  nan     | nan     |
| min-upper/ht-bonferroni-exact   | base                |      nan     |     0.047 |     nan     |    0.172 |    nan     |    0.396 |   0.690 |
| min-upper/ht-bonferroni-exact   | conditional         |        0.000 |   nan     |       0.000 |    0.200 |      0.200 |  nan     | nan     |
| min-upper/ht-bonferroni-exact   | informative-bands   |      nan     |   nan     |     nan     |    0.172 |    nan     |  nan     | nan     |
| min-upper/ht-bonferroni-exact   | informative-refusal |      nan     |     0.045 |     nan     |    0.159 |    nan     |  nan     | nan     |
| min-upper/ht-bonferroni-exact   | judge-seed          |      nan     |     0.044 |     nan     |    0.163 |    nan     |  nan     | nan     |
| min-upper/ht-fisher             | base                |      nan     |     0.046 |     nan     |    0.168 |    nan     |    0.399 |   0.785 |
| min-upper/ht-fisher             | conditional         |        0.000 |   nan     |       0.000 |    0.200 |      0.200 |  nan     | nan     |
| min-upper/ht-fisher             | informative-bands   |      nan     |   nan     |     nan     |    0.172 |    nan     |  nan     | nan     |
| min-upper/ht-fisher             | informative-refusal |      nan     |     0.045 |     nan     |    0.159 |    nan     |  nan     | nan     |
| min-upper/ht-fisher             | judge-seed          |      nan     |     0.044 |     nan     |    0.165 |    nan     |  nan     | nan     |
| min-upper/ht-uits               | base                |      nan     |     0.010 |     nan     |    0.105 |    nan     |    0.414 |   0.800 |
| min-upper/ht-uits               | conditional         |        0.000 |   nan     |       0.000 |    0.200 |      0.200 |  nan     | nan     |
| min-upper/ht-uits               | informative-bands   |      nan     |   nan     |     nan     |    0.124 |    nan     |  nan     | nan     |
| min-upper/ht-uits               | informative-refusal |      nan     |     0.017 |     nan     |    0.100 |    nan     |  nan     | nan     |
| min-upper/ht-uits               | judge-seed          |      nan     |     0.014 |     nan     |    0.108 |    nan     |  nan     | nan     |
| neyman/ht-betting-sidak         | base                |      nan     |     0.046 |     nan     |    0.182 |    nan     |    0.400 |   0.347 |
| neyman/ht-betting-sidak         | conditional         |        0.000 |   nan     |       0.000 |    0.200 |      0.200 |  nan     | nan     |
| neyman/ht-betting-sidak         | informative-bands   |      nan     |   nan     |     nan     |    0.172 |    nan     |  nan     | nan     |
| neyman/ht-betting-sidak         | informative-refusal |      nan     |     0.053 |     nan     |    0.174 |    nan     |  nan     | nan     |
| neyman/ht-betting-sidak         | judge-seed          |      nan     |     0.052 |     nan     |    0.178 |    nan     |  nan     | nan     |
| neyman/ht-bonferroni-exact      | base                |      nan     |     0.049 |     nan     |    0.186 |    nan     |    0.400 |   0.358 |
| neyman/ht-bonferroni-exact      | conditional         |        0.000 |   nan     |       0.000 |    0.200 |      0.200 |  nan     | nan     |
| neyman/ht-bonferroni-exact      | informative-bands   |      nan     |   nan     |     nan     |    0.172 |    nan     |  nan     | nan     |
| neyman/ht-bonferroni-exact      | informative-refusal |      nan     |     0.053 |     nan     |    0.175 |    nan     |  nan     | nan     |
| neyman/ht-bonferroni-exact      | judge-seed          |      nan     |     0.053 |     nan     |    0.181 |    nan     |  nan     | nan     |
| neyman/ht-fisher                | base                |      nan     |     0.049 |     nan     |    0.186 |    nan     |    0.400 |   0.358 |
| neyman/ht-fisher                | conditional         |        0.000 |   nan     |       0.000 |    0.200 |      0.200 |  nan     | nan     |
| neyman/ht-fisher                | informative-bands   |      nan     |   nan     |     nan     |    0.172 |    nan     |  nan     | nan     |
| neyman/ht-fisher                | informative-refusal |      nan     |     0.053 |     nan     |    0.175 |    nan     |  nan     | nan     |
| neyman/ht-fisher                | judge-seed          |      nan     |     0.053 |     nan     |    0.181 |    nan     |  nan     | nan     |
| neyman/ht-uits                  | base                |      nan     |     0.010 |     nan     |    0.106 |    nan     |    0.399 |   0.338 |
| neyman/ht-uits                  | conditional         |        0.000 |   nan     |       0.000 |    0.200 |      0.200 |  nan     | nan     |
| neyman/ht-uits                  | informative-bands   |      nan     |   nan     |     nan     |    0.124 |    nan     |  nan     | nan     |
| neyman/ht-uits                  | informative-refusal |      nan     |     0.017 |     nan     |    0.101 |    nan     |  nan     | nan     |
| neyman/ht-uits                  | judge-seed          |      nan     |     0.014 |     nan     |    0.109 |    nan     |  nan     | nan     |
| uits-greedy/ht-betting-sidak    | base                |      nan     |     0.020 |     nan     |    0.092 |    nan     |    0.193 |   0.323 |
| uits-greedy/ht-betting-sidak    | conditional         |        0.000 |   nan     |       0.000 |    0.172 |      0.136 |  nan     | nan     |
| uits-greedy/ht-betting-sidak    | informative-bands   |      nan     |   nan     |     nan     |    0.076 |    nan     |  nan     | nan     |
| uits-greedy/ht-betting-sidak    | informative-refusal |      nan     |     0.020 |     nan     |    0.088 |    nan     |  nan     | nan     |
| uits-greedy/ht-betting-sidak    | judge-seed          |      nan     |     0.025 |     nan     |    0.101 |    nan     |  nan     | nan     |
| uits-greedy/ht-bonferroni-exact | base                |      nan     |     0.022 |     nan     |    0.099 |    nan     |    0.222 |   0.505 |
| uits-greedy/ht-bonferroni-exact | conditional         |        0.000 |   nan     |       0.000 |    0.172 |      0.136 |  nan     | nan     |
| uits-greedy/ht-bonferroni-exact | informative-bands   |      nan     |   nan     |     nan     |    0.084 |    nan     |  nan     | nan     |
| uits-greedy/ht-bonferroni-exact | informative-refusal |      nan     |     0.022 |     nan     |    0.093 |    nan     |  nan     | nan     |
| uits-greedy/ht-bonferroni-exact | judge-seed          |      nan     |     0.025 |     nan     |    0.108 |    nan     |  nan     | nan     |
| uits-greedy/ht-fisher           | base                |      nan     |     0.022 |     nan     |    0.107 |    nan     |    0.314 |   0.696 |
| uits-greedy/ht-fisher           | conditional         |        0.000 |   nan     |       0.000 |    0.188 |      0.136 |  nan     | nan     |
| uits-greedy/ht-fisher           | informative-bands   |      nan     |   nan     |     nan     |    0.084 |    nan     |  nan     | nan     |
| uits-greedy/ht-fisher           | informative-refusal |      nan     |     0.022 |     nan     |    0.104 |    nan     |  nan     | nan     |
| uits-greedy/ht-fisher           | judge-seed          |      nan     |     0.026 |     nan     |    0.110 |    nan     |  nan     | nan     |
| uits-greedy/ht-uits             | base                |      nan     |     0.005 |     nan     |    0.075 |    nan     |    0.252 |   0.603 |
| uits-greedy/ht-uits             | conditional         |        0.000 |   nan     |       0.000 |    0.176 |      0.160 |  nan     | nan     |
| uits-greedy/ht-uits             | informative-bands   |      nan     |   nan     |     nan     |    0.084 |    nan     |  nan     | nan     |
| uits-greedy/ht-uits             | informative-refusal |      nan     |     0.011 |     nan     |    0.072 |    nan     |  nan     | nan     |
| uits-greedy/ht-uits             | judge-seed          |      nan     |     0.010 |     nan     |    0.086 |    nan     |  nan     | nan     |
| uniform-betting                 | base                |      nan     |     0.086 |     nan     |    0.217 |    nan     |    0.623 |   1.000 |
| uniform-betting                 | conditional         |        0.000 |   nan     |       0.200 |    0.200 |      0.400 |  nan     | nan     |
| uniform-betting                 | informative-bands   |      nan     |   nan     |     nan     |    0.213 |    nan     |  nan     | nan     |
| uniform-betting                 | informative-refusal |      nan     |     0.087 |     nan     |    0.218 |    nan     |  nan     | nan     |
| uniform-betting                 | judge-seed          |      nan     |     0.087 |     nan     |    0.217 |    nan     |  nan     | nan     |
| uniform-hypergeom               | base                |      nan     |     0.086 |     nan     |    0.217 |    nan     |    0.649 |   1.000 |
| uniform-hypergeom               | conditional         |        0.000 |   nan     |       0.200 |    0.200 |      0.400 |  nan     | nan     |
| uniform-hypergeom               | informative-bands   |      nan     |   nan     |     nan     |    0.213 |    nan     |  nan     | nan     |
| uniform-hypergeom               | informative-refusal |      nan     |     0.087 |     nan     |    0.218 |    nan     |  nan     | nan     |
| uniform-hypergeom               | judge-seed          |      nan     |     0.087 |     nan     |    0.217 |    nan     |  nan     | nan     |

## 2. PPI++ coverage conditional on labeled positives (judged transcripts)

Primary regime (p <= 1%), all families:

| method        | K_lab      |   replicates |   coverage |
|:--------------|:-----------|-------------:|-----------:|
| cluster-ppi++ | K_lab = 0  |       143128 |     0.1118 |
| cluster-ppi++ | K_lab >= 1 |       151872 |     0.9679 |
| ppi++         | K_lab = 0  |       143128 |     0.0000 |
| ppi++         | K_lab >= 1 |       151872 |     0.9667 |

By family:

| method        | family              | K_lab      |   replicates |   coverage |
|:--------------|:--------------------|:-----------|-------------:|-----------:|
| cluster-ppi++ | base                | K_lab = 0  |        46771 |     0.1015 |
| cluster-ppi++ | base                | K_lab >= 1 |       133229 |     0.9327 |
| cluster-ppi++ | conditional         | K_lab = 0  |         9329 |     0.1777 |
| cluster-ppi++ | conditional         | K_lab >= 1 |        10671 |     0.9733 |
| cluster-ppi++ | informative-bands   | K_lab = 0  |         1946 |     0.1346 |
| cluster-ppi++ | informative-bands   | K_lab >= 1 |         3054 |     0.9555 |
| cluster-ppi++ | informative-refusal | K_lab = 0  |        45296 |     0.1039 |
| cluster-ppi++ | informative-refusal | K_lab >= 1 |        44704 |     0.9616 |
| cluster-ppi++ | judge-seed          | K_lab = 0  |        43201 |     0.1075 |
| cluster-ppi++ | judge-seed          | K_lab >= 1 |        46799 |     0.9737 |
| ppi++         | base                | K_lab = 0  |        46771 |     0.0000 |
| ppi++         | base                | K_lab >= 1 |       133229 |     0.9322 |
| ppi++         | conditional         | K_lab = 0  |         9329 |     0.0000 |
| ppi++         | conditional         | K_lab >= 1 |        10671 |     0.9814 |
| ppi++         | informative-bands   | K_lab = 0  |         1946 |     0.0000 |
| ppi++         | informative-bands   | K_lab >= 1 |         3054 |     0.9532 |
| ppi++         | informative-refusal | K_lab = 0  |        45296 |     0.0000 |
| ppi++         | informative-refusal | K_lab >= 1 |        44704 |     0.9580 |
| ppi++         | judge-seed          | K_lab = 0  |        43201 |     0.0000 |
| ppi++         | judge-seed          | K_lab >= 1 |        46799 |     0.9715 |

## 3. H' (sampled-not-censused strata), base family, first 50 replicates

With H' = 1 Fisher and Bonferroni both reduce to the exact single-stratum bound. The code has no fallback (exact min-plus convolution): 0 fallbacks.

| design      |   n |   share_H1 |   mean |
|:------------|----:|-----------:|-------:|
| min-upper   |  25 |      0.000 |  4.599 |
| min-upper   |  50 |      0.000 |  4.639 |
| min-upper   | 100 |      0.002 |  3.781 |
| min-upper   | 200 |      0.233 |  2.027 |
| min-upper   | 400 |      0.846 |  1.155 |
| neyman      |  25 |      0.078 |  4.129 |
| neyman      |  50 |      0.342 |  3.147 |
| neyman      | 100 |      0.744 |  1.838 |
| neyman      | 200 |      0.977 |  1.026 |
| neyman      | 400 |      1.000 |  1.000 |
| uits-greedy |  25 |      0.002 |  3.921 |
| uits-greedy |  50 |      0.006 |  3.773 |
| uits-greedy | 100 |      0.024 |  3.424 |
| uits-greedy | 200 |      0.070 |  3.003 |
| uits-greedy | 400 |      0.244 |  2.264 |

## 4. Regret (points of E[U]) of each fixed option vs the best of all 13, max over (p, sens/spec, rho), base family, E1

| option                          |    25 |    50 |   100 |   200 |   400 |   overall |
|:--------------------------------|------:|------:|------:|------:|------:|----------:|
| uniform/uniform-hypergeom       |  0.77 |  1.08 |  2.71 |  2.12 |  1.49 |      2.71 |
| min-upper/ht-uits               |  9.70 |  5.85 |  4.63 |  3.85 |  2.89 |      9.70 |
| min-upper/ht-bonferroni-exact   | 12.67 |  8.68 |  4.60 |  2.15 |  0.24 |     12.67 |
| min-upper/ht-betting-sidak      | 16.85 |  9.71 |  6.03 |  3.78 |  1.17 |     16.85 |
| min-upper/ht-fisher             | 20.83 | 10.46 |  5.14 |  2.02 |  0.37 |     20.83 |
| uits-greedy/ht-bonferroni-exact | 60.82 | 13.42 |  4.57 |  2.82 |  2.70 |     60.82 |
| uits-greedy/ht-fisher           | 71.32 | 21.06 |  6.04 |  3.69 |  3.05 |     71.32 |
| uits-greedy/ht-uits             | 73.99 | 16.95 |  5.82 |  4.46 |  4.39 |     73.99 |
| uits-greedy/ht-betting-sidak    | 78.12 | 18.65 |  5.71 |  4.44 |  3.58 |     78.12 |
| neyman/ht-bonferroni-exact      | 83.70 | 84.89 | 73.26 | 22.29 |  0.00 |     84.89 |
| neyman/ht-fisher                | 84.03 | 85.17 | 73.73 | 22.47 |  0.00 |     85.17 |
| neyman/ht-uits                  | 84.93 | 86.46 | 74.04 | 28.04 |  2.73 |     86.46 |
| neyman/ht-betting-sidak         | 85.48 | 87.01 | 74.17 | 26.69 |  0.94 |     87.01 |
