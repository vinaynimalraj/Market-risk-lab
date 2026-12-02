# Upload the real-data update

The previous chronological-workflow upload and cleanup are complete. This update
adds the real-data runner, optional requirements, importer tests, data labels
and a written study. There are no additional obsolete files to remove.

## What to upload

1. Download `Market_Risk_Lab_Real_Data.zip` and extract it.
2. Open the inner `Market_Risk_Lab` folder.
3. Open your existing repository's file upload page.
4. Drag all contents of that folder into the upload area. Include the complete
   `risk_platform` and `example_output` folders, keeping both intact.
5. Confirm paths include `risk_platform/dashboard.html` and
   `example_output/risk_report.html`.
6. Commit with: `Add reproducible real-data risk study and importer checks`.

This is a complete source package: unchanged files can be uploaded with changed
ones. Do not upload the ZIP itself as the project's only source file.

New root files include `run_real_data.py`, `requirements-real-data.txt`,
`test_real_data.py`, `REAL_DATA_STUDY.md` and the tracked `.gitignore`.
The README, setup/verification notes and dashboard have also been updated.

## Check .gitignore

Confirm `.gitignore` exists on GitHub after upload. If your browser omits this
file, create a root file named exactly `.gitignore` with this content:

```
.venv/
__pycache__/
*.pyc
.DS_Store
/reports/
/.real-data-cache/
/real_data_output/
```

## Local study files

The separate `Real_Data_Personal_Snapshot.zip` is for personal reproducibility.
It contains the downloaded price snapshot, its provenance and the real-data
reports. Keep it off GitHub. GitHub browser uploads do not automatically honour
`.gitignore`, so do not manually upload cached prices or real-data report files.
These files are excluded from the source ZIP provided for this upload.

See `START_HERE.md` or the README to run the study locally with Python 3.12.
The normal app launcher opens the simulated example; `run_real_data.py` runs the
fixed real-data research study. Public `REAL_DATA_STUDY.md` contains the numerical
research summary and snapshot identifiers, with the limitations explained.
