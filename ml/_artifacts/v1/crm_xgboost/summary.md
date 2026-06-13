# crm_xgboost — training run

- **Task**: classification
- **Dataset**: UCI / Kaggle — Online Shoppers Purchasing Intention
- **Algorithm**: XGBoost binary classifier
- **Rows train / test**: 9864 / 2466
- **Started**: 2026-05-14T05:32:25.190803
- **Runtime**: 9.37 s

## Metrics

- **test**:
    - `accuracy` = 0.8828061638280617
    - `precision` = 0.6049661399548533
    - `recall` = 0.7015706806282722
    - `f1` = 0.6496969696969697
    - `roc_auc` = 0.9223226577966255
- **pos_weight** = 5.463958060288335
- **class_balance**:
    - `0` = 10422
    - `1` = 1908
- **top_features**:
    - `PageValues` = 0.19264864921569824
    - `Month_Nov` = 0.10553736984729767
    - `Month_May` = 0.09413585066795349
    - `Month_Mar` = 0.08630335330963135
    - `Month_Sep` = 0.04778021201491356
    - `VisitorType_New_Visitor` = 0.025169778615236282
    - `VisitorType_Returning_Visitor` = 0.02448449656367302
    - `Month_Aug` = 0.024049559608101845
    - `Month_Oct` = 0.02345542050898075
    - `Month_June` = 0.02341061271727085