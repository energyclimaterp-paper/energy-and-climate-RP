# The paper's results tables

Written by `dcfootprint/experiments/paper_tables.py`. Shares are fractions of 1.


## 01_burden_by_state

| state | sites | GWh | carbon_kt | onsite_ML | offsite_ML | scarce_million_m3eq | scarce_offsite | it_mw | share_of_scarce |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Maharashtra | 32 | 2,571 | 1,697 | 1,159 | 7,050 | 144 | 106 | 590 | 0.22 |
| Tamil Nadu | 12 | 841 | 457 | 409 | 2,761 | 140 | 119 | 193 | 0.214 |
| Karnataka | 12 | 726 | 395 | 304 | 2,384 | 125 | 102 | 167 | 0.192 |
| Uttar Pradesh | 11 | 438 | 239 | 185 | 2,056 | 104 | 95.6 | 100 | 0.159 |
| Haryana | 2 | 191 | 104 | 79.7 | 896 | 45.2 | 41.7 | 43.8 | 0.0692 |
| Andhra Pradesh | 1 | 261 | 142 | 125 | 858 | 42.1 | 36.8 | 60 | 0.0644 |
| Telangana | 6 | 148 | 80.5 | 64.7 | 486 | 23.6 | 20.9 | 34 | 0.0361 |
| Delhi | 3 | 52.3 | 28.6 | 22.2 | 246 | 12.4 | 11.4 | 12 | 0.019 |
| West Bengal | 4 | 192 | 137 | 88.7 | 613 | 11.1 | 11 | 44 | 0.017 |
| Gujarat | 3 | 43.6 | 28.8 | 19.1 | 119 | 3.1 | 1.8 | 10 | 0.00474 |
| Bihar | 2 | 32.9 | 23.6 | 14.5 | 105 | 2.55 | 1.89 | 7.56 | 0.00389 |
| Odisha | 1 | 7.84 | 5.62 | 3.63 | 25.1 | 0.466 | 0.449 | 1.8 | 0.000712 |

## 02_our_estimates_against_reports

| number | operator | n_model_facilities | model_mw | reported_mw | assumed | model | reported | assumed_over_reported | account_over_reported |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| electricity (GWh) | ctrls | 11 | 167 | 140 | 754 | 519 | 390 | 1.62 | 1.12 |
| electricity (GWh) | nxtra | 23 | 275 | 220 | 1,740 | 1,199 | 772 | 1.8 | 1.24 |
| electricity (GWh) | stt gdc | 21 | 172 |  | 1,087 | 749 | 879 | 1.24 | 0.852 |
| electricity (GWh) | together | 55 | 614 |  | 3,581 | 2,467 | 2,040 | 1.76 | 1.21 |
| on-site water (million L) | ctrls | 11 | 167 | 140 | 710 | 235 | 409 | 1.46 | 0.482 |
| on-site water (million L) | nxtra | 23 | 275 | 220 | 1,609 | 532 | 201 | 6.4 | 2.12 |
| on-site water (million L) | stt gdc | 21 | 172 |  | 1,009 | 334 | 299 | 3.38 | 1.12 |
| on-site water (million L) | together | 55 | 614 |  | 3,327 | 1,100 | 909 | 3.66 | 1.21 |

## 03_three_regions

| region | sites | it_mw | TWh | carbon_Mt | g_per_kWh | onsite_L_per_kWh | offsite_L_per_kWh | scarce_Leq_per_kWh | scarce_million_m3eq | power_plants_share_of_scarce | onsite_litres_in_capped_months |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| India | 89 | 1,264 | 5.5 | 3.34 | 606 | 0.45 | 3.2 | 119 | 654 | 0.839 | 0.393 |
| US | 235 | 8,023 | 35.3 | 11 | 312 | 0.325 | 2.94 | 38.4 | 1,358 | 0.871 | 0.119 |
| EU | 21 | 3,739 | 14.1 | 3.35 | 238 | 0.442 | 2.59 | 10.8 | 152 | 0.84 | 0 |

## 04_what_each_number_reveals_india

| outcome | report | silent | supplying plants | plants' water use | reservoir rule |
| --- | --- | --- | --- | --- | --- |
| carbon | nothing | 1 | 0.914 | 0.914 | 0.914 |
| carbon | ratios | 0.955 | 0.866 | 0.866 | 0.866 |
| carbon | electricity | 0.32 | 0.0888 | 0.0888 | 0.0888 |
| carbon | on-site water | 0.897 | 0.8 | 0.8 | 0.8 |
| carbon | both totals | 0.32 | 0.0885 | 0.0885 | 0.0885 |
| on-site water | nothing | 1 | 1 | 1 | 1 |
| on-site water | ratios | 0.498 | 0.498 | 0.498 | 0.498 |
| on-site water | electricity | 0.882 | 0.882 | 0.882 | 0.882 |
| on-site water | on-site water | 0.0512 | 0.0512 | 0.0512 | 0.0512 |
| on-site water | both totals | 0.0512 | 0.0512 | 0.0512 | 0.0512 |
| total water | nothing | 1 | 0.978 | 0.952 | 0.856 |
| total water | ratios | 0.951 | 0.927 | 0.9 | 0.799 |
| total water | electricity | 0.572 | 0.511 | 0.444 | 0.227 |
| total water | on-site water | 0.818 | 0.787 | 0.751 | 0.629 |
| total water | both totals | 0.526 | 0.456 | 0.366 | 0.071 |
| scarce water | nothing | 1 | 0.792 | 0.772 | 0.71 |
| scarce water | ratios | 0.956 | 0.736 | 0.714 | 0.648 |
| scarce water | electricity | 0.729 | 0.421 | 0.371 | 0.235 |
| scarce water | on-site water | 0.844 | 0.596 | 0.567 | 0.483 |
| scarce water | both totals | 0.678 | 0.338 | 0.262 | 0.0557 |

## 04b_what_each_number_reveals_us

| outcome | report | silent | supplying plants | plants' water use | reservoir rule |
| --- | --- | --- | --- | --- | --- |
| carbon | nothing | 1 | 1 | 1 | 1 |
| carbon | ratios | 0.945 | 0.945 | 0.945 | 0.945 |
| carbon | electricity | 0.0972 | 0.0972 | 0.0972 | 0.0972 |
| carbon | on-site water | 0.877 | 0.877 | 0.877 | 0.877 |
| carbon | both totals | 0.097 | 0.097 | 0.097 | 0.097 |
| on-site water | nothing | 1 | 1 | 1 | 1 |
| on-site water | ratios | 0.507 | 0.507 | 0.507 | 0.507 |
| on-site water | electricity | 0.884 | 0.884 | 0.884 | 0.884 |
| on-site water | on-site water | 0.0523 | 0.0523 | 0.0523 | 0.0523 |
| on-site water | both totals | 0.0524 | 0.0524 | 0.0524 | 0.0524 |
| total water | nothing | 1 | 1 | 0.986 | 0.768 |
| total water | ratios | 0.947 | 0.947 | 0.931 | 0.704 |
| total water | electricity | 0.638 | 0.638 | 0.604 | 0.255 |
| total water | on-site water | 0.812 | 0.812 | 0.79 | 0.526 |
| total water | both totals | 0.561 | 0.561 | 0.502 | 0.0605 |
| scarce water | nothing | 1 | 1 | 0.979 | 0.846 |
| scarce water | ratios | 0.939 | 0.939 | 0.917 | 0.776 |
| scarce water | electricity | 0.574 | 0.574 | 0.523 | 0.272 |
| scarce water | on-site water | 0.789 | 0.789 | 0.758 | 0.586 |
| scarce water | both totals | 0.489 | 0.489 | 0.414 | 0.0674 |

## 05_size_limits

| limit_mw | India sites | India share_of_sites | India power | India carbon | India onsite | India scarce | US sites | US share_of_sites | US power | US carbon | US onsite | US scarce |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0.3 | 88 | 0.989 | 1 | 1 | 1 | 1 | 234 | 0.996 | 1 | 1 | 1 | 1 |
| 0.5 | 87 | 0.978 | 1 | 1 | 1 | 1 | 230 | 0.979 | 1 | 1 | 1 | 1 |
| 1 | 85 | 0.955 | 0.998 | 0.999 | 0.999 | 0.998 | 218 | 0.928 | 0.999 | 0.999 | 0.999 | 0.999 |
| 2 | 76 | 0.854 | 0.988 | 0.988 | 0.989 | 0.985 | 198 | 0.843 | 0.995 | 0.995 | 0.995 | 0.998 |
| 5 | 56 | 0.629 | 0.931 | 0.933 | 0.933 | 0.922 | 158 | 0.672 | 0.98 | 0.979 | 0.978 | 0.98 |
| 10 | 43 | 0.483 | 0.86 | 0.859 | 0.862 | 0.857 | 116 | 0.494 | 0.946 | 0.946 | 0.939 | 0.934 |
| 25 | 15 | 0.169 | 0.489 | 0.493 | 0.495 | 0.454 | 70 | 0.298 | 0.846 | 0.846 | 0.826 | 0.819 |
| 50 | 4 | 0.0449 | 0.209 | 0.208 | 0.21 | 0.189 | 36 | 0.153 | 0.693 | 0.706 | 0.654 | 0.602 |
| 75 | 1 | 0.0112 | 0.0673 | 0.0732 | 0.0683 | 0.0322 | 24 | 0.102 | 0.598 | 0.62 | 0.551 | 0.478 |
| 100 | 0 | 0 | 0 | 0 | 0 | 0 | 17 | 0.0723 | 0.528 | 0.562 | 0.472 | 0.418 |

## 05b_eu_size_check

| limit_mw | sites | share_of_sites | power_at_least | power_at_most |
| --- | --- | --- | --- | --- |
| 2 | 272 | 0.39 | 0.85 | 0.929 |

## 06_site_company_state_country

| published | India | US |
| --- | --- | --- |
| nothing | 0.247 | 0.245 |
| country totals | 0.244 | 0.243 |
| state totals | 0.201 | 0.207 |
| company totals | 0.168 | 0.13 |
| each site | 0 | 0 |

## 07_states_by_grid_reading

| state | own state | regional grid | national grid | own state, L-eq per kWh | regional grid, L-eq per kWh | national grid, L-eq per kWh |
| --- | --- | --- | --- | --- | --- | --- |
| Maharashtra | 0.173 | 0.22 | 0.451 | 34.8 | 56 | 124 |
| Tamil Nadu | 0.315 | 0.214 | 0.16 | 194 | 166 | 135 |
| Karnataka | 0.171 | 0.192 | 0.145 | 122 | 172 | 141 |
| Uttar Pradesh | 0.128 | 0.159 | 0.0795 | 151 | 238 | 129 |
| Haryana | 0.0523 | 0.0692 | 0.0345 | 142 | 237 | 128 |
| Andhra Pradesh | 0.0847 | 0.0644 | 0.0479 | 168 | 161 | 130 |
| Telangana | 0.0393 | 0.0361 | 0.0268 | 138 | 159 | 128 |
| Delhi | 0.00488 | 0.019 | 0.00951 | 48.4 | 238 | 129 |
| West Bengal | 0.0154 | 0.017 | 0.0298 | 41.5 | 57.9 | 110 |
| Gujarat | 0.0062 | 0.00474 | 0.00857 | 73.8 | 71.1 | 139 |
| Bihar | 0.00972 | 0.00389 | 0.00603 | 153 | 77.3 | 130 |
| Odisha | 0.000622 | 0.000712 | 0.00124 | 41.1 | 59.4 | 112 |

## 08_right_sites_first

| report | right_sites, grid silent | right_state_first, grid silent | right_sites, grid settled | right_state_first, grid settled |
| --- | --- | --- | --- | --- |
| nothing | 0.67 | 0.64 | 0.798 | 0.969 |
| ratios | 0.694 | 0.64 | 0.817 | 0.969 |
| electricity | 0.759 | 0.638 | 0.933 | 0.984 |
| on-site water | 0.723 | 0.639 | 0.857 | 0.977 |
| both totals | 0.774 | 0.635 | 1 | 1 |

## 08b_shift_load

| use level | carbon change % | scarce water change % |
| --- | --- | --- |
| 0.15 | 0.42 | -18.9 |
| 0.25 | 0.31 | -18.6 |
| 0.31 | 0.38 | -18.2 |
| 0.45 | 0.85 | -17.5 |
| 0.55 | 1.16 | -17.3 |

## 08c_where_to_build

| share of the state's renewables credited to the site | ten best places |
| --- | --- |
| 1 | Gujarat 10 |
| 0.5 | Gujarat 7, Karnataka 2, Tamil Nadu 1 |
| 0 | Karnataka 7, Tamil Nadu 3 |

## 08d_cooling_or_power

| tower share | cooling's share, all sites | sites where cooling is more than half |
| --- | --- | --- |
| 0 | 0 | 0 |
| 0.48 | 0.161 | 0 |
| 1 | 0.285 | 3 |

## 09_laws_india

| rule | limit_mw | sites | carbon | onsite | scarce | scarce_grid_settled | scarce_public | right_sites | right_sites_grid_settled |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Efficiency ratios only, every site | 0 | 89 | 0.0455 | 0.503 | 0.0437 | 0.352 | 0.0437 | 0.694 | 0.817 |
| California AB 1577 | 10 | 43 | 0.648 | 0.098 | 0.234 | 0.698 | 0 | 0.759 | 0.933 |
| California AB 2619 | 0 | 89 | 0.112 | 0.949 | 0.156 | 0.517 | 0 | 0.723 | 0.857 |
| California, both laws | 10 | 43 | 0.664 | 0.949 | 0.299 | 0.884 | 0 | 0.774 | 1 |
| EU Regulation 2024/1364 | 0.5 | 87 | 0.75 | 0.948 | 0.321 | 0.944 | 0.0436 | 0.774 | 1 |
| Germany, Energy Efficiency Act 2023 | 0.3 | 88 | 0.751 | 0.949 | 0.321 | 0.944 | 0.321 | 0.774 | 1 |
| Both totals, published, from 5 MW | 5 | 56 | 0.703 | 0.885 | 0.298 | 0.894 | 0.298 | 0.774 | 1 |
| Both totals, published, from 10 MW | 10 | 43 | 0.648 | 0.818 | 0.277 | 0.852 | 0.277 | 0.774 | 1 |

## 09b_laws_us

| rule | limit_mw | sites | carbon | onsite | scarce | scarce_grid_settled | scarce_public | right_sites | right_sites_grid_settled |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Efficiency ratios only, every site | 0 | 227 | 0.0541 | 0.494 | 0.0606 | 0.224 | 0.0606 | 0.853 | 0.866 |
| California AB 1577 | 10 | 109 | 0.832 | 0.106 | 0.396 | 0.686 | 0 | 0.923 | 0.947 |
| California AB 2619 | 0 | 227 | 0.127 | 0.948 | 0.211 | 0.414 | 0 | 0.881 | 0.895 |
| California, both laws | 10 | 109 | 0.842 | 0.948 | 0.49 | 0.895 | 0 | 0.943 | 1 |
| EU Regulation 2024/1364 | 0.5 | 222 | 0.902 | 0.947 | 0.511 | 0.933 | 0.0606 | 0.943 | 1 |
| Germany, Energy Efficiency Act 2023 | 0.3 | 226 | 0.903 | 0.948 | 0.511 | 0.933 | 0.511 | 0.943 | 1 |
| Both totals, published, from 5 MW | 5 | 150 | 0.875 | 0.922 | 0.5 | 0.915 | 0.5 | 0.943 | 1 |
| Both totals, published, from 10 MW | 10 | 109 | 0.832 | 0.879 | 0.475 | 0.875 | 0.475 | 0.943 | 1 |

## 10_robustness_headlines

| changed | power plants' share of scarce water | four states' share | sites of 5 MW or more: scarce water | sites of 5 MW or more: carbon |
| --- | --- | --- | --- | --- |
| the account | 0.839 | 0.785 | 0.922 | 0.933 |
| no site uses water for cooling | 1 | 0.771 | 0.921 | 0.933 |
| towers at every site | 0.715 | 0.796 | 0.923 | 0.933 |
| plants use 35% more water | 0.864 | 0.786 | 0.922 | 0.933 |
| no reservoir evaporation counted | 0.764 | 0.808 | 0.926 | 0.933 |
| power from the own state | 0.797 | 0.787 | 0.925 | 0.931 |
| power from the national grid | 0.852 | 0.836 | 0.931 | 0.931 |
| on-site months at the scarcity cap left out | 0.986 | 0.768 | 0.921 | 0.933 |
| 1,000 redrawn site lists, 5th percentile | 0.821 | 0.656 | 0.882 | 0.901 |
| 1,000 redrawn site lists, 95th percentile | 0.855 | 0.907 | 0.95 | 0.957 |
| one operator left out, lowest | 0.835 | 0.755 | 0.916 | 0.926 |
| one operator left out, highest | 0.845 | 0.839 | 0.931 | 0.945 |

## 10b_robustness_reports

| changed | ratios, carbon | ratios, scarce water | electricity, scarce water | both totals, scarce water | both totals and supplying plants | both totals and grid settled |
| --- | --- | --- | --- | --- | --- | --- |
| as in the paper | 0.955 | 0.956 | 0.729 | 0.678 | 0.338 | 0.0557 |
| perfect reports | 0.952 | 0.955 | 0.727 | 0.677 | 0.333 | 7.11e-17 |
| reports off by 10% | 0.967 | 0.961 | 0.735 | 0.684 | 0.352 | 0.11 |
| only two grid readings | 0.958 | 0.943 | 0.654 | 0.567 | 0.358 | 0.0621 |
| round 7's assumed ranges | 0.962 | 0.979 | 0.848 | 0.832 | 0.399 | 0.0683 |
| wider use level (10-70%) | 0.974 | 0.971 | 0.623 | 0.581 | 0.286 | 0.0472 |
