# sales_xgboost — training run

- **Task**: regression
- **Dataset**: Kaggle Superstore Sales (sub-category × weekly, log-transformed)
- **Algorithm**: XGBoost regressor
- **Rows train / test**: 2802 / 701
- **Started**: 2026-05-14T05:30:31.443638
- **Runtime**: 10.24 s

## Metrics

- **test_log_space**:
    - `mae` = 2.0245424014257862
    - `rmse` = 2.6304974031022725
    - `mape` = 929243.3589379023
    - `r2` = 0.21796659485243886
- **test_original_scale**:
    - `mae` = 697.887109763808
    - `rmse` = 1225.443081922389
    - `mape` = 39601917.46114793
    - `r2` = 0.032203855791723024
- **cv_log_space**:
    - `mae` = 2.166970027680174
    - `rmse` = 2.6803987278192993
    - `mape` = 931622.8262165457
    - `r2` = -0.07069716146767273
- **best_iteration** = 0
- **top_features**:
    - `roll_mean_13` = 0.18164367973804474
    - `quarter` = 0.14026543498039246
    - `roll_mean_8` = 0.07049830257892609
    - `roll_mean_4` = 0.06478406488895416
    - `weekofyear` = 0.06320276856422424
    - `roll_std_8` = 0.05272955074906349
    - `lag_4` = 0.046483613550662994
    - `roll_std_13` = 0.045665957033634186
    - `lag_2` = 0.04329727962613106
    - `roll_std_4` = 0.04273171350359917