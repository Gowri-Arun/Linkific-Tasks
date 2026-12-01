# Day 14: Explainable Loan Approval Prediction

## Overview
This educational project predicts historical loan approval labels using application attributes. It is **not** a creditworthiness, repayment-risk, or lending-decision system.

## Dataset
The notebook downloads a public copy of the Dream Housing Finance / Loan Prediction training data: [CSV source](https://raw.githubusercontent.com/ybifoundation/Dataset/main/Loan%20Eligibility%20Prediction.csv). The source contains 614 records and 13 columns after loading. For the original competition context, see [Analytics Vidhya Loan Prediction III](https://datahack.analyticsvidhya.com/contest/practice-problem-loan-prediction-iii/). To run manually, download its training CSV or allow the notebook to fetch the linked CSV. The dataset is not redistributed here.

## Project structure
```text
Day-14/
  loan_approval_prediction.ipynb
  model_evaluation.csv
  fairness_analysis.csv
  threshold_analysis.csv
  loan_approval_model.joblib
  model_metadata.json
  screenshots/
```

## Installation and execution
```bash
pip install -r requirements.txt
jupyter notebook loan_approval_prediction.ipynb
```
Run all cells from the `Day-14` directory. The notebook downloads data, trains models, exports results, saves figures, and verifies model reload behavior.

## Preprocessing
`Customer_ID` is removed as an identifier; 0 exact duplicates were removed. The target is encoded as approved=`1`, not approved=`0`. Gender is excluded from predictive features and retained only for the fairness audit. A stratified 80:20 split uses `random_state=42`. Numerical columns use median imputation and scaling; categorical columns use most-frequent imputation and one-hot encoding. These transformations are inside Scikit-learn pipelines and fit only on training data.

## Model comparison
The final model was selected by mean five-fold training F1, never held-out test performance.

| model                 |   accuracy |   precision |   recall |   f1_score |   balanced_accuracy |   roc_auc |   false_positives |   false_negatives |   cv_f1_mean |   cv_f1_std |
|:----------------------|-----------:|------------:|---------:|-----------:|--------------------:|----------:|------------------:|------------------:|-------------:|------------:|
| Logistic Regression   |      0.805 |       0.802 |    0.953 |      0.871 |               0.713 |     0.802 |                20 |                 4 |        0.870 |       0.007 |
| Random Forest         |      0.805 |       0.802 |    0.953 |      0.871 |               0.713 |     0.812 |                20 |                 4 |        0.867 |       0.008 |
| Decision Tree         |      0.797 |       0.812 |    0.918 |      0.862 |               0.722 |     0.687 |                18 |                 7 |        0.843 |       0.018 |
| Dummy (most frequent) |      0.691 |       0.691 |    1.000 |      0.817 |               0.500 |     0.500 |                38 |                 0 |        0.814 |       0.003 |

**Selection:** Logistic Regression had the largest mean cross-validation F1 (0.870 +/- 0.007). Accuracy alone is insufficient because it can obscure uneven errors across classes. A false positive is a historically non-approved record predicted approved; a false negative is a historically approved record predicted non-approved. Neither establishes a financial outcome.

## Explainability
The highest permutation-importance inputs were **Credit_History, Coapplicant_Income, Education**. These are global model associations, not causal effects or individual explanations. Logistic-regression coefficients are reported in log-odds space in the notebook with transformed feature names mapped correctly.

## Fairness analysis
Gender-group results on the held-out test data:

| gender   |   test_samples | small_group_flag   |   historical_approval_rate |   predicted_approval_rate |   accuracy |   true_positive_rate |   false_positive_rate |   false_negative_rate |   demographic_parity_difference |   equal_opportunity_difference |
|:---------|---------------:|:-------------------|---------------------------:|--------------------------:|-----------:|---------------------:|----------------------:|----------------------:|--------------------------------:|-------------------------------:|
| Female   |             27 | False              |                      0.630 |                     0.778 |      0.704 |                0.882 |                 0.600 |                 0.118 |                           0.056 |                          0.088 |
| Male     |             96 | False              |                      0.708 |                     0.833 |      0.833 |                0.971 |                 0.500 |                 0.029 |                           0.056 |                          0.088 |

Demographic parity difference is 0.056 and equal opportunity difference is 0.088 across eligible groups (at least 10 samples). Historical decisions can encode existing bias; removing gender does not remove proxy discrimination. Small groups and undefined rates require caution. Observed disparities do not independently prove discrimination, and this educational audit does not establish regulatory compliance or real-world lending suitability.

## Threshold analysis
Out-of-fold training probabilities selected an F1 threshold of **0.2**; 0.5 remains the usual default. Lower thresholds generally predict more historical approvals and can raise false positives, while higher thresholds generally do the reverse. This threshold is not financially optimal because repayment outcomes and lending costs are unavailable.

## Sample predictions
Synthetic demonstration profiles are not included in any metric.

| profile                  |   approval_probability |   predicted_class_at_selected_threshold |
|:-------------------------|-----------------------:|----------------------------------------:|
| Strong financial profile |                  0.801 |                                       1 |
| Weak financial profile   |                  0.031 |                                       0 |
| Borderline profile       |                  0.880 |                                       1 |
| Missing information      |                  0.832 |                                       1 |
| Unseen categorical value |                  0.831 |                                       1 |

## Visualizations
![Class distribution](screenshots/class_distribution.png)
![Exploratory analysis](screenshots/exploratory_analysis.png)
![Model comparison](screenshots/model_comparison.png)
![Confusion matrices](screenshots/confusion_matrices.png)
![ROC curves](screenshots/roc_curves.png)
![Feature importance](screenshots/feature_importance.png)
![Fairness analysis](screenshots/fairness_analysis.png)
![Threshold analysis](screenshots/threshold_analysis.png)
![Sample predictions](screenshots/sample_predictions.png)

## Limitations and responsible use
This small historical dataset has missing values, class imbalance, possible historical-label bias, no repayment outcomes, and limited generalizability. Predictions and disagreement with labels must not be treated as evidence of financial loss, error, fairness, or applicant suitability.
