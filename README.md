# UFC Fight Outcome Prediction

Machine learning project | Cal Poly San Luis Obispo — Master of Science in Business Analytics

## Project overview

This project investigates whether machine learning can predict the winner of a UFC fight using information available before the fight. We compare fighter physical characteristics, matchup information and historical performance to identify useful predictors and evaluate how well classification models generalize to future fights.

The target is `red_win`: 1 represents a red corner victory and 0 represents a blue corner victory. Draws, no contests and other non-binary outcomes are excluded from supervised classification.

## Data preparation

The cleaned dataset contains 11,441 recorded fights and 102 variables, with no duplicate fight IDs. It includes UFC and other recorded MMA events. The column-role file documents identifiers, contextual information, potential predictors, outcomes and potential leakage variables.

During exploratory analysis, we discovered that nearly all recorded fights before 2010 were labeled as red corner victories. This suggests inconsistent historical corner assignments, although the exact cause has not been established. We therefore restrict the modeling population to eligible UFC fights from January 1, 2010 onward. Earlier recorded fights and non-UFC events can contribute to fighter histories, subject to the reliability of fighter identities and outcomes.

| Dataset summary | Count |
|---|---:|
| Cleaned fight observations | 11,441 |
| Cleaned variables | 102 |
| Engineered variables | 154 |
| Eligible modeling fights | 7,414 |
| Training fights | 5,924 |
| Held-out test fights | 1,490 |
| Final predictors | 61 |

The source datasets contain historical event, fighter and fight-level statistics. Original dataset links and licensing details should be added to the repository before public redistribution; they are not established by the supplied results archives.

## Feature engineering

Historical predictors are calculated using fights strictly earlier than the fight being predicted. Same-day results are excluded from each other's histories to avoid relying on an unknown within-day ordering.

Features include:

- Fighter age, height, reach, stance, weight class and title-fight status.
- Recorded fight experience, wins, losses, win rate, recent performance and winning streaks.
- Historical striking accuracy, knockdowns, takedown accuracy, submission attempts and control time.
- Days since the previous recorded fight and red-minus-blue differences in fighter characteristics and historical performance.

Current-fight outcomes and performance statistics, as well as potentially future-informed career aggregates, are excluded from direct model inputs.

## Modeling methodology

We use a chronological train-test split rather than randomly splitting fights. The held-out test period begins on September 2, 2023. Five expanding, date-grouped cross-validation folds are used for training and model selection, with both outcome classes represented in each fold. Missing-value handling, categorical encoding and scaling are performed within model preprocessing pipelines as appropriate.

The project evaluates 16 model configurations, including a majority-class baseline, logistic regression, K-nearest neighbors, linear and quadratic discriminant analysis, decision trees, bagging, random forest, gradient boosting, support vector machines, tuned variants, soft voting and temporal stacking.

Balanced accuracy is the primary model-selection metric because red and blue corner wins are not equally represented. Accuracy, class recall, macro F1, ROC-AUC and Brier score provide additional perspectives on classification and probability quality.

## Results

The tuned random forest achieved the highest chronological validation balanced accuracy (60.38%) and was selected before examining held-out test performance.

| Model | CV balanced accuracy | Test accuracy | Test balanced accuracy | Test ROC-AUC |
|---|---:|---:|---:|---:|
| Tuned random forest (selected) | 60.38% | 63.02% | 63.23% | 0.6808 |
| Temporal stacking | 59.79% | 64.30% | 63.99% | 0.6816 |
| Soft voting | 59.51% | 64.09% | 62.86% | 0.6817 |
| Logistic regression | 59.13% | 62.48% | 62.50% | 0.6719 |
| Random forest | 58.89% | 64.56% | 63.28% | 0.6727 |
| Majority-class baseline | 50.00% | 55.84% | 50.00% | 0.5000 |

The selected model correctly predicted 939 of 1,490 held-out fights, improving accuracy by 7.18 percentage points and balanced accuracy by 13.23 percentage points over the baseline. Its blue corner recall was 65.05%, red corner recall was 61.42%, macro F1 was 0.6291 and Brier score was 0.2327.

Although temporal stacking achieved higher test balanced accuracy, we retain the tuned random forest because selecting a different model based on test results would compromise the independence of the test evaluation.

### Feature group comparison

A separate logistic regression experiment evaluates the contribution of different predictor groups using chronological cross-validation.

| Feature group | Mean balanced accuracy | Mean ROC-AUC |
|---|---:|---:|
| Physical and matchup | 60.22% | 0.6329 |
| Historical only | 55.56% | 0.5785 |
| Combined | 59.12% | 0.6388 |

Adding historical features slightly improved ROC-AUC but did not improve balanced accuracy relative to physical and matchup features alone. This finding applies to the logistic regression experiment and does not establish the effect of those features on every model.

### Interpretation

Permutation importance for the selected random forest identifies age difference as the strongest individual predictor, followed by red fighter age and recent win-rate difference. Historical takedown performance and prior win rates also contribute. These associations are predictive, not evidence of causation.

The analysis notebook additionally examines learning curves, performance by weight class and fighter experience, probability calibration and prediction errors. These analyses are descriptive and are not used to reselect the final model on the test set.

## Limitations

- Historical corner assignments show a substantial distribution shift around 2010; the original cause remains unconfirmed.
- Recorded fight histories may be incomplete, especially for fighters with experience outside the covered events.
- Fighter profile measurements may not reflect the exact date of each historical fight, and some performance measurements may be missing or inconsistently recorded.
- The event-name-based UFC classification is an approximation that should be checked against original event records.
- Model probabilities are imperfectly calibrated, and fight outcomes remain uncertain. The results do not establish profitability or suitability for wagering.
- The test evaluation uses earlier recorded outcomes as they become available, rather than forecasting an entire future period from one fixed information date.

## Repository files and reproduction

Keep the files in one working directory (or upload the relevant inputs to each Colab session).

| File | Purpose |
|---|---|
| `01_data_exploration.ipynb` | Initial data investigation; requires `master.csv` |
| `02_data_cleaning.ipynb` | Cleaning and validation; requires `master.csv` |
| `03_model_implementation.ipynb` | Section 7; requires both cleaned CSVs |
| `04_model_analysis.ipynb` | Section 8; requires implementation ZIP |
| `05_executive_summary.ipynb` | Executive summary; requires both results ZIPs |
| `ufc_cleaned.csv`, `ufc_column_roles.csv` | Cleaned inputs |
| `ufc_implementation_results.zip` | Archived reference model results |
| `ufc_analysis_results.zip` | Reference analysis plus new corner diagnostics |
| `CHANGELOG.md` | Revision and verification notes |

Run notebooks in numeric order. The raw `master.csv` is not supplied; obtain the original public source and verify its license. The archived exports allow Sections 8 and the executive summary to run without repeating the full training pipeline. If rerunning Section 7, regenerate Section 8 and reconcile all numerical narratives with the new results. The dashboard is separate team work and is not included here.

## Corner assignment analysis

Of 7,414 eligible fights, 4,302 (58.03%) were red wins. The nominal exact binomial p-value is 1.49e-43 against 50%, with a 95% interval of 56.89%–59.15%; repeated fighters and events limit independence. Red fighters averaged 8.41 prior recorded fights versus 5.88 for blue, and among complete pairs prior win rates averaged 65.80% versus 61.63%. These are associations, not causal effects.

A separate training-only random forest refit in scikit-learn 1.8.0 produced 62.21% test accuracy, distinct from the archived 63.02%. Swapping corner inputs changed the original fighter's predicted probability by 3.20 percentage points on average in absolute terms, and crossed the 50% threshold in 18.32% of matchups. This diagnostic is not a replacement for the archived model. Dashboard predictions must use the actual deployed pipeline and consistent historical snapshots.

## Conclusion

Pre-fight information provides measurable predictive value for UFC fight outcomes. The tuned random forest outperformed the majority-class baseline on held-out fights, but its moderate accuracy and imperfect probability calibration highlight the uncertainty of individual matchups. The project demonstrates the importance of historical data validation, leakage prevention, chronological evaluation and careful interpretation of machine learning results.

## Contributors

Cal Poly San Luis Obispo — MS Business Analytics project team.
