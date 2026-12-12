# Consolidated upgrade
Upload the individual files in this package into UFC_dashboard/ufc_dashboard on UFC-Dashboard, keeping the existing deployment path. Preserve any populated portrait registry or live feed. The included reference ZIP is unchanged. Do not upload the enclosing directory.

Corner-neutral predictions are now default for both hypothetical and scheduled matchups. The model is the original fixed-parameter refit, not the augmented candidate. Run `python corner.py` to reproduce the exploratory comparison. The original holdout was previously inspected and is not a new independent test. The original academic results are unchanged.

Live data remains blocked until an authorized provider supplies the normalized JSON contract in SETUP.md. The update script expects a complete post-cutoff history, not a delta. No API credentials are included. Do not enable the workflow until the feed is tested. Copy update_ufc.yml to .github/workflows/update_ufc.yml at the root of the default branch, configure UFC_FEED_URL and optional UFC_FEED_TOKEN in repository Actions secrets, and manually test before relying on the schedule. The workflow targets UFC-Dashboard. Verify write permissions. No live provider or backfill has been verified.

Portrait registry is an empty template: add verified permission-cleared URLs using the existing columns; do not overwrite a populated registry. No image rights are implied. The app has not been browser-tested.
