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
| India | all sites (upper limit) | 0.1 | 6.57 | 0.499 | -0.599 | 45.5 |
| India | all sites (upper limit) | 0.2 | 12.9 | 0.769 | -1.08 | 89.2 |
| India | all sites (upper limit) | 0.4 | 25 | 0.572 | -1.06 | 173 |
| US | an operator's own sites | 0.1 | 5.02 | 0.865 | 1.27 | 37.4 |
| US | an operator's own sites | 0.2 | 10 | 1.56 | 2.63 | 74.6 |
| US | an operator's own sites | 0.4 | 20 | 2.45 | 5.82 | 149 |
| US | all sites (upper limit) | 0.1 | 9.27 | 2.39 | 1.91 | 69.1 |
| US | all sites (upper limit) | 0.2 | 18.5 | 4.27 | 5.18 | 138 |
| US | all sites (upper limit) | 0.4 | 37.2 | 6.83 | 13.3 | 278 |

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
| India | power really from the own state | 5.83 | -0.16 | 0.41 | 31.6 |  |
| India | power really from the national grid | 1.22 | 0 | -0.025 | 9.28 |  |
| India | the extra power comes from coal and gas plants alone | 4.45 | -0.0209 | 0.0699 | 25.3 |  |
| India | planned on last year's grid | 4.78 | 0.25 | -0.865 | 33.1 |  |
| India | moved once for the whole year | 4.2 | -0.789 | 1.07 | 29 |  |
| India | moved for scarce water alone | 5.38 | -0.87 | 0.362 | 37.3 |  |
| India | moved for carbon alone | -8.28 | 1.24 | -1.49 | -57.3 |  |
| India | every site runs at 15% | 5.08 | 0.0604 | -0.369 | 16 |  |
| India | every site runs at 55% | 4.96 | -0.0236 | -0.167 | 57.2 |  |
| India | sites may fill up to 80% | 5.07 | 0.0344 | -0.241 | 35.1 |  |
| India | sites may fill up to 100% | 5.08 | 0.0381 | -0.289 | 35.1 |  |
| India | all sites, the simple rule | 6.57 | 0.5 |  |  | 312,612 |
| India | all sites, the Lyapunov controller | 6.4 | 0.48 |  |  | 312,612 |
| India | all sites, a perfect plan | 6.57 | 0.5 |  |  | 312,612 |
| US | as in the table above | 5.02 | 0.865 | 1.27 | 37.4 |  |
| US | the extra power comes from coal and gas plants alone | 4.2 | 0.78 | 0.641 | 24.7 |  |
| US | planned on last year's grid | 5.01 | 0.809 | 1.11 | 37.4 |  |
| US | moved once for the whole year | 4.93 | 0.381 | 1.16 | 36.8 |  |
| US | moved for scarce water alone | 5.28 | -0.652 | 1.94 | 39.4 |  |
| US | moved for carbon alone | -4.08 | 2.04 | -1.02 | -30.4 |  |
| US | every site runs at 15% | 5.05 | 0.943 | 1.24 | 17.1 |  |
| US | every site runs at 55% | 5 | 0.721 | 1.34 | 62.1 |  |
| US | sites may fill up to 80% | 5.01 | 0.836 | 1.29 | 37.4 |  |
| US | sites may fill up to 100% | 5.03 | 0.892 | 1.25 | 37.5 |  |
| US | all sites, the simple rule | 9.27 | 2.39 |  |  | 314,402 |
| US | all sites, the Lyapunov controller | 9.27 | 2.39 |  |  | 314,402 |
| US | all sites, a perfect plan | 9.27 | 2.39 |  |  | 314,402 |

## 08h_what_must_be_known_to_move_load

| region | who shares | a planner knows | scarce water saved % | 5th percentile | 95th percentile | draws in which it backfires | share of the best plan |
| --- | --- | --- | --- | --- | --- | --- | --- |
| India | own sites | nothing | 4.05 | 1.09 | 6.04 | 0 | 0.858 |
| India | own sites | ratios | 4.36 | 1.52 | 6.31 | 0 | 0.923 |
| India | own sites | both totals | 4.23 | 1.29 | 6.24 | 0 | 0.895 |
| India | own sites | grid side | 4.35 | 1.25 | 6.75 | 0 | 0.922 |
| India | own sites | ratios and grid side | 4.72 | 1.86 | 7.03 | 0 | 1 |
| India | one pool | nothing | 5.22 | 1.58 | 7.43 | 0 | 0.857 |
| India | one pool | ratios | 5.63 | 2.28 | 7.77 | 0 | 0.925 |
| India | one pool | both totals | 5.35 | 1.8 | 7.54 | 0 | 0.879 |
| India | one pool | grid side | 5.62 | 1.63 | 8.52 | 0 | 0.924 |
| India | one pool | ratios and grid side | 6.09 | 2.71 | 8.63 | 0 | 1 |
| US | own sites | nothing | 4.97 | 4.46 | 5.41 | 0 | 0.985 |
| US | own sites | ratios | 5.03 | 4.53 | 5.47 | 0 | 0.997 |
| US | own sites | both totals | 5.01 | 4.51 | 5.44 | 0 | 0.993 |
| US | own sites | grid side | 4.98 | 4.49 | 5.43 | 0 | 0.987 |
| US | own sites | ratios and grid side | 5.04 | 4.57 | 5.48 | 0 | 1 |
| US | one pool | nothing | 9.67 | 9.59 | 9.73 | 0 | 0.997 |
| US | one pool | ratios | 9.69 | 9.62 | 9.75 | 0 | 1 |
| US | one pool | both totals | 9.68 | 9.61 | 9.74 | 0 | 0.999 |
| US | one pool | grid side | 9.67 | 9.61 | 9.73 | 0 | 0.998 |
| US | one pool | ratios and grid side | 9.69 | 9.64 | 9.75 | 0 | 1 |

## 09_laws_india

| rule | limit_mw | limit_basis | sites | carbon | onsite | scarce | scarce_grid_settled | scarce_public | right_sites | reached | right_sites_grid_settled | asks_contract_share |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Karnataka's incentives 2026-31 | 0 | IT | 105 | 0.0513 | 0.477 | 0.0462 | 0.365 | 0 | 0.638 | 0.873 | 0.785 | no |
| NITI Aayog framework, if a state adopts it | 0 | IT | 105 | 0.743 | 0.945 | 0.331 | 0.945 | 0 | 0.747 | 0.92 | 1 | yes |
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
| with the sites that publish no size, filling the market | 5.87 | 972 | 0.791 | 0.761 | 0.925 | 0.939 |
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

## 10d_data_choices_us

| changed | sites | IT MW | carbon (Mt) | scarce water (million m3-eq) | power plants' share of scarce water | sites of 5 MW or more: scarce water | sites of 5 MW or more: carbon |
| --- | --- | --- | --- | --- | --- | --- | --- |
| the account | 204 | 3,497 | 4.85 | 746 | 0.87 | 0.96 | 0.954 |
| sizes of unclear kind read as total power | 204 | 3,076 | 4.22 | 673 | 0.87 | 0.946 | 0.936 |
| the list as published, without our corrections | 219 | 5,182 | 6.99 | 1,149 | 0.864 | 0.978 | 0.968 |
| salt water and impossible reports counted | 204 | 3,497 | 4.85 | 763 | 0.873 | 0.96 | 0.954 |
| no reservoir evaporation counted | 204 | 3,497 | 4.85 | 408 | 0.762 | 0.965 | 0.954 |

## 10e_if_contracts_count

| report | contracts left out | contracts count, share not reported | contracts count, share reported |
| --- | --- | --- | --- |
| nothing | 1 | 1 | 0.729 |
| ratios | 0.946 | 0.974 | 0.69 |
| electricity | 0.0978 | 0.654 | 0.0805 |
| electricity and PUE | 0.0982 | 0.654 | 0.0808 |
| on-site water | 0.859 | 0.931 | 0.626 |
| both totals | 0.0976 | 0.654 | 0.0804 |
