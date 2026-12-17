# Mini SOP: Daily Campaign Data Check

1. Confirm that the export is for the expected date and campaign set.
2. Check that the required columns are present before processing.
3. Run the validator and review `qa_issues.csv`; do not silently discard unexpected errors.
4. Review call volume, connectivity, and failed-call rates in `campaign_summary.csv`.
5. Investigate threshold alerts by rechecking the source export and comparing with an earlier period.
6. Record the campaign, date, observed metric, expected threshold, evidence, and owner.
7. Send a concise Slack update: what changed, the scope, the evidence, and the next action.
8. Close the ticket only after the fix or data change is re-tested and the output is verified.

Never use this practice project to process real customer data without explicit authorization and an approved secure environment.
