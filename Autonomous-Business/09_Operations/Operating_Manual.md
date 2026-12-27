# Operating manual

## Deliver an order
1. Confirm payment in the payment account, not from an email.
2. Save the intake in `orders/<id>/`. This folder never goes into git.
3. Run `python 03_Product/Source_Code/deliver.py orders/<id>/intake.xlsx orders/<id>/out`.
4. Check every source figure against the documents. Read the memo once as the client.
5. Send it, update the CRM, and add the collected amount to the ledger with payment evidence.
6. Write the delivery date in `orders/<id>/delivered.txt`. Delete source files after 30 days; the daily check lists them.

## Daily check
Run `python 09_Operations/Automation/daily.py`. It runs the tests, checks the SBA document, its version list and new SBA notices, lists follow-ups due, checks the workspace for private files in git, and writes a dated report. A failed test stops deliveries.

## When something goes wrong
- **Test fails:** stop deliveries, fix, rerun.
- **SBA document or version list changes:** pause sales, compare the text, update `RULES`, the tests and the guides together.
- **Client finds an error:** correct it the same day, refund if the verdict changes, add a test.
- **Private data in git:** make the repository private, tell the owner, then clean the history.

## What the monitor misses
Lender-specific rules, state law, and SBA changes made outside its document list. The daily check fails on any new SBA notice until someone reads it and records the effect in `sba_notices.json`. On December 27, 2026 a manual read found that Notice 5000-883564 had changed the equity rule on November 11; that is why the check exists.

## Needs the owner
Spending, sending, publishing, contracts, accounts, identity checks and payment settings.
