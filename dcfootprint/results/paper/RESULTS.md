# The paper's results tables

Written by `dcfootprint/experiments/paper_tables.py`. Shares are fractions of 1.


## 01_burden_by_state

| state | sites | GWh | carbon_kt | onsite_ML | offsite_ML | scarce_million_m3eq | scarce_offsite | it_mw | share_of_scarce |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Uttar Pradesh | 16 | 741 | 458 | 372 | 3,763 | 194 | 176 | 157 | 0.28 |
| Maharashtra | 37 | 2,858 | 2,227 | 1,728 | 7,818 | 170 | 114 | 618 | 0.246 |
| Tamil Nadu | 16 | 1,142 | 713 | 717 | 3,274 | 155 | 119 | 246 | 0.224 |
| Karnataka | 11 | 388 | 242 | 203 | 1,113 | 55.7 | 40.4 | 82.8 | 0.0805 |
| Haryana | 3 | 188 | 116 | 101 | 954 | 49.2 | 44.7 | 40.5 | 0.0711 |
| Telangana | 7 | 222 | 138 | 153 | 636 | 29.5 | 23.1 | 48.9 | 0.0426 |
| Delhi | 3 | 59.5 | 36.8 | 20.2 | 302 | 15.2 | 14.1 | 12 | 0.0219 |
| West Bengal | 6 | 164 | 150 | 105 | 587 | 11.1 | 10.9 | 35.5 | 0.016 |
| Bihar | 2 | 52.8 | 48.2 | 56.9 | 189 | 6.45 | 3.53 | 12.4 | 0.00931 |
| Punjab | 1 | 14.5 | 8.97 | 7.67 | 73.7 | 3.79 | 3.45 | 3.13 | 0.00548 |
| Gujarat | 2 | 24.5 | 19.1 | 9.31 | 66.9 | 1.63 | 0.975 | 5 | 0.00236 |
| Odisha | 1 | 8.35 | 7.62 | 4.91 | 29.9 | 0.58 | 0.558 | 1.8 | 0.000837 |

## 02_our_estimates_against_reports

| operator | period | it_mw | reported_GWh | reported_water_ML | electricity, assumed / reported | on-site water, assumed / reported | electricity, averages / reported | on-site water, averages / reported |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| nxtra | FY2024-25 | 138 | 772 | 201 | 1.12 | 4.02 | 0.824 | 1.8 |
| ctrls | FY2023-24 | 87 | 390 | 409 | 1.41 | 1.28 | 1.04 | 0.575 |
| stt gdc | FY2024-25 | 166 | 879 | 299 | 1.19 | 3.23 | 0.872 | 1.44 |

## 02b_measured_ratios

| who | period | it_mw | use_level | pue | onsite_L_per_IT_kWh |
| --- | --- | --- | --- | --- | --- |
| nxtra | FY2024-25 | 138 |  |  |  |
| ctrls | FY2023-24 | 87 | 0.339 | 1.5 | 1.58 |
| stt gdc | FY2024-25 | 166 | 0.355 | 1.71 | 0.58 |
| Indian operators with both energies |  | 253 | 0.35 | 1.64 | 0.914 |
| 770 EU data centres | 2023 | 3,739 | 0.316 | 1.36 | 0.601 |

## 02c_carbon_against_reports

| operator | period | reported_GWh | contracted_renewables | published_carbon_kt | covers | account_g_per_kWh | contracts left out / published | contracts at zero / published |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| nxtra | FY2024-25 | 772 | 0.32 | 382 | scope 2 | 727 | 1.47 | 1 |
| ctrls | FY2023-24 | 390 | 0.0023 | 280 | scope 1 and 2 | 729 | 1.01 | 1.01 |
| stt gdc | FY2024-25 | 879 | 0.589 | 268 | scope 1 and 2 | 681 | 2.23 | 0.918 |

## 03_three_regions

| region | sites | it_mw | TWh | carbon_Mt | g_per_kWh | onsite_L_per_kWh | offsite_L_per_kWh | scarce_Leq_per_kWh | scarce_million_m3eq | power_plants_share_of_scarce | onsite_litres_in_capped_months |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| India | 105 | 1,264 | 5.86 | 4.16 | 710 | 0.593 | 3.21 | 118 | 692 | 0.796 | 0.377 |
| US | 204 | 3,497 | 16.2 | 4.85 | 299 | 0.331 | 2.72 | 46 | 746 | 0.87 | 0.146 |
| EU | 21 | 3,739 | 14.1 | 3.31 | 235 | 0.442 | 2.25 | 9.13 | 129 | 0.811 | 0 |

## 04_what_each_number_reveals_india

| outcome | report | silent | supplying plants | plants' water use | reservoir rule |
| --- | --- | --- | --- | --- | --- |
| carbon | nothing | 1 | 0.946 | 0.946 | 0.946 |
| carbon | ratios | 0.949 | 0.892 | 0.892 | 0.892 |
| carbon | electricity | 0.258 | 0.094 | 0.094 | 0.094 |
| carbon | electricity and PUE | 0.258 | 0.0942 | 0.0942 | 0.0942 |
| carbon | on-site water | 0.868 | 0.804 | 0.804 | 0.804 |
| carbon | both totals | 0.257 | 0.0938 | 0.0938 | 0.0938 |
| on-site water | nothing | 1 | 1 | 1 | 1 |
| on-site water | ratios | 0.523 | 0.523 | 0.523 | 0.523 |
| on-site water | electricity | 0.873 | 0.873 | 0.873 | 0.873 |
| on-site water | electricity and PUE | 0.855 | 0.855 | 0.855 | 0.855 |
| on-site water | on-site water | 0.0551 | 0.0551 | 0.0551 | 0.0551 |
| on-site water | both totals | 0.0553 | 0.0553 | 0.0553 | 0.0553 |
| total water | nothing | 1 | 0.935 | 0.908 | 0.825 |
| total water | ratios | 0.953 | 0.885 | 0.857 | 0.768 |
| total water | electricity | 0.608 | 0.484 | 0.413 | 0.224 |
| total water | electricity and PUE | 0.606 | 0.481 | 0.411 | 0.22 |
| total water | on-site water | 0.814 | 0.732 | 0.691 | 0.582 |
| total water | both totals | 0.567 | 0.428 | 0.331 | 0.0693 |
| scarce water | nothing | 1 | 0.789 | 0.771 | 0.698 |
| scarce water | ratios | 0.954 | 0.734 | 0.714 | 0.635 |
| scarce water | electricity | 0.732 | 0.44 | 0.394 | 0.24 |
| scarce water | electricity and PUE | 0.729 | 0.437 | 0.39 | 0.235 |
| scarce water | on-site water | 0.83 | 0.581 | 0.553 | 0.452 |
| scarce water | both totals | 0.669 | 0.353 | 0.283 | 0.0552 |

## 04b_what_each_number_reveals_us

| outcome | report | silent | supplying plants | plants' water use | reservoir rule |
| --- | --- | --- | --- | --- | --- |
| carbon | nothing | 1 | 1 | 1 | 1 |
| carbon | ratios | 0.943 | 0.943 | 0.943 | 0.943 |
| carbon | electricity | 0.099 | 0.099 | 0.099 | 0.099 |
| carbon | electricity and PUE | 0.0991 | 0.0991 | 0.0991 | 0.0991 |
| carbon | on-site water | 0.887 | 0.887 | 0.887 | 0.887 |
| carbon | both totals | 0.0988 | 0.0988 | 0.0988 | 0.0988 |
| on-site water | nothing | 1 | 1 | 1 | 1 |
| on-site water | ratios | 0.481 | 0.481 | 0.481 | 0.481 |
| on-site water | electricity | 0.894 | 0.894 | 0.894 | 0.894 |
| on-site water | electricity and PUE | 0.88 | 0.88 | 0.88 | 0.88 |
| on-site water | on-site water | 0.0506 | 0.0506 | 0.0506 | 0.0506 |
| on-site water | both totals | 0.0506 | 0.0506 | 0.0506 | 0.0506 |
| total water | nothing | 1 | 1 | 0.991 | 0.663 |
| total water | ratios | 0.955 | 0.955 | 0.945 | 0.603 |
| total water | electricity | 0.734 | 0.734 | 0.716 | 0.213 |
| total water | electricity and PUE | 0.732 | 0.732 | 0.714 | 0.21 |
| total water | on-site water | 0.85 | 0.85 | 0.836 | 0.466 |
| total water | both totals | 0.667 | 0.667 | 0.628 | 0.0542 |
| scarce water | nothing | 1 | 1 | 0.979 | 0.815 |
| scarce water | ratios | 0.939 | 0.939 | 0.917 | 0.741 |
| scarce water | electricity | 0.61 | 0.61 | 0.566 | 0.267 |
| scarce water | electricity and PUE | 0.607 | 0.607 | 0.563 | 0.263 |
| scarce water | on-site water | 0.805 | 0.805 | 0.776 | 0.57 |
| scarce water | both totals | 0.53 | 0.53 | 0.466 | 0.066 |

## 04c_one_site_as_an_example

| site | it_mw | it reports | carbon, kt, from | carbon, kt, to | carbon, kt, range left | on-site water, million L, from | on-site water, million L, to | on-site water, million L, range left | scarce water, million m3-eq, from | scarce water, million m3-eq, to | scarce water, million m3-eq, range left |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| in-nxtra-kolkata-kol1 | 10 | nothing | 23.1 | 60.3 | 1 | 7.56 | 47.2 | 1 | 1.57 | 5.51 | 1 |
| in-nxtra-kolkata-kol1 | 10 | ratios | 24.1 | 60.4 | 0.975 | 17.4 | 40.2 | 0.575 | 1.64 | 5.55 | 0.993 |
| in-nxtra-kolkata-kol1 | 10 | electricity | 32.5 | 44.1 | 0.312 | 8.17 | 42.3 | 0.863 | 1.98 | 4.78 | 0.712 |
| in-nxtra-kolkata-kol1 | 10 | electricity and PUE | 32.5 | 44.1 | 0.313 | 7.99 | 40.4 | 0.818 | 1.98 | 4.78 | 0.712 |
| in-nxtra-kolkata-kol1 | 10 | on-site water | 25.6 | 57.8 | 0.867 | 26.2 | 28.5 | 0.058 | 1.71 | 5.31 | 0.916 |
| in-nxtra-kolkata-kol1 | 10 | both totals | 32.5 | 44.1 | 0.312 | 26.2 | 28.5 | 0.0579 | 1.98 | 4.78 | 0.712 |
| in-nxtra-kolkata-kol1 | 10 | both totals, and which plants supply it | 40.6 | 44.1 | 0.0947 | 26.2 | 28.5 | 0.0579 | 2.65 | 3.79 | 0.29 |
| in-nxtra-kolkata-kol1 | 10 | both totals, and the whole grid side | 40.6 | 44.1 | 0.0947 | 26.2 | 28.5 | 0.0579 | 3 | 3.26 | 0.0655 |

## 05_size_limits

| limit_mw | India sites | India share_of_sites | India power | India carbon | India onsite | India scarce | US sites | US share_of_sites | US power | US carbon | US onsite | US scarce |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0.3 | 103 | 0.981 | 1 | 1 | 1 | 1 | 203 | 0.995 | 1 | 1 | 1 | 1 |
| 0.5 | 100 | 0.952 | 0.999 | 0.999 | 0.999 | 0.998 | 199 | 0.975 | 0.999 | 0.999 | 0.999 | 1 |
| 1 | 95 | 0.905 | 0.996 | 0.996 | 0.996 | 0.995 | 186 | 0.912 | 0.997 | 0.996 | 0.997 | 0.999 |
| 2 | 88 | 0.838 | 0.988 | 0.988 | 0.99 | 0.985 | 169 | 0.828 | 0.99 | 0.988 | 0.99 | 0.997 |
| 5 | 60 | 0.571 | 0.912 | 0.914 | 0.916 | 0.895 | 132 | 0.647 | 0.959 | 0.954 | 0.959 | 0.96 |
| 10 | 45 | 0.429 | 0.825 | 0.825 | 0.825 | 0.811 | 90 | 0.441 | 0.879 | 0.869 | 0.878 | 0.867 |
| 25 | 13 | 0.124 | 0.377 | 0.391 | 0.382 | 0.278 | 47 | 0.23 | 0.668 | 0.646 | 0.668 | 0.678 |
| 50 | 2 | 0.019 | 0.0911 | 0.0999 | 0.0891 | 0.0398 | 19 | 0.0931 | 0.386 | 0.366 | 0.385 | 0.368 |
| 75 | 0 | 0 | 0 | 0 | 0 | 0 | 6 | 0.0294 | 0.156 | 0.147 | 0.155 | 0.142 |
| 100 | 0 | 0 | 0 | 0 | 0 | 0 | 2 | 0.0098 | 0.0669 | 0.0751 | 0.0656 | 0.0366 |

## 05b_eu_size_check

| limit_mw | sites | share_of_sites | power_at_least | power_at_most |
| --- | --- | --- | --- | --- |
| 2 | 272 | 0.39 | 0.85 | 0.929 |

## 06_site_company_state_country

| published | India | US | India, a company's sites alike | US, a company's sites alike |
| --- | --- | --- | --- | --- |
| nothing | 0.245 | 0.243 | 0.247 | 0.243 |
| country totals | 0.243 | 0.241 | 0.238 | 0.239 |
| state totals | 0.22 | 0.212 | 0.215 | 0.207 |
| company totals | 0.192 | 0.148 | 0.132 | 0.101 |
| each site | 0 | 0 | 0 | 0 |

## 06b_does_the_place_matter

| what is known of its place | India, carbon | India, scarce water | US, carbon | US, scarce water |
| --- | --- | --- | --- | --- |
| country | 0.117 | 0.518 | 0.189 | 0.989 |
| state | 1.08e-16 | 0.0154 | 0.00935 | 0.0799 |
| town | 8.41e-17 | 0.0142 | 0.00244 | 0.0152 |

## 07_states_by_grid_reading

| state | own state | regional grid | national grid | own state, L-eq per kWh | regional grid, L-eq per kWh | national grid, L-eq per kWh |
| --- | --- | --- | --- | --- | --- | --- |
| Uttar Pradesh | 0.243 | 0.28 | 0.126 | 177 | 261 | 129 |
| Maharashtra | 0.204 | 0.246 | 0.471 | 38.6 | 59.6 | 125 |
| Tamil Nadu | 0.293 | 0.224 | 0.206 | 139 | 136 | 137 |
| Karnataka | 0.0929 | 0.0805 | 0.074 | 130 | 143 | 145 |
| Haryana | 0.0583 | 0.0711 | 0.0321 | 168 | 262 | 130 |
| Telangana | 0.0594 | 0.0426 | 0.0392 | 145 | 133 | 134 |
| Delhi | 0.00517 | 0.0219 | 0.00962 | 47.1 | 255 | 123 |
| West Bengal | 0.0146 | 0.016 | 0.0229 | 48.3 | 67.6 | 106 |
| Bihar | 0.0207 | 0.00931 | 0.0112 | 212 | 122 | 161 |
| Punjab | 0.00695 | 0.00548 | 0.00247 | 259 | 261 | 129 |
| Gujarat | 0.00234 | 0.00236 | 0.00426 | 51.8 | 66.7 | 132 |
| Odisha | 0.00074 | 0.000837 | 0.00119 | 48 | 69.4 | 108 |

## 08_right_sites_first

| region | burden | sizes | report | right_sites, grid silent | reached, grid silent | right_state_first, grid silent | right_sites, grid settled | reached, grid settled | right_state_first, grid settled |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| India | scarce water | known | nothing | 0.625 | 0.864 | 0.57 | 0.768 | 0.951 | 0.852 |
| India | scarce water | known | ratios | 0.638 | 0.873 | 0.568 | 0.785 | 0.959 | 0.867 |
| India | scarce water | known | electricity | 0.722 | 0.913 | 0.563 | 0.911 | 0.993 | 0.962 |
| India | scarce water | known | electricity and PUE | 0.723 | 0.914 | 0.565 | 0.914 | 0.994 | 0.961 |
| India | scarce water | known | on-site water | 0.677 | 0.893 | 0.566 | 0.841 | 0.977 | 0.901 |
| India | scarce water | known | both totals | 0.747 | 0.92 | 0.563 | 1 | 1 | 1 |
| India | carbon | known | nothing | 0.732 | 0.939 | 1 | 0.759 | 0.952 | 1 |
| India | carbon | known | ratios | 0.75 | 0.947 | 1 | 0.773 | 0.958 | 1 |
| India | carbon | known | electricity | 0.899 | 0.989 | 1 | 1 | 1 | 1 |
| India | carbon | known | electricity and PUE | 0.899 | 0.989 | 1 | 1 | 1 | 1 |
| India | carbon | known | on-site water | 0.762 | 0.953 | 1 | 0.788 | 0.963 | 1 |
| India | carbon | known | both totals | 0.899 | 0.989 | 1 | 1 | 1 | 1 |
| India | scarce water | as uncertain as in our first list | nothing | 0.474 | 0.742 | 0.439 | 0.572 | 0.817 | 0.715 |
| India | scarce water | as uncertain as in our first list | ratios | 0.485 | 0.752 | 0.442 | 0.585 | 0.827 | 0.721 |
| India | scarce water | as uncertain as in our first list | electricity | 0.722 | 0.913 | 0.563 | 0.911 | 0.993 | 0.962 |
| India | scarce water | as uncertain as in our first list | electricity and PUE | 0.723 | 0.914 | 0.565 | 0.914 | 0.994 | 0.961 |
| India | scarce water | as uncertain as in our first list | on-site water | 0.677 | 0.893 | 0.566 | 0.841 | 0.977 | 0.901 |
| India | scarce water | as uncertain as in our first list | both totals | 0.747 | 0.92 | 0.563 | 1 | 1 | 1 |
| US | scarce water | known | nothing | 0.873 | 0.981 | 0.891 | 0.877 | 0.983 | 0.899 |
| US | scarce water | known | ratios | 0.877 | 0.983 | 0.891 | 0.886 | 0.985 | 0.908 |
| US | scarce water | known | electricity | 0.927 | 0.994 | 0.892 | 0.948 | 0.997 | 0.966 |
| US | scarce water | known | electricity and PUE | 0.927 | 0.994 | 0.893 | 0.949 | 0.997 | 0.968 |
| US | scarce water | known | on-site water | 0.894 | 0.987 | 0.891 | 0.907 | 0.99 | 0.928 |
| US | scarce water | known | both totals | 0.946 | 0.996 | 0.895 | 1 | 1 | 1 |
| US | carbon | known | nothing | 0.709 | 0.937 | 1 | 0.709 | 0.937 | 1 |
| US | carbon | known | ratios | 0.73 | 0.945 | 1 | 0.73 | 0.945 | 1 |
| US | carbon | known | electricity | 1 | 1 | 1 | 1 | 1 | 1 |
| US | carbon | known | electricity and PUE | 1 | 1 | 1 | 1 | 1 | 1 |
| US | carbon | known | on-site water | 0.743 | 0.95 | 1 | 0.743 | 0.95 | 1 |
| US | carbon | known | both totals | 1 | 1 | 1 | 1 | 1 | 1 |

## 08b_where_to_build

| state | own state, g CO2 per kWh | own state, L-eq per kWh | regional grid, g CO2 per kWh | regional grid, L-eq per kWh | national grid, g CO2 per kWh | national grid, L-eq per kWh |
| --- | --- | --- | --- | --- | --- | --- |
| Maharashtra | 755 | 37.5 | 779 | 58.6 | 719 | 124 |
| West Bengal | 920 | 48.2 | 913 | 67.5 | 719 | 106 |
| Odisha | 865 | 48 | 913 | 69.4 | 719 | 108 |
| Gujarat | 550 | 62.6 | 779 | 77.6 | 719 | 143 |
| Bihar | 962 | 182 | 913 | 92.2 | 719 | 131 |
| Telangana | 819 | 140 | 624 | 128 | 719 | 129 |
| Tamil Nadu | 588 | 138 | 624 | 135 | 719 | 137 |
| Karnataka | 449 | 130 | 624 | 144 | 719 | 146 |
| Punjab | 796 | 259 | 618 | 261 | 719 | 129 |
| Haryana | 906 | 168 | 618 | 262 | 719 | 130 |
| Delhi | 354 | 54.1 | 618 | 262 | 719 | 130 |
| Uttar Pradesh | 901 | 178 | 618 | 262 | 719 | 130 |

## 08c_cooling_or_power

| supplying plants | reservoirs | cooling | cooling's share, all sites | sites | sites where cooling is more than half |
| --- | --- | --- | --- | --- | --- |
| own state | counted | as in the account | 0.261 | 105 | 31 |
| own state | not counted | as in the account | 0.319 | 105 | 40 |
| regional grid | counted | as in the account | 0.204 | 105 | 0 |
| regional grid | not counted | as in the account | 0.314 | 105 | 7 |
| national grid | counted | as in the account | 0.186 | 105 | 0 |
| national grid | not counted | as in the account | 0.286 | 105 | 1 |
| regional grid | counted | cooling towers at every site | 0.289 | 105 | 2 |

## 08d_what_to_fix_at_a_site

| region | report | grid silent | grid settled | sites where cooling really leads |
| --- | --- | --- | --- | --- |
| India | nothing | 0.921 | 0.943 | 0.0792 |
| India | ratios | 0.923 | 1 | 0.0792 |
| India | both totals | 0.923 | 1 | 0.0792 |
| US | nothing | 0.98 | 0.981 | 0.023 |
| US | ratios | 0.988 | 1 | 0.023 |
| US | both totals | 0.988 | 1 | 0.023 |

## 08e_moving_load

| region | who shares | share that can move | scarce water saved % | carbon saved % | litres saved % | scarce water saved, million m3-eq |
| --- | --- | --- | --- | --- | --- | --- |
| India | an operator's own sites | 0.1 | 5.07 | 0.0364 | -0.265 | 35.1 |
| India | an operator's own sites | 0.2 | 10 | 0.0212 | -0.422 | 69.5 |
| India | an operator's own sites | 0.4 | 19.6 | -0.217 | -0.438 | 135 |
| India | an operator's own sites | 1 | 45.9 | -2.13 | 2.22 | 318 |
| India | all sites (upper limit) | 0.1 | 6.57 | 0.499 | -0.599 | 45.5 |
| India | all sites (upper limit) | 0.2 | 12.9 | 0.769 | -1.08 | 89.2 |
| India | all sites (upper limit) | 0.4 | 25 | 0.572 | -1.06 | 173 |
| India | all sites (upper limit) | 1 | 58.4 | -2.36 | 4.07 | 404 |
| US | an operator's own sites | 0.1 | 5.02 | 0.865 | 1.27 | 37.4 |
| US | an operator's own sites | 0.2 | 10 | 1.56 | 2.63 | 74.6 |
| US | an operator's own sites | 0.4 | 20 | 2.45 | 5.82 | 149 |
| US | an operator's own sites | 1 | 42.5 | 4.22 | 13.7 | 317 |
| US | all sites (upper limit) | 0.1 | 9.27 | 2.39 | 1.91 | 69.1 |
| US | all sites (upper limit) | 0.2 | 18.5 | 4.27 | 5.18 | 138 |
| US | all sites (upper limit) | 0.4 | 37.2 | 6.83 | 13.3 | 278 |
| US | all sites (upper limit) | 1 | 91.1 | 6.15 | 38.6 | 680 |
| EU | all countries (upper limit) | 0.1 | 6.14 | 8.01 | -4.38 | 7.89 |
| EU | all countries (upper limit) | 0.2 | 12.7 | 15.3 | -6 | 16.3 |
| EU | all countries (upper limit) | 0.4 | 22.7 | 29.4 | -7.93 | 29.2 |
| EU | all countries (upper limit) | 1 | 40.7 | 74.1 | -18.6 | 52.3 |

## 08f_moving_load_by_month

| region | city | state | month 1 | month 2 | month 3 | month 4 | month 5 | month 6 | month 7 | month 8 | month 9 | month 10 | month 11 | month 12 | year | g CO2 per kWh of computing |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| India | Navi Mumbai | Maharashtra | 109 | 199 | 199 | 199 | 200 | 40.1 | 10.4 | 10.1 | 10.9 | 33.3 | 34.7 | 95.7 | 94.7 | 1,228 |
| India | Chennai | Tamil Nadu | 233 | 253 | 279 | 243 | 96.2 | 103 | 294 | 406 | 375 | 231 | 44.3 | 56.5 | 218 | 998 |
| India | Noida | Uttar Pradesh | 655 | 663 | 489 | 756 | 968 | 130 | 79.5 | 25.2 | 17 | 357 | 296 | 678 | 426 | 1,011 |
| India | Bengaluru | Karnataka | 219 | 238 | 265 | 227 | 179 | 177 | 324 | 419 | 397 | 234 | 45 | 57.8 | 232 | 1,009 |
| India | Hyderabad | Telangana | 145 | 163 | 186 | 146 | 95.5 | 103 | 342 | 434 | 412 | 335 | 59.3 | 71.5 | 208 | 977 |
| India | Kolkata | West Bengal | 180 | 275 | 269 | 216 | 149 | 18.9 | 2.29 | 1.64 | 1.88 | 3.53 | 12.8 | 167 | 108 | 1,454 |
| India | Manesar | Haryana | 644 | 651 | 481 | 746 | 956 | 129 | 77.9 | 24.7 | 16.6 | 350 | 290 | 666 | 419 | 989 |
| US | Santa Clara | California | 6.91 | 6.25 | 6.13 | 19.8 | 85 | 450 | 426 | 337 | 147 | 52.6 | 58.1 | 34.1 | 136 | 291 |
| US | Hillsboro | Oregon | 46.3 | 39.7 | 37.9 | 40.2 | 45.1 | 58.4 | 76 | 114 | 116 | 84.6 | 52.4 | 44 | 63 | 435 |
| US | West Jordan | Utah | 47.3 | 40.4 | 38.1 | 40.5 | 45.4 | 59.9 | 128 | 164 | 144 | 88.3 | 55.8 | 46 | 75 | 435 |
| US | Plano | Texas | 9.55 | 12 | 7.12 | 9.8 | 10.7 | 14.5 | 15.4 | 20.4 | 17.3 | 12 | 7.95 | 8.88 | 12.1 | 507 |
| US | Sterling | Virginia | 2.02 | 1.81 | 1.7 | 1.85 | 2.72 | 2.88 | 4.55 | 6.25 | 6.23 | 5.11 | 3.51 | 2.07 | 3.4 | 453 |
| US | Quincy | Washington | 46.3 | 39.7 | 37.9 | 40.2 | 45.1 | 58.4 | 76 | 114 | 116 | 84.6 | 52.4 | 44 | 63 | 435 |
| US | Aurora | Illinois | 2.28 | 2.22 | 1.91 | 1.9 | 2.19 | 3.23 | 4.11 | 5.91 | 6.49 | 5.74 | 4.76 | 3.26 | 3.67 | 643 |

## 08g_moving_load_other_assumptions

| region | changed | scarce water saved % | carbon saved % | litres saved % | scarce water saved, million m3-eq | highest water debt of a basin, m3 |
| --- | --- | --- | --- | --- | --- | --- |
| India | as in the table above | 5.07 | 0.0364 | -0.265 | 35.1 |  |
| India | power really from the own state | 5.83 | -0.301 | 0.258 | 31.5 |  |
| India | power really from the national grid | 1.22 | 0 | -0.025 | 9.28 |  |
| India | the extra power comes from coal and gas plants alone | 4.45 | -0.0209 | 0.0699 | 25.3 |  |
| India | planned on last year's grid | 4.78 | 0.25 | -0.865 | 33.1 |  |
| India | moving costs 15% more computing | 4.67 | -0.851 | -1.24 | 32.3 |  |
| India | every job that moves is computed twice | 2.4 | -5.88 | -6.73 | 16.6 |  |
| India | every site runs at 15% | 5.08 | 0.0604 | -0.369 | 16 |  |
| India | every site runs at 55% | 4.96 | -0.0236 | -0.167 | 57.2 |  |
| India | sites may fill up to 65% | 5.04 | 0.0199 | -0.212 | 34.9 |  |
| India | sites may fill up to 80% | 5.07 | 0.0344 | -0.241 | 35.1 |  |
| India | sites may fill up to 100% | 5.08 | 0.0381 | -0.289 | 35.1 |  |
| India | no site takes more than 50% on top of its own | 4.91 | -0.0422 | -0.134 | 34 |  |
| India | no site takes more than 25% on top of its own | 4.73 | -0.143 | 0.0799 | 32.8 |  |
| India | no site takes more than 10% on top of its own | 4.35 | -0.316 | 0.408 | 30.1 |  |
| India | the 26 sites above over-used groundwater take none | 4.94 | -0.111 | -0.354 | 34.2 |  |
| India | the 45 sites above groundwater that is 70% used or more take none | 4.94 | -0.39 | 0.626 | 34.2 |  |
| India | all sites, the simple rule | 6.57 | 0.5 |  |  | 312,612 |
| India | all sites, the Lyapunov controller, V = 0.01 | 6.4 | 0.48 |  |  | 312,612 |
| India | all sites, the Lyapunov controller, V = 1 | 6.4 | 0.48 |  |  | 312,612 |
| India | all sites, the Lyapunov controller, V = 100 | 6.43 | 0.6 |  |  | 312,612 |
| India | all sites, a perfect plan | 6.57 | 0.5 |  |  | 312,612 |
| US | as in the table above | 5.02 | 0.865 | 1.27 | 37.4 |  |
| US | the extra power comes from coal and gas plants alone | 4.2 | 0.78 | 0.641 | 24.7 |  |
| US | planned on last year's grid | 5.01 | 0.809 | 1.11 | 37.4 |  |
| US | moving costs 15% more computing | 4.85 | 0.142 | 0.608 | 36.2 |  |
| US | every job that moves is computed twice | 3.92 | -3.95 | -3.15 | 29.2 |  |
| US | every site runs at 15% | 5.05 | 0.943 | 1.24 | 17.1 |  |
| US | every site runs at 55% | 5 | 0.721 | 1.34 | 62.1 |  |
| US | sites may fill up to 65% | 5 | 0.792 | 1.32 | 37.3 |  |
| US | sites may fill up to 80% | 5.01 | 0.836 | 1.29 | 37.4 |  |
| US | sites may fill up to 100% | 5.03 | 0.892 | 1.25 | 37.5 |  |
| US | no site takes more than 50% on top of its own | 5 | 0.659 | 1.38 | 37.3 |  |
| US | no site takes more than 25% on top of its own | 4.69 | 0.479 | 1.55 | 35 |  |
| US | no site takes more than 10% on top of its own | 3.85 | 0.205 | 1.19 | 28.7 |  |
| US | all sites, the simple rule | 9.27 | 2.39 |  |  | 314,402 |
| US | all sites, the Lyapunov controller, V = 0.01 | 9.27 | 2.39 |  |  | 314,402 |
| US | all sites, the Lyapunov controller, V = 1 | 9.27 | 2.39 |  |  | 314,402 |
| US | all sites, the Lyapunov controller, V = 100 | 9.27 | 2.39 |  |  | 314,402 |
| US | all sites, a perfect plan | 9.27 | 2.39 |  |  | 314,402 |

## 08h_what_must_be_known_to_move_load

| region | who shares | a planner knows | scarce water saved % | 5th percentile | 95th percentile | draws in which it backfires | share of the best plan |
| --- | --- | --- | --- | --- | --- | --- | --- |
| India | own sites | nothing | 4.04 | 1.11 | 6.05 | 0 | 0.856 |
| India | own sites | ratios | 4.36 | 1.52 | 6.31 | 0 | 0.923 |
| India | own sites | both totals | 4.23 | 1.29 | 6.24 | 0 | 0.895 |
| India | own sites | grid side | 4.35 | 1.25 | 6.72 | 0 | 0.92 |
| India | own sites | ratios and grid side | 4.72 | 1.86 | 7.03 | 0 | 1 |
| India | one pool | nothing | 5.22 | 1.57 | 7.42 | 0 | 0.857 |
| India | one pool | ratios | 5.63 | 2.28 | 7.77 | 0 | 0.925 |
| India | one pool | both totals | 5.35 | 1.8 | 7.54 | 0 | 0.879 |
| India | one pool | grid side | 5.62 | 1.64 | 8.51 | 0 | 0.924 |
| India | one pool | ratios and grid side | 6.09 | 2.71 | 8.63 | 0 | 1 |
| US | own sites | nothing | 4.97 | 4.45 | 5.42 | 0 | 0.985 |
| US | own sites | ratios | 5.03 | 4.53 | 5.47 | 0 | 0.997 |
| US | own sites | both totals | 5.01 | 4.51 | 5.44 | 0 | 0.993 |
| US | own sites | grid side | 4.98 | 4.49 | 5.43 | 0 | 0.987 |
| US | own sites | ratios and grid side | 5.04 | 4.57 | 5.48 | 0 | 1 |
| US | one pool | nothing | 9.67 | 9.59 | 9.73 | 0 | 0.997 |
| US | one pool | ratios | 9.69 | 9.62 | 9.75 | 0 | 1 |
| US | one pool | both totals | 9.68 | 9.61 | 9.74 | 0 | 0.999 |
| US | one pool | grid side | 9.67 | 9.61 | 9.73 | 0 | 0.998 |
| US | one pool | ratios and grid side | 9.69 | 9.64 | 9.75 | 0 | 1 |

## 08i_rules_compared

| region | a rule that looks at | own sites, 10%: scarce water saved % | own sites, 10%: carbon saved % | own sites, 10%: litres saved % | all sites, 10%: scarce water saved % | all sites, 10%: carbon saved % | all sites, 10%: litres saved % | own sites, everything: scarce water saved % | own sites, everything: carbon saved % | own sites, everything: litres saved % | all sites, everything: scarce water saved % | all sites, everything: carbon saved % | all sites, everything: litres saved % |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| India | scarce water and carbon (the paper's rule) | 5.07 | 0.0364 | -0.265 | 6.57 | 0.499 | -0.599 | 45.9 | -2.13 | 2.22 | 58.4 | -2.36 | 4.07 |
| India | carbon | -8.17 | 1.24 | -1.5 | -7.62 | 2.01 | -1.5 | -50.2 | 10.6 | -8.33 | -66.1 | 13.7 | -11.8 |
| India | cooling water in litres (WUE) | -8.36 | 0.643 | -0.962 | -2.24 | -0.25 | -0.629 | -30.6 | 2 | -3.19 | -48.9 | 1.13 | -7.56 |
| India | litres | 2.99 | -0.197 | 1.41 | 2.83 | -0.424 | 1.85 | 32.2 | -2.56 | 13.1 | 41.3 | -4.21 | 16.1 |
| India | litres and carbon | -0.854 | 0.842 | 0.872 | -2.41 | 1.9 | 0.532 | 1.52 | 5.64 | 8.7 | -4.4 | 9.24 | 9.02 |
| India | litres by the site's own yearly scarcity, and carbon | 2.07 | -0.973 | 0.0533 | 5.54 | -1.14 | 0.754 | 24.1 | -3.59 | 8.65 | 28.4 | -2.87 | 9.89 |
| India | the power plants' scarce water and carbon, 29 to 71 | 3.48 | 0.488 | -0.667 | 3.58 | 1.31 | -1.35 | 36 | 1.27 | 1.85 | 39.6 | 3.49 | 0.846 |
| India | scarce water | 5.38 | -0.87 | 0.362 | 7.04 | -1.03 | 0.261 | 47.2 | -6.09 | 6.61 | 60.1 | -7.52 | 10.9 |
| India | without the months | 4.2 | -0.789 | 1.07 | 5.83 | -0.742 | 1.16 | 40 | -7.46 | 10.4 | 49.8 | -8.32 | 12.1 |
| India | without the power plants' water | 2.97 | 0.602 | -1.49 | 4.67 | 1.15 | -1.4 | 15 | 3.24 | -8.01 | 20.8 | 3.3 | -9.34 |
| India | without the cooling water | 4.64 | -0.141 | -0.271 | 4.69 | 0.648 | -0.801 | 44.3 | -2.93 | 3.44 | 50.6 | -1.31 | 3.65 |
| India | without reservoir evaporation | 3.6 | 0.429 | -0.449 | 4.66 | 0.89 | -0.792 | 35.7 | 0.535 | 0.351 | 46.3 | 0.354 | 2.43 |
| India | scarce water and carbon, weighted 29 to 71 | 4.26 | 0.579 | -1.28 | 5.64 | 1.08 | -1.34 | 40.3 | 1.35 | -1.43 | 51.3 | 1.93 | -1.03 |
| India | scarce water and carbon, weighted 10 to 90 | 2.67 | 0.921 | -1.47 | 2.06 | 1.72 | -1.13 | 3.6 | 8.33 | -5.35 | 2.53 | 11.2 | -6.78 |
| US | scarce water and carbon (the paper's rule) | 5.02 | 0.865 | 1.27 | 9.27 | 2.39 | 1.91 | 42.5 | 4.22 | 13.7 | 91.1 | 6.15 | 38.6 |
| US | carbon | -4.1 | 2.04 | -1.02 | -6.48 | 4.14 | -0.427 | -11.9 | 13.5 | -14.8 | -18 | 25.4 | -21.5 |
| US | cooling water in litres (WUE) | -4.33 | -0.0899 | -2.24 | -3.2 | -0.175 | -4.91 | -17.1 | 0.376 | -20.4 | -45.2 | 6.17 | -41.6 |
| US | litres | 2.17 | -0.144 | 4.28 | 8.92 | -1.11 | 6.55 | 13.7 | -3.98 | 38.1 | 92.8 | -11.9 | 55.9 |
| US | litres and carbon | 1.32 | 0.526 | 4.07 | 9.33 | 0.521 | 6.01 | -8.5 | 4.25 | 35.1 | 20.1 | 7.74 | 48.8 |
| US | litres by the site's own yearly scarcity, and carbon | -2.29 | 1.75 | 0.0253 | -1.95 | 3.55 | 0.151 | -2.58 | 12.4 | -3.93 | 14.3 | 23.5 | 0.65 |
| US | the power plants' scarce water and carbon, 29 to 71 | 3.31 | 1.57 | -0.647 | 7.46 | 3.13 | -0.403 | 25.9 | 11.1 | -7.57 | 61.4 | 19.7 | -3.12 |
| US | scarce water | 5.28 | -0.652 | 1.94 | 9.73 | 0.104 | 5.23 | 45 | -5.28 | 18 | 95.9 | -11.7 | 51.8 |
| US | without the months | 4.93 | 0.381 | 1.16 | 9.58 | 1.46 | 3.19 | 42.3 | 0.016 | 14.3 | 93 | -3 | 51.5 |
| US | without the power plants' water | 3.01 | 1.36 | -2.66 | 6.13 | 3.17 | -2.35 | 26.1 | 8.94 | -21.2 | 63.6 | 16.6 | -18.6 |
| US | without the cooling water | 4.99 | 0.892 | 1.4 | 9.25 | 2.4 | 2.04 | 42.4 | 4.11 | 15.4 | 91.5 | 5.55 | 41 |
| US | without reservoir evaporation | 4.68 | 0.985 | 1.15 | 8.38 | 2.81 | 1.34 | 41.1 | 4.2 | 14.3 | 86 | 7.77 | 39.1 |
| US | scarce water and carbon, weighted 29 to 71 | 4.38 | 1.29 | -0.394 | 8.87 | 2.65 | 0.518 | 36.6 | 8.41 | 1.46 | 77.5 | 15.2 | 15.2 |
| US | scarce water and carbon, weighted 10 to 90 | 2.43 | 1.71 | -1.32 | 6.6 | 3.3 | -0.747 | 19.8 | 12 | -12.7 | 49.9 | 21.4 | -6.37 |
| EU | scarce water and carbon (the paper's rule) |  |  |  | 6.14 | 8.01 | -4.38 |  |  |  | 40.7 | 74.1 | -18.6 |
| EU | carbon |  |  |  | 1 | 8.51 | -8.94 |  |  |  | 3.82 | 82.3 | -32.1 |
| EU | cooling water in litres (WUE) |  |  |  | 3.7 | 6.13 | -4.11 |  |  |  | 8.91 | 65.4 | -36.8 |
| EU | litres |  |  |  | 8.27 | 2.44 | 6.64 |  |  |  | 36.3 | -34.7 | 35.9 |
| EU | litres and carbon |  |  |  | 8.02 | 4.03 | 5.75 |  |  |  | 19.1 | 73 | -3.9 |
| EU | litres by the site's own yearly scarcity, and carbon |  |  |  | 6.2 | 6.74 | -0.973 |  |  |  | 22.6 | 77.2 | -17.5 |
| EU | the power plants' scarce water and carbon, 29 to 71 |  |  |  | 5.64 | 8.17 | -5.2 |  |  |  | 16.1 | 81.5 | -25.6 |
| EU | scarce water |  |  |  | 8.63 | -2.09 | 5.74 |  |  |  | 67.6 | 5.23 | 20.5 |
| EU | without the months |  |  |  | 1.39 | 8.35 | -8.67 |  |  |  | 4.46 | 82 | -31.7 |
| EU | without the power plants' water |  |  |  | 4.05 | 8.3 | -9.34 |  |  |  | 13.6 | 81.6 | -35.6 |
| EU | without the cooling water |  |  |  | 6.34 | 7.89 | -3.41 |  |  |  | 43.9 | 71.3 | -17.1 |
| EU | without reservoir evaporation |  |  |  | 3.88 | 8.29 | -10.2 |  |  |  | 39.4 | 70.5 | -29.4 |
| EU | scarce water and carbon, weighted 29 to 71 |  |  |  | 5.64 | 8.17 | -5.2 |  |  |  | 20 | 80.8 | -24.7 |
| EU | scarce water and carbon, weighted 10 to 90 |  |  |  | 3.92 | 8.41 | -9.31 |  |  |  | 12.9 | 82 | -33.3 |

## 08j_do_the_rules_hold

| region | a rule that looks at | burden | the account | other grids and years, lowest | other grids and years, highest | redrawn lists, 5th percentile | redrawn lists, 95th percentile | redrawn lists in which it rises | one operator left out, lowest | one operator left out, highest | other data choices, lowest | other data choices, highest | possible sites, average | possible sites, 5th percentile | possible sites, 95th percentile | possible sites for which it rises |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| India | scarce water and carbon (the paper's rule) | scarce water | 5.07 | 1.39 | 5.92 | 3.91 | 5.48 | 0 | 4.61 | 5.33 | 2.36 | 5.17 | 4.34 | 1.83 | 6.37 | 0 |
| India | scarce water and carbon (the paper's rule) | carbon | 0.0364 | 0 | 0.758 | -0.201 | 0.219 | 0.467 | -0.0367 | 0.14 | -0.141 | 0.429 | 0.953 | 0.652 | 1.29 | 0 |
| India | carbon | scarce water | -8.17 | -5.07 | 2.99 | -9.45 | -4.69 | 1 | -8.59 | -7.03 | -9.37 | -4.42 | -1.6 | -5.39 | 1.24 | 0.663 |
| India | carbon | carbon | 1.24 | 0 | 2.98 | 0.899 | 1.4 | 0 | 1.12 | 1.3 | 1.03 | 1.24 | 2 | 0.984 | 3.23 | 0 |
| India | cooling water in litres (WUE) | scarce water | -8.36 | -8.38 | -0.716 | -9.44 | -3.75 | 1 | -10.3 | -5.91 | -12.2 | 0 | 0.19 | -3.03 | 2.13 | 0.323 |
| India | cooling water in litres (WUE) | carbon | 0.643 | -0.0532 | 0.597 | 0.258 | 0.76 | 0 | 0.414 | 0.763 | 0 | 0.892 | 0.0554 | -0.691 | 0.823 | 0.458 |
| India | litres | scarce water | 2.99 | -2.1 | 0.0533 | 1.9 | 3.68 | 0 | 2.61 | 3.16 | -1.11 | 3.95 | 0.411 | -2.4 | 3.1 | 0.357 |
| India | litres | carbon | -0.197 | -0.246 | 1.99 | -0.388 | 0.0443 | 0.891 | -0.263 | -0.118 | -0.649 | 1 | 1.3 | 0.536 | 2.23 | 0 |
| India | litres and carbon | scarce water | -0.854 | -1.86 | -0.504 | -2.01 | 0.506 | 0.837 | -1.35 | -0.249 | -1.7 | 0.528 | 0.0661 | -1.78 | 1.48 | 0.468 |
| India | litres and carbon | carbon | 0.842 | -0.246 | 2.02 | 0.536 | 1.05 | 0 | 0.718 | 0.96 | 0.664 | 1.01 | 1.64 | 0.908 | 2.68 | 0 |
| India | litres by the site's own yearly scarcity, and carbon | scarce water | 2.07 | -0.199 | 2.65 | 0.571 | 3.06 | 0.01 | 1.74 | 2.31 | 0.328 | 2.77 | 1.08 | -0.359 | 2.32 | 0.127 |
| India | litres by the site's own yearly scarcity, and carbon | carbon | -0.973 | -0.716 | 1.42 | -1.33 | -0.163 | 0.982 | -1.18 | -0.728 | -1.18 | -0.208 | 0.64 | -0.406 | 1.94 | 0.22 |
| India | the power plants' scarce water and carbon, 29 to 71 | scarce water | 3.48 | -1.03 | 3.54 | 2.39 | 4.14 | 0 | 3.09 | 3.66 | 1.52 | 3.9 | 1.73 | 0.0644 | 3.7 | 0.0383 |
| India | the power plants' scarce water and carbon, 29 to 71 | carbon | 0.488 | 0 | 2.91 | 0.193 | 0.658 | 0.001 | 0.377 | 0.533 | 0.428 | 0.778 | 1.73 | 0.97 | 3.01 | 0 |
| India | scarce water | scarce water | 5.38 | 1.39 | 6.68 | 4.17 | 5.8 | 0 | 4.9 | 5.63 | 2.96 | 5.51 | 4.72 | 1.86 | 7.03 | 0 |
| India | scarce water | carbon | -0.87 | -0.753 | 0 | -1.08 | -0.531 | 1 | -0.925 | -0.658 | -1.17 | -0.515 | -0.0752 | -0.841 | 0.916 | 0.665 |
| India | without the months | scarce water | 4.2 | 1.03 | 4.6 | 3.03 | 4.69 | 0 | 3.73 | 4.41 | 1.85 | 4.86 | 3.28 | 1.19 | 5.18 | 0 |
| India | without the months | carbon | -0.789 | -0.883 | 0.64 | -0.999 | -0.486 | 1 | -0.823 | -0.667 | -0.789 | -0.232 | 0.763 | -0.0834 | 1.34 | 0.0867 |
| India | without the power plants' water | scarce water | 2.97 | 1.39 | 3.78 | 0.798 | 3.65 | 0.014 | 2.51 | 3.72 | -9.37 | 3.32 | 3.12 | 1.78 | 4.45 | 0 |
| India | without the power plants' water | carbon | 0.602 | 0 | 0.994 | 0.237 | 0.765 | 0 | 0.551 | 0.691 | 0.16 | 1.24 | 0.98 | 0.551 | 1.49 | 0 |
| India | without the cooling water | scarce water | 4.64 | 0 | 4.58 | 3.43 | 5.02 | 0 | 4.17 | 4.88 | 2.02 | 5.01 | 3.15 | 0.457 | 5.05 | 0.00667 |
| India | without the cooling water | carbon | -0.141 | -0.242 | 1.45 | -0.308 | 0.0762 | 0.797 | -0.162 | -0.0585 | -0.216 | 0.382 | 1.23 | 0.752 | 1.85 | 0 |
| India | without reservoir evaporation | scarce water | 3.6 | 1.39 | 5.63 | 2.63 | 4.29 | 0 | 3.16 | 3.86 | 0.834 | 4.4 | 4.06 | 1.84 | 6.19 | 0 |
| India | without reservoir evaporation | carbon | 0.429 | 0 | 0.772 | 0.0998 | 0.539 | 0.009 | 0.34 | 0.513 | 0.291 | 0.739 | 1.02 | 0.725 | 1.43 | 0 |
| India | scarce water and carbon, weighted 29 to 71 | scarce water | 4.26 | 1.39 | 4.73 | 3.24 | 4.75 | 0 | 3.88 | 4.52 | 1.12 | 4.51 | 3.54 | 1.67 | 4.99 | 0 |
| India | scarce water and carbon, weighted 29 to 71 | carbon | 0.579 | 0 | 1.58 | 0.247 | 0.676 | 0.001 | 0.491 | 0.615 | 0.373 | 0.751 | 1.39 | 0.844 | 2.24 | 0 |
| India | scarce water and carbon, weighted 10 to 90 | scarce water | 2.67 | -1.13 | 4.26 | 0.441 | 3.19 | 0.017 | 2.24 | 2.88 | 0.134 | 2.99 | 1.23 | -0.29 | 2.65 | 0.102 |
| India | scarce water and carbon, weighted 10 to 90 | carbon | 0.921 | 0 | 2.92 | 0.653 | 1.11 | 0 | 0.808 | 0.961 | 0.793 | 0.968 | 1.89 | 0.947 | 3.16 | 0 |
| US | scarce water and carbon (the paper's rule) | scarce water | 5.02 | 4.62 | 5.12 | 2.79 | 5.44 | 0 | 4.71 | 5.49 | 4.03 | 5.02 | 4.76 | 4.28 | 5.2 | 0 |
| US | scarce water and carbon (the paper's rule) | carbon | 0.865 | 0.805 | 1.04 | 0.321 | 1.01 | 0 | 0.68 | 0.965 | 0.572 | 0.985 | 1.15 | 0.942 | 1.37 | 0 |
| US | carbon | scarce water | -4.1 | -3.35 | -1.87 | -5.13 | -1.01 | 0.998 | -4.73 | -2.8 | -4.2 | -2 | -2.41 | -3.8 | -0.9 | 0.995 |
| US | carbon | carbon | 2.04 | 1.66 | 2.03 | 1.29 | 2.09 | 0 | 1.77 | 2.1 | 1.54 | 2.04 | 2.25 | 2.06 | 2.45 | 0 |
| US | cooling water in litres (WUE) | scarce water | -4.33 | -4.92 | -3.23 | -5.17 | -1.55 | 1 | -5.4 | -3.29 | -4.33 | -1.86 | -0.525 | -3.71 | 2.01 | 0.565 |
| US | cooling water in litres (WUE) | carbon | -0.0899 | -0.655 | -0.273 | -0.327 | 0.365 | 0.474 | -0.271 | 0.0631 | -0.137 | -0.0899 | -0.0409 | -0.867 | 0.702 | 0.53 |
| US | litres | scarce water | 2.17 | 1.29 | 2.25 | -0.422 | 3.91 | 0.08 | 1.63 | 3.62 | 0.491 | 3.23 | 1.87 | 0.398 | 2.83 | 0.0217 |
| US | litres | carbon | -0.144 | 0.24 | 0.949 | -0.64 | 0.208 | 0.751 | -0.255 | -0.0833 | -0.188 | 1.57 | 0.245 | -0.275 | 1.16 | 0.287 |
| US | litres and carbon | scarce water | 1.32 | -0.393 | 1.49 | -1.99 | 2.95 | 0.305 | 0.722 | 2.65 | 0.145 | 3 | -0.716 | -2.68 | 1.18 | 0.702 |
| US | litres and carbon | carbon | 0.526 | 0.804 | 1.55 | 0.0303 | 0.804 | 0.039 | 0.405 | 0.574 | 0.333 | 1.9 | 1.4 | 0.854 | 2.03 | 0 |
| US | litres by the site's own yearly scarcity, and carbon | scarce water | -2.29 | -1.97 | 3.46 | -3.15 | 3.44 | 0.598 | -2.79 | 2.47 | -2.29 | 1.37 | 0.915 | -1.11 | 2.31 | 0.217 |
| US | litres by the site's own yearly scarcity, and carbon | carbon | 1.75 | 1.05 | 1.77 | 0.382 | 1.77 | 0.004 | 0.776 | 1.82 | 1.3 | 1.75 | 1.84 | 1.53 | 2.12 | 0 |
| US | the power plants' scarce water and carbon, 29 to 71 | scarce water | 3.31 | 2.64 | 3.5 | 1.22 | 3.91 | 0.001 | 2.84 | 3.62 | 1.4 | 3.53 | 2.38 | 0.976 | 3.37 | 0 |
| US | the power plants' scarce water and carbon, 29 to 71 | carbon | 1.57 | 1.38 | 1.58 | 0.96 | 1.67 | 0 | 1.37 | 1.67 | 1.22 | 1.91 | 1.96 | 1.73 | 2.24 | 0 |
| US | scarce water | scarce water | 5.28 | 4.75 | 5.37 | 3.04 | 5.75 | 0 | 4.97 | 5.77 | 4.21 | 5.28 | 5.04 | 4.57 | 5.48 | 0 |
| US | scarce water | carbon | -0.652 | -0.266 | 0.113 | -1 | -0.0991 | 0.976 | -0.881 | -0.418 | -0.652 | -0.208 | -0.329 | -0.711 | 0.0635 | 0.922 |
| US | without the months | scarce water | 4.93 | 4.52 | 5.05 | 2.76 | 5.41 | 0 | 4.6 | 5.39 | 3.64 | 4.94 | 4.65 | 4.11 | 5.15 | 0 |
| US | without the months | carbon | 0.381 | 0.639 | 0.725 | -0.235 | 0.722 | 0.173 | 0.178 | 0.6 | 0.38 | 0.512 | 0.622 | 0.297 | 1.01 | 0 |
| US | without the power plants' water | scarce water | 3.01 | 3.25 | 3.5 | 1.17 | 3.74 | 0 | 2.61 | 3.29 | 0.997 | 3.02 | 2.83 | 2.13 | 3.44 | 0 |
| US | without the power plants' water | carbon | 1.36 | 0.971 | 1.35 | 0.748 | 1.46 | 0 | 1.19 | 1.53 | 0.954 | 1.36 | 1.57 | 1.36 | 1.77 | 0 |
| US | without the cooling water | scarce water | 4.99 | 4.52 | 5.12 | 2.78 | 5.43 | 0 | 4.68 | 5.45 | 4.02 | 4.99 | 4.71 | 4.1 | 5.17 | 0 |
| US | without the cooling water | carbon | 0.892 | 0.853 | 1.02 | 0.314 | 1.02 | 0.001 | 0.708 | 0.968 | 0.531 | 1.07 | 1.12 | 0.897 | 1.36 | 0 |
| US | without reservoir evaporation | scarce water | 4.68 | 4.62 | 4.7 | 2.57 | 5.23 | 0 | 4.37 | 5.12 | 2.59 | 4.68 | 4.47 | 3.98 | 4.9 | 0 |
| US | without reservoir evaporation | carbon | 0.985 | 0.805 | 1.15 | 0.295 | 1.08 | 0 | 0.819 | 1.08 | 0.796 | 1.03 | 1.23 | 1.01 | 1.46 | 0 |
| US | scarce water and carbon, weighted 29 to 71 | scarce water | 4.38 | 4.26 | 4.69 | 2.28 | 4.88 | 0 | 4.12 | 4.78 | 3.4 | 4.38 | 4.2 | 3.71 | 4.64 | 0 |
| US | scarce water and carbon, weighted 29 to 71 | carbon | 1.29 | 1.06 | 1.34 | 0.713 | 1.36 | 0 | 1.12 | 1.39 | 1.03 | 1.29 | 1.55 | 1.36 | 1.75 | 0 |
| US | scarce water and carbon, weighted 10 to 90 | scarce water | 2.43 | 2.39 | 3.05 | 0.727 | 3.39 | 0.002 | 1.99 | 2.71 | -0.0414 | 2.56 | 2.42 | 1.58 | 3.19 | 0 |
| US | scarce water and carbon, weighted 10 to 90 | carbon | 1.71 | 1.43 | 1.65 | 1.05 | 1.77 | 0 | 1.49 | 1.79 | 1.31 | 1.92 | 1.98 | 1.77 | 2.21 | 0 |

## 08k_weights_of_water_and_carbon

| region | weight of scarce water | own sites: scarce water saved % | own sites: carbon saved % | all sites: scarce water saved % | all sites: carbon saved % |
| --- | --- | --- | --- | --- | --- |
| India | 0 | -8.17 | 1.24 | -7.62 | 2.01 |
| India | 0.1 | 2.67 | 0.921 | 2.06 | 1.72 |
| India | 0.2 | 3.33 | 0.828 | 4.71 | 1.33 |
| India | 0.3 | 4.36 | 0.541 | 5.64 | 1.08 |
| India | 0.4 | 4.51 | 0.471 | 6.14 | 0.813 |
| India | 0.5 | 5.07 | 0.0364 | 6.57 | 0.499 |
| India | 0.6 | 5.15 | -0.0455 | 6.63 | 0.436 |
| India | 0.7 | 5.2 | -0.12 | 6.79 | 0.147 |
| India | 0.8 | 5.3 | -0.42 | 6.89 | -0.121 |
| India | 0.9 | 5.37 | -0.805 | 7.02 | -0.806 |
| India | 1 | 5.38 | -0.87 | 7.04 | -1.03 |
| US | 0 | -4.1 | 2.04 | -6.48 | 4.14 |
| US | 0.1 | 2.43 | 1.71 | 6.6 | 3.3 |
| US | 0.2 | 3.95 | 1.45 | 7.66 | 3.11 |
| US | 0.3 | 4.41 | 1.27 | 8.87 | 2.65 |
| US | 0.4 | 4.88 | 0.995 | 9.22 | 2.44 |
| US | 0.5 | 5.02 | 0.865 | 9.27 | 2.39 |
| US | 0.6 | 5.11 | 0.725 | 9.41 | 2.16 |
| US | 0.7 | 5.15 | 0.641 | 9.44 | 2.11 |
| US | 0.8 | 5.23 | 0.371 | 9.6 | 1.52 |
| US | 0.9 | 5.26 | 0.141 | 9.7 | 0.912 |
| US | 1 | 5.28 | -0.652 | 9.73 | 0.104 |

## 08l_against_the_usual_measures

| region | measure | scarce water saved % | carbon saved % |
| --- | --- | --- | --- |
| India | 10% of the computing moves among own sites | 5.07 | 0.0364 |
| India | PUE lower by 0.10 at every site | 5.07 | 6.41 |
| India | PUE at most 1.5 at every site | 5.5 | 6.45 |
| India | PUE at most 1.3 at every site | 15.2 | 18.7 |
| India | cooling water at most 1.3 L per kWh at every site | 0.793 | 0 |
| India | no water for cooling, PUE unchanged | 20.4 | 0 |
| India | no water for cooling, PUE higher by 0.41 | 2.22e-14 | -25.8 |
| US | 10% of the computing moves among own sites | 5.02 | 0.865 |
| US | PUE lower by 0.09 at every site | 5.02 | 5.77 |
| US | PUE at most 1.5 at every site | 5.44 | 6.25 |
| US | PUE at most 1.3 at every site | 16.3 | 18.7 |
| US | cooling water at most 1.3 L per kWh at every site | 0 | 0 |
| US | no water for cooling, PUE unchanged | 13 | 0 |
| US | no water for cooling, PUE higher by 0.24 | 1.11e-14 | -14.9 |

## 08m_which_states_carry_more

| region | state | sites | scarce water before, million m3-eq | moved by scarce water and carbon (the paper's rule): change | moved by carbon: change |
| --- | --- | --- | --- | --- | --- |
| India | Uttar Pradesh | 16 | 194 | -18.1 | 45 |
| India | Maharashtra | 37 | 170 | -3.18 | -13.6 |
| India | Tamil Nadu | 16 | 155 | -7.22 | 11.2 |
| India | Karnataka | 11 | 55.7 | -4.02 | 6.68 |
| India | Haryana | 3 | 49.2 | -1.58 | 3.43 |
| India | Telangana | 7 | 29.5 | 2.7 | 3.39 |
| India | Delhi | 3 | 15.2 | -1.47 | 1.85 |
| India | West Bengal | 6 | 11.1 | -1.06 | -1.11 |
| India | Bihar | 2 | 6.45 | -0.645 | -0.645 |
| India | Punjab | 1 | 3.79 | -0.379 | 0.598 |
| India | Gujarat | 2 | 1.63 | -0.163 | -0.163 |
| India | Odisha | 1 | 0.58 | -0.058 | -0.058 |
| US | California | 26 | 197 | -12.8 | 33.8 |
| US | Arizona | 9 | 192 | -7.04 | 3.26 |
| US | Colorado | 8 | 91.8 | -7.99 | -7.99 |
| US | Nevada | 6 | 81.2 | -6.06 | 5.43 |
| US | Oregon | 12 | 58.3 | -5.68 | -3.72 |
| US | Utah | 11 | 42.5 | 0.673 | 0.991 |
| US | Washington | 4 | 28.5 | 0.373 | 0.078 |
| US | New Mexico | 2 | 15.7 | 0 | 0 |
| US | Texas | 8 | 9.64 | 0.21 | -0.243 |
| US | Wyoming | 2 | 5.4 | -0.208 | -0.159 |
| US | Minnesota | 8 | 4.73 | -0.228 | -0.228 |
| US | Illinois | 16 | 4.06 | -0.284 | -0.367 |
| US | Nebraska | 2 | 3.47 | 0.758 | -0.263 |
| US | Virginia | 11 | 3.3 | 0.509 | -0.0733 |
| US | New Jersey | 12 | 1.93 | 0.109 | -0.0635 |
| US | Ohio | 12 | 1.29 | -0.0822 | -0.104 |
| US | Iowa | 5 | 1.13 | -0.021 | -0.0143 |
| US | Georgia | 3 | 1 | 0.0291 | -0.0608 |
| US | New York | 5 | 0.682 | 0.296 | 0.263 |
| US | Maryland | 4 | 0.407 | 0.0135 | 0.0135 |
| US | Wisconsin | 5 | 0.277 | -0.00673 | 0.0144 |
| US | Florida | 4 | 0.249 | -0.0069 | -0.0069 |
| US | Massachusetts | 5 | 0.227 | 0.0199 | 0.0199 |
| US | Kansas | 2 | 0.193 | -0.0193 | -0.0193 |
| US | Tennessee | 5 | 0.17 | -0.0144 | -0.0144 |
| US | Alabama | 2 | 0.0988 | 0 | 0 |
| US | Pennsylvania | 3 | 0.0846 | -0.00846 | -0.00846 |
| US | Kentucky | 1 | 0.0659 | -0.00659 | -0.00659 |
| US | Oklahoma | 2 | 0.0408 | 0 | 0 |
| US | South Carolina | 1 | 0.0244 | 0.00244 | 0.00244 |
| US | North Carolina | 1 | 0.0232 | 0.04 | 0.0154 |
| US | Mississippi | 1 | 0.0206 | 0 | 0 |
| US | Louisiana | 3 | 0.0193 | 0.00186 | 0.00167 |
| US | Arkansas | 1 | 0.0146 | 0 | 0 |
| US | Michigan | 2 | 0.0118 | 0 | 0 |

## 08n_where_the_computing_goes

| region | who | sites or countries | it_mw | changes place, % of its computing | month 1 | month 2 | month 3 | month 4 | month 5 | month 6 | month 7 | month 8 | month 9 | month 10 | month 11 | month 12 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| India | AdaniConneX | 4 | 94.6 | 7.15 | Hyderabad 100% | Pune 100% | Pune 100% | Pune 100% | Hyderabad 100% | Pune 100% | Noida 100% | Noida 100% | Noida 100% | Pune 100% | Chennai 100% | Chennai 100% |
| India | Anant Raj | 2 | 28 | 5 | Panchkula 100% | Panchkula 100% | Panchkula 100% | Panchkula 100% | Panchkula 100% | Manesar 100% | Manesar 100% | Manesar 100% | Manesar 100% | Manesar 100% | Manesar 100% | Panchkula 100% |
| India | CtrlS | 14 | 162 | 7.49 | Hyderabad 100% | Hyderabad 100% | Hyderabad 100% | Hyderabad 100% | Chennai 100% | Navi Mumbai 100% | Navi Mumbai 100% | Noida 93%, Navi Mumbai 4%, Lucknow 3% | Noida 93%, Navi Mumbai 4%, Lucknow 3% | Kolkata 100% | Chennai 100% | Chennai 100% |
| India | Iron Mountain | 7 | 13.3 | 7.61 | Hyderabad 100% | Pune 100% | Pune 100% | Pune 100% | Hyderabad 100% | Navi Mumbai 100% | Navi Mumbai 100% | Noida 100% | Noida 100% | Navi Mumbai 100% | Bengaluru 82%, Hyderabad 18% | Bengaluru 82%, Hyderabad 18% |
| India | NTT GDC India | 17 | 240 | 6.42 | Mumbai 60%, Navi Mumbai 40% | Mumbai 60%, Navi Mumbai 40% | Mumbai 60%, Navi Mumbai 40% | Bengaluru 100% | Chennai 100% | Mumbai 60%, Navi Mumbai 40% | Mumbai 60%, Navi Mumbai 40% | Greater Noida 94%, Noida 6% | Greater Noida 94%, Noida 6% | Kolkata 100% | Chennai 100% | Chennai 100% |
| India | Nxtra by Airtel | 15 | 114 | 8.03 | Navi Mumbai 86%, Mumbai 14% | Pune 100% | Pune 100% | Pune 100% | Chennai 100% | Navi Mumbai 86%, Mumbai 14% | Navi Mumbai 86%, Mumbai 14% | Manesar 100% | Manesar 100% | Kolkata 100% | Chennai 100% | Bengaluru 83%, Chennai 17% |
| India | STT GDC India | 22 | 195 | 8.11 | Mumbai 61%, Hyderabad 39% | Pune 100% | Pune 100% | Pune 100% | Chennai 100% | Mumbai 100% | Mumbai 100% | Noida 76%, Delhi 24% | Noida 76%, Delhi 24% | Kolkata 90%, Mumbai 10% | Chennai 100% | Chennai 100% |
| India | Sify | 13 | 136 | 7.74 | Hyderabad 100% | Hyderabad 100% | Hyderabad 100% | Hyderabad 100% | Hyderabad 80%, Chennai 20% | Navi Mumbai 100% | Navi Mumbai 100% | Noida 100% | Noida 100% | Navi Mumbai 83%, Kolkata 17% | Chennai 100% | Bengaluru 81%, Chennai 19% |
| India | Yotta | 3 | 83 | 4.18 | Navi Mumbai 100% | Navi Mumbai 100% | Navi Mumbai 100% | Navi Mumbai 100% | Navi Mumbai 100% | Navi Mumbai 100% | Navi Mumbai 100% | Greater Noida 100% | Greater Noida 100% | Navi Mumbai 100% | Navi Mumbai 100% | Navi Mumbai 100% |
| US | 365 Data Centers | 4 | 26.9 | 7.48 | Marlborough 100% | Marlborough 100% | Marlborough 100% | Marlborough 100% | Marlborough 100% | Marlborough 100% | Marlborough 100% | Marlborough 100% | Carlstadt 100% | Carlstadt 100% | Carlstadt 89%, Bridgewater 11% | Marlborough 100% |
| US | Aligned Data Centers | 4 | 216 | 7.22 | Ashburn 100% | Ashburn 100% | Ashburn 100% | Ashburn 100% | Ashburn 100% | Ashburn 100% | Ashburn 100% | Ashburn 100% | Ashburn 100% | Ashburn 100% | Ashburn 100% | Ashburn 100% |
| US | Ark Data Centers (formerly Involta) | 3 | 2.06 | 4.11 | Akron 100% | Akron 100% | Akron 100% | Marion 100% | Akron 100% | Akron 100% | Akron 100% | Akron 100% | Akron 100% | Akron 100% | Akron 100% | Akron 100% |
| US | Centersquare (Cyxtera/Evoque) | 3 | 22.8 | 4.01 | Irvine 100% | Irvine 100% | Irvine 100% | Irvine 100% | Irvine 100% | Mesa 100% | Mesa 100% | Irvine 100% | Irvine 100% | Irvine 100% | Irvine 100% | Irvine 100% |
| US | Cogent Communications | 3 | 6.38 | 8.82 | New Orleans 100% | New Orleans 100% | New Orleans 100% | New Orleans 100% | New Orleans 100% | New Orleans 100% | New Orleans 100% | New Orleans 100% | New Orleans 100% | New Orleans 100% | New Orleans 100% | New Orleans 100% |
| US | Cologix | 4 | 28.6 | 5.01 | Santa Clara 100% | Santa Clara 100% | Santa Clara 100% | Santa Clara 100% | Columbus 100% | Columbus 100% | Columbus 100% | Columbus 100% | Columbus 100% | Columbus 100% | Columbus 100% | Santa Clara 100% |
| US | CyrusOne | 8 | 263 | 8.41 | Somerset 79%, Totowa 21% | Sterling 100% | Somerset 79%, Totowa 21% | Sterling 100% | Somerset 56%, Totowa 44% | Somerset 56%, Totowa 44% | Sterling 100% | Somerset 56%, Totowa 44% | Somerset 56%, Totowa 44% | Sterling 100% | Somerset 79%, Totowa 21% | Somerset 79%, Totowa 21% |
| US | DartPoints | 3 | 5 | 5 | Greenville 100% | Greenville 100% | Greenville 100% | Greenville 100% | Greenville 100% | Greenville 100% | Greenville 100% | Greenville 100% | Greenville 100% | Greenville 100% | Greenville 100% | Greenville 100% |
| US | Data Holdings LLC | 2 | 7.25 | 1.97 | Milwaukee 100% | Milwaukee 100% | Milwaukee 100% | Eau Claire 100% | Milwaukee 100% | Milwaukee 100% | Milwaukee 100% | Milwaukee 100% | Milwaukee 100% | Milwaukee 100% | Milwaukee 100% | Milwaukee 100% |
| US | DataBank | 24 | 118 | 8.3 | Orangeburg 100% | Orangeburg 100% | Orangeburg 100% | Orangeburg 100% | Orangeburg 100% | Orangeburg 100% | Orangeburg 100% | Orangeburg 100% | Orangeburg 100% | Orangeburg 100% | Orangeburg 100% | Orangeburg 100% |
| US | Digital Fortress | 2 | 3.9 | 5.38 | Piscataway 100% | Piscataway 100% | Piscataway 100% | Piscataway 100% | Piscataway 100% | Piscataway 100% | Piscataway 100% | Piscataway 100% | Piscataway 100% | Piscataway 100% | Piscataway 100% | Piscataway 100% |
| US | Digital Realty | 2 | 17.1 | 1.87 | Ashburn 100% | Ashburn 100% | Ashburn 100% | Ashburn 100% | Ashburn 100% | Ashburn 100% | Ashburn 100% | Ashburn 100% | Ashburn 100% | Ashburn 100% | Ashburn 100% | Ashburn 100% |
| US | EdgeConneX | 4 | 11.8 | 4.48 | Elk Grove Village 100% | Elk Grove Village 100% | Elk Grove Village 100% | Elk Grove Village 100% | West Valley City 100% | Elk Grove Village 100% | Elk Grove Village 100% | Elk Grove Village 100% | Elk Grove Village 100% | Elk Grove Village 100% | Elk Grove Village 100% | Elk Grove Village 100% |
| US | Element Critical | 3 | 17 | 6.02 | Austin 100% | Austin 100% | Austin 100% | Austin 100% | Austin 100% | Austin 100% | Austin 100% | Wood Dale 100% | Wood Dale 100% | Wood Dale 100% | Austin 100% | Austin 100% |
| US | Evocative | 2 | 10 | 5.63 | Somerville 100% | Somerville 100% | Somerville 100% | Somerville 100% | Somerville 100% | Somerville 100% | Somerville 100% | Somerville 100% | Secaucus 100% | Secaucus 100% | Secaucus 100% | Somerville 100% |
| US | Expedient | 8 | 21.1 | 8.67 | Baltimore 71%, Owings Mills 29% | Baltimore 71%, Owings Mills 29% | Baltimore 71%, Owings Mills 29% | Baltimore 71%, Owings Mills 29% | Baltimore 71%, Owings Mills 29% | Baltimore 71%, Owings Mills 29% | Baltimore 71%, Owings Mills 29% | Baltimore 71%, Owings Mills 29% | Baltimore 71%, Owings Mills 29% | Baltimore 71%, Owings Mills 29% | Baltimore 71%, Owings Mills 29% | Baltimore 71%, Owings Mills 29% |
| US | Flexential | 16 | 211 | 9 | Plano 79%, Charlotte 21% | Plano 79%, Charlotte 21% | Plano 79%, Charlotte 21% | Plano 79%, Charlotte 21% | Plano 79%, Charlotte 21% | Plano 79%, Charlotte 21% | Plano 79%, Charlotte 21% | Douglasville 78%, Charlotte 22% | Douglasville 78%, Charlotte 22% | Plano 79%, Charlotte 21% | Plano 79%, Charlotte 21% | Plano 79%, Charlotte 21% |
| US | H5 Data Centers | 3 | 60.8 | 7.15 | La Vista 100% | La Vista 100% | La Vista 100% | La Vista 100% | La Vista 100% | La Vista 100% | La Vista 100% | La Vista 100% | La Vista 100% | La Vista 100% | La Vista 100% | La Vista 100% |
| US | Iron Mountain | 6 | 102 | 5.88 | Edison 71%, Northborough 29% | Northborough 56%, Manassas 44% | Edison 71%, Northborough 29% | Northborough 56%, Manassas 44% | Edison 71%, Northborough 29% | Edison 71%, Northborough 29% | Northborough 56%, Manassas 44% | Edison 71%, Northborough 29% | Edison 100% | Manassas 100% | Edison 100% | Edison 71%, Northborough 29% |
| US | NTT Global Data Centers | 9 | 231 | 8.1 | Sacramento 100% | Santa Clara 100% | Sacramento 100% | Sacramento 100% | Ashburn 100% | Ashburn 100% | Ashburn 100% | Ashburn 100% | Ashburn 100% | Ashburn 100% | Ashburn 100% | Ashburn 100% |
| US | Novva Data Centers | 3 | 205 | 4.15 | West Jordan 100% | West Jordan 100% | West Jordan 100% | West Jordan 100% | West Jordan 100% | West Jordan 100% | West Jordan 100% | West Jordan 100% | West Jordan 100% | West Jordan 100% | West Jordan 100% | West Jordan 100% |
| US | Prime Data Centers | 2 | 41 | 6.03 | Vernon 100% | Vernon 100% | Vernon 100% | Vernon 100% | Dallas 100% | Dallas 100% | Dallas 100% | Dallas 100% | Dallas 100% | Dallas 100% | Dallas 100% | Dallas 100% |
| US | QTS Data Centers | 8 | 238 | 7.68 | Santa Clara 65%, Sacramento 35% | Santa Clara 65%, Sacramento 35% | Santa Clara 65%, Sacramento 35% | Santa Clara 65%, Sacramento 35% | Piscataway 100% | Piscataway 100% | Sterling 100% | Piscataway 100% | Piscataway 100% | Sterling 100% | Piscataway 100% | East Windsor 100% |
| US | STACK Infrastructure | 9 | 405 | 8.21 | Santa Clara 100% | Santa Clara 100% | Santa Clara 100% | Santa Clara 100% | Sterling 95%, Plano 5% | Sterling 95%, Plano 5% | Sterling 95%, Plano 5% | Sterling 80%, Alpharetta 20% | Sterling 84%, Elk Grove Village 16% | Sterling 95%, Plano 5% | Sterling 95%, Plano 5% | Sterling 95%, Plano 5% |
| US | Sabey Data Centers | 2 | 45.6 | 7.1 | New York 100% | New York 100% | New York 100% | New York 100% | Quincy 100% | New York 100% | New York 100% | New York 100% | New York 100% | New York 100% | New York 100% | New York 100% |
| US | Serverfarm | 2 | 38.8 | 4.91 | El Segundo 100% | El Segundo 100% | El Segundo 100% | El Segundo 100% | Chicago 100% | Chicago 100% | Chicago 100% | Chicago 100% | Chicago 100% | Chicago 100% | Chicago 100% | El Segundo 100% |
| US | Skybox Datacenters | 2 | 44.8 | 4.6 | Katy 100% | Katy 100% | Katy 100% | Katy 100% | Katy 100% | Katy 100% | Katy 100% | Elk Grove Village 100% | Elk Grove Village 100% | Elk Grove Village 100% | Katy 100% | Katy 100% |
| US | Stream Data Centers | 2 | 62.4 | 3.42 | Garland 100% | Garland 100% | Garland 100% | Garland 100% | Garland 100% | Garland 100% | Garland 100% | Garland 100% | Elk Grove Village 100% | Garland 100% | Garland 100% | Garland 100% |
| US | Vantage Data Centers | 4 | 280 | 4.56 | Santa Clara 100% | Santa Clara 100% | Santa Clara 100% | Santa Clara 100% | Quincy 100% | Quincy 100% | Quincy 100% | Quincy 100% | Quincy 100% | Santa Clara 100% | Santa Clara 100% | Santa Clara 100% |
| EU | all countries (upper limit) | 21 | 3,739 | 8.53 | France 100% | France 100% | France 100% | France 100% | France 100% | Finland 52%, Sweden 48% | Finland 100% | Finland 52%, Sweden 48% | Finland 52%, Sweden 48% | Denmark 54%, Sweden 46% | France 100% | France 100% |

## 09_laws_india

| rule | limit_mw | limit_basis | sites | carbon | onsite | scarce | scarce_grid_settled | scarce_public | right_sites | reached | right_sites_grid_settled | asks_contract_share |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Karnataka's incentives 2026-31 | 0 | IT | 105 | 0.0513 | 0.477 | 0.0462 | 0.365 | 0 | 0.638 | 0.873 | 0.785 | no |
| NITI Aayog framework, if a state adopts it | 0 | IT | 105 | 0.743 | 0.945 | 0.331 | 0.945 | 0 | 0.747 | 0.92 | 1 | yes |
| India's electricity statistics (Central Electricity Authority, Format 21) | 0.5 | total | 102 | 0.742 | 0.126 | 0.268 | 0.76 | 0 | 0.722 | 0.913 | 0.911 | yes |
| India's environmental statement (Environment Rules 1986, Form V) | 0 | IT | 105 | 0.132 | 0.945 | 0.17 | 0.548 | 0 | 0.677 | 0.893 | 0.841 | no |
| India, both returns side by side | 0.5 | total | 102 | 0.742 | 0.945 | 0.331 | 0.945 | 0 | 0.747 | 0.92 | 1 | yes |
| California AB 1577 | 10 | total | 56 | 0.67 | 0.13 | 0.238 | 0.709 | 0 | 0.723 | 0.914 | 0.914 | no |
| California AB 2619 | 0 | IT | 105 | 0.132 | 0.945 | 0.17 | 0.548 | 0 | 0.677 | 0.893 | 0.841 | no |
| California, both laws | 10 | total | 56 | 0.683 | 0.945 | 0.312 | 0.897 | 0 | 0.747 | 0.92 | 1 | no |
| EU Regulation 2024/1364 | 0.5 | IT | 100 | 0.742 | 0.944 | 0.331 | 0.944 | 0.0462 | 0.747 | 0.92 | 1 | yes |
| Germany, Energy Efficiency Act 2023 | 0.3 | total | 104 | 0.742 | 0.945 | 0.331 | 0.945 | 0.331 | 0.747 | 0.92 | 1 | yes |
| New Jersey P.L. 2026, c. 75 | 0 | IT | 105 | 0.743 | 0.945 | 0.331 | 0.945 | 0.331 | 0.747 | 0.92 | 1 | no |
| Both totals, published, from 5 MW | 5 | IT | 60 | 0.685 | 0.863 | 0.296 | 0.875 | 0.296 | 0.747 | 0.92 | 1 | no |
| Both totals, published, from 10 MW | 10 | IT | 45 | 0.622 | 0.782 | 0.268 | 0.82 | 0.268 | 0.747 | 0.92 | 1 | no |

## 09b_laws_us

| rule | limit_mw | limit_basis | sites | carbon | onsite | scarce | scarce_grid_settled | scarce_public | right_sites | reached | right_sites_grid_settled | asks_contract_share |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Karnataka's incentives 2026-31 | 0 | IT | 204 | 0.0569 | 0.519 | 0.0608 | 0.259 | 0 | 0.877 | 0.983 | 0.886 | no |
| NITI Aayog framework, if a state adopts it | 0 | IT | 204 | 0.901 | 0.949 | 0.47 | 0.934 | 0 | 0.946 | 0.996 | 1 | yes |
| India's electricity statistics (Central Electricity Authority, Format 21) | 0.5 | total | 203 | 0.901 | 0.106 | 0.39 | 0.733 | 0 | 0.927 | 0.994 | 0.948 | yes |
| India's environmental statement (Environment Rules 1986, Form V) | 0 | IT | 204 | 0.113 | 0.949 | 0.195 | 0.43 | 0 | 0.894 | 0.987 | 0.907 | no |
| India, both returns side by side | 0.5 | total | 203 | 0.901 | 0.949 | 0.47 | 0.934 | 0 | 0.946 | 0.996 | 1 | yes |
| California AB 1577 | 10 | total | 111 | 0.827 | 0.111 | 0.364 | 0.697 | 0 | 0.927 | 0.994 | 0.949 | no |
| California AB 2619 | 0 | IT | 204 | 0.113 | 0.949 | 0.195 | 0.43 | 0 | 0.894 | 0.987 | 0.907 | no |
| California, both laws | 10 | total | 111 | 0.837 | 0.949 | 0.45 | 0.898 | 0 | 0.946 | 0.996 | 1 | no |
| EU Regulation 2024/1364 | 0.5 | IT | 199 | 0.901 | 0.949 | 0.47 | 0.934 | 0.0608 | 0.946 | 0.996 | 1 | yes |
| Germany, Energy Efficiency Act 2023 | 0.3 | total | 203 | 0.901 | 0.949 | 0.47 | 0.934 | 0.47 | 0.946 | 0.996 | 1 | yes |
| New Jersey P.L. 2026, c. 75 | 0 | IT | 204 | 0.901 | 0.949 | 0.47 | 0.934 | 0.47 | 0.946 | 0.996 | 1 | no |
| Both totals, published, from 5 MW | 5 | IT | 132 | 0.86 | 0.91 | 0.453 | 0.906 | 0.453 | 0.946 | 0.996 | 1 | no |
| Both totals, published, from 10 MW | 10 | IT | 90 | 0.783 | 0.834 | 0.408 | 0.835 | 0.408 | 0.946 | 0.996 | 0.999 | no |

## 10_robustness_headlines

| changed | carbon (Mt) | scarce water (million m3-eq) | power plants' share of scarce water | four states' share | sites of 5 MW or more: scarce water | sites of 5 MW or more: carbon |
| --- | --- | --- | --- | --- | --- | --- |
| the account | 4.16 | 692 | 0.796 | 0.83 | 0.895 | 0.914 |
| plants use 35% more water | 4.16 | 800 | 0.823 | 0.83 | 0.896 | 0.914 |
| power from the own state | 4.28 | 541 | 0.739 | 0.832 | 0.892 | 0.913 |
| power from the national grid | 4.21 | 760 | 0.814 | 0.877 | 0.91 | 0.911 |
| the regional grid of 2022 | 4.19 | 762 | 0.814 | 0.831 | 0.894 | 0.915 |
| the regional grid of 2023 | 4.23 | 689 | 0.795 | 0.829 | 0.895 | 0.915 |
| power lost in the wires counted | 5.02 | 805 | 0.824 | 0.828 | 0.895 | 0.914 |
| on-site months at the scarcity cap left out | 4.16 | 561 | 0.981 | 0.816 | 0.893 | 0.914 |
| with the sites that publish no size, filling the market | 5.87 | 976 | 0.792 | 0.752 | 0.925 | 0.939 |
| 1,000 redrawn site lists, 5th percentile | 3.51 | 570 | 0.766 | 0.743 | 0.851 | 0.88 |
| 1,000 redrawn site lists, 95th percentile | 4.87 | 826 | 0.822 | 0.905 | 0.928 | 0.939 |
| one operator left out, lowest | 3.35 | 562 | 0.777 | 0.801 | 0.885 | 0.907 |
| one operator left out, highest | 4.16 | 689 | 0.819 | 0.873 | 0.913 | 0.93 |

## 10b_robustness_reports

| changed | ratios, carbon | both totals, carbon | ratios, scarce water | electricity, scarce water | both totals, scarce water | both totals and supplying plants | both totals and grid settled |
| --- | --- | --- | --- | --- | --- | --- | --- |
| as in the paper | 0.949 | 0.257 | 0.954 | 0.732 | 0.669 | 0.353 | 0.0552 |
| perfect reports | 0.945 | 0.198 | 0.952 | 0.73 | 0.667 | 0.348 | 7.66e-17 |
| reports off by 10% | 0.961 | 0.322 | 0.959 | 0.739 | 0.676 | 0.367 | 0.108 |
| only two grid readings | 0.949 | 0.191 | 0.937 | 0.647 | 0.545 | 0.396 | 0.0644 |
| round 7's assumed ranges | 0.955 | 0.362 | 0.973 | 0.837 | 0.805 | 0.419 | 0.0676 |
| wider use level (10-70%) | 0.97 | 0.201 | 0.971 | 0.63 | 0.577 | 0.298 | 0.0467 |
| every value in the ranges equally likely | 0.919 | 0.197 | 0.941 | 0.657 | 0.573 | 0.32 | 0.0451 |
| busy sites much more efficient | 0.857 | 0.342 | 0.882 | 0.81 | 0.737 | 0.395 | 0.0612 |
| sizes as uncertain as in our first list | 0.977 | 0.166 | 0.981 | 0.565 | 0.519 | 0.263 | 0.0415 |
| three things against us at once: use level 24-44%, busy sites much more efficient, reports off by 10% | 0.985 | 0.734 | 0.914 | 0.971 | 0.877 | 0.496 | 0.128 |

## 10f_how_well_must_the_use_level_be_known

| region | use level known to lie at | ratios, carbon | both totals, carbon | ratios, scarce water | both totals, scarce water |
| --- | --- | --- | --- | --- | --- |
| India | 15 to 55 % (the paper's range) | 0.949 | 0.257 | 0.954 | 0.669 |
| India | 24 to 44 % | 0.86 | 0.388 | 0.916 | 0.805 |
| India | 28 to 38 % | 0.724 | 0.481 | 0.893 | 0.86 |
| India | 31 to 35 % | 0.591 | 0.525 | 0.883 | 0.874 |
| India | 32 to 34 % | 0.555 | 0.528 | 0.882 | 0.868 |
| US | 15 to 55 % (the paper's range) | 0.943 | 0.0988 | 0.939 | 0.53 |
| US | 24 to 44 % | 0.823 | 0.165 | 0.876 | 0.683 |
| US | 28 to 38 % | 0.607 | 0.225 | 0.824 | 0.759 |
| US | 31 to 35 % | 0.372 | 0.256 | 0.801 | 0.785 |
| US | 32 to 34 % | 0.303 | 0.26 | 0.797 | 0.783 |

## 10c_data_choices

| changed | carbon (Mt) | scarce water (million m3-eq) | power plants' share of scarce water | four states' share | sites of 5 MW or more: scarce water | sites of 5 MW or more: carbon |
| --- | --- | --- | --- | --- | --- | --- |
| the account | 4.16 | 692 | 0.796 | 0.83 | 0.895 | 0.914 |
| no site uses water for cooling | 4.16 | 551 | 1 | 0.816 | 0.893 | 0.914 |
| cooling towers at every site | 4.16 | 774 | 0.711 | 0.839 | 0.895 | 0.914 |
| every company at the average water use | 4.16 | 687 | 0.801 | 0.832 | 0.895 | 0.914 |
| no reservoir evaporation counted | 4.16 | 450 | 0.686 | 0.846 | 0.902 | 0.914 |
| coal plants at the US water use | 4.16 | 646 | 0.781 | 0.831 | 0.895 | 0.914 |
| coastal plants counted as fresh-water users | 4.16 | 795 | 0.822 | 0.839 | 0.895 | 0.914 |
| plants of today instead of 2024 | 4.16 | 700 | 0.798 | 0.831 | 0.895 | 0.914 |
| electricity generated instead of sent out | 4.23 | 686 | 0.794 | 0.831 | 0.895 | 0.914 |
| carbon from Electricity Maps | 3.56 | 692 | 0.796 | 0.83 | 0.895 | 0.914 |
| highest scarcity factor 10 instead of 100 | 4.16 | 125 | 0.834 | 0.85 | 0.902 | 0.914 |

## 10d_data_choices_us

| changed | sites | IT MW | carbon (Mt) | scarce water (million m3-eq) | power plants' share of scarce water | sites of 5 MW or more: scarce water | sites of 5 MW or more: carbon |
| --- | --- | --- | --- | --- | --- | --- | --- |
| the account | 204 | 3,497 | 4.85 | 746 | 0.87 | 0.96 | 0.954 |
| sizes of unclear kind read as total power | 204 | 3,076 | 4.22 | 673 | 0.87 | 0.946 | 0.936 |
| the list as published, without our corrections | 219 | 5,182 | 6.99 | 1,149 | 0.864 | 0.978 | 0.968 |
| salt water and impossible reports counted | 204 | 3,497 | 4.85 | 763 | 0.873 | 0.96 | 0.954 |
| no reservoir evaporation counted | 204 | 3,497 | 4.85 | 408 | 0.762 | 0.965 | 0.954 |
| highest scarcity factor 10 instead of 100 | 204 | 3,497 | 4.85 | 168 | 0.883 | 0.961 | 0.954 |

## 10g_do_the_findings_hold

| region | finding | the account | other grids and years, lowest | other grids and years, highest | redrawn lists, 5th percentile | redrawn lists, 95th percentile | one operator left out, lowest | one operator left out, highest | other data choices, lowest | other data choices, highest |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| India | power plants' share of scarce water | 0.796 | 0.739 | 0.814 | 0.766 | 0.822 | 0.777 | 0.819 | 0.686 | 1 |
| India | sites of 5 MW or more: scarce water | 0.895 | 0.892 | 0.91 | 0.851 | 0.928 | 0.885 | 0.913 | 0.893 | 0.902 |
| India | sites of 5 MW or more: carbon | 0.914 | 0.911 | 0.915 | 0.88 | 0.939 | 0.907 | 0.93 | 0.914 | 0.914 |
| India | four states' share | 0.83 | 0.829 | 0.877 | 0.743 | 0.905 | 0.801 | 0.873 | 0.816 | 0.85 |
| India | ratios, carbon | 0.949 | 0.949 | 0.951 | 0.947 | 0.951 | 0.948 | 0.949 | 0.948 | 0.952 |
| India | both totals, carbon | 0.257 | 0.266 | 0.29 | 0.236 | 0.284 | 0.247 | 0.262 | 0.246 | 0.26 |
| India | ratios, scarce water | 0.954 | 0.949 | 0.961 | 0.947 | 0.96 | 0.952 | 0.955 | 0.935 | 0.98 |
| India | both totals, scarce water | 0.669 | 0.64 | 0.71 | 0.635 | 0.702 | 0.661 | 0.676 | 0.584 | 0.762 |
| US | power plants' share of scarce water | 0.87 | 0.877 | 0.877 | 0.859 | 0.883 | 0.866 | 0.875 | 0.762 | 0.883 |
| US | sites of 5 MW or more: scarce water | 0.96 | 0.96 | 0.96 | 0.936 | 0.977 | 0.954 | 0.969 | 0.946 | 0.978 |
| US | sites of 5 MW or more: carbon | 0.954 | 0.954 | 0.954 | 0.941 | 0.967 | 0.948 | 0.961 | 0.936 | 0.968 |
| US | ratios, carbon | 0.943 | 0.943 | 0.943 | 0.942 | 0.944 | 0.943 | 0.943 | 0.943 | 0.943 |
| US | both totals, carbon | 0.0988 | 0.0988 | 0.0988 | 0.0985 | 0.0991 | 0.0987 | 0.0988 | 0.0988 | 0.0992 |
| US | ratios, scarce water | 0.939 | 0.943 | 0.943 | 0.934 | 0.945 | 0.938 | 0.941 | 0.882 | 0.95 |
| US | both totals, scarce water | 0.53 | 0.551 | 0.551 | 0.491 | 0.576 | 0.508 | 0.545 | 0.291 | 0.622 |

## 10e_if_contracts_count

| report | contracts left out | contracts count, share not reported | contracts count, share reported |
| --- | --- | --- | --- |
| nothing | 1 | 1 | 0.729 |
| ratios | 0.946 | 0.974 | 0.69 |
| electricity | 0.0978 | 0.654 | 0.0805 |
| electricity and PUE | 0.0982 | 0.654 | 0.0808 |
| on-site water | 0.859 | 0.931 | 0.626 |
| both totals | 0.0976 | 0.654 | 0.0804 |
