# maintenance_rf — training run

- **Task**: classification
- **Dataset**: Kaggle / UCI — AI4I 2020 Predictive Maintenance
- **Algorithm**: Random Forest classifier
- **Rows train / test**: 8000 / 2000
- **Started**: 2026-05-14T05:33:37.384244
- **Runtime**: 4.7 s

## Metrics

- **test**:
    - `accuracy` = 0.983
    - `precision` = 0.7931034482758621
    - `recall` = 0.6764705882352942
    - `f1` = 0.7301587301587301
    - `roc_auc` = 0.9713646328096455
- **class_balance**:
    - `0` = 9661
    - `1` = 339
- **top_features**:
    - `Torque [Nm]` = 0.32918883042152586
    - `Rotational speed [rpm]` = 0.3103415709688318
    - `Tool wear [min]` = 0.216796062558112
    - `Air temperature [K]` = 0.08906773891784558
    - `Process temperature [K]` = 0.05460579713368471