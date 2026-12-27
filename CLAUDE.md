# PencilScreen workspace

This repository is **public**. Prospects, CRM, outreach, strategy, finance and reports are git-ignored and backed up outside git. Never force-add them, and never commit names, emails, client files or secrets.

## Start of each session
1. If `Autonomous-Business/00_Executive/` is missing, restore the newest `PencilScreen_workspace_*.zip` from the owner's Google Drive folder "PencilScreen (private)". It holds the whole repository, including git history.
2. Read `00_Executive/Current_Status.md`, `Next_Actions.csv` and `Approval_Queue.md`.
3. Run `python 09_Operations/Automation/daily.py`.

## Never without the owner's approval
Send messages, spend money, publish, open accounts, sign anything, or touch payment settings.

## Product rules
- `03_Product/Source_Code/engine.mjs` is the only place rules live. The site and the reports both use it. Change a rule, its test and its guide together.
- Cite the SBA document for every rule. Published third-party guides are often wrong.
- Reports are a screen. Never call them an audit, valuation, quality of earnings report or loan decision.
- Never present forecasts as results, or a drafted workflow as running.

## Commands, from `Autonomous-Business/`
- Tests: `node --test 03_Product/Tests/engine.test.mjs` and `python -m pytest -q 03_Product/Tests`
- Report: `python 03_Product/Source_Code/deliver.py intake.xlsx outdir`
- Site: `python 05_Website/Source_Code/build.py 05_Website/dist` (add `--production` for a public build)
- Python packages: `pip install -r requirements.txt`. LibreOffice and Chromium are also needed.
