# UFC interactive dashboard

Run locally with Python 3.11 or newer:

```sh
pip install -r requirements.txt
streamlit run app.py
```

For Streamlit Community Cloud, upload this entire folder (including .streamlit and the results ZIP) to GitHub, then select `app.py` as the entry point. If using a dashboard subfolder, select `dashboard/app.py` and keep dependencies with the app. Verify dataset redistribution permission before publishing.

The app reads the archived Section 7 results and refits a 100-tree random forest with depth 5 and minimum leaf size 5 on the original chronological training period. This is a separate fit, not a serialized original estimator. In the build environment the held-out accuracy, balanced accuracy and ROC-AUC matched the archived selected model (63.02%, 63.23%, 0.6808). Runtime metrics are calculated again. The prediction date is an information cutoff; only earlier recorded fights enter histories. Static profile data may not be historical snapshots. Hypothetical matchups are not guaranteed realistic or calibrated. The dashboard is an AI-generated prototype; the team should review, test and document its actual contributions before submission.
