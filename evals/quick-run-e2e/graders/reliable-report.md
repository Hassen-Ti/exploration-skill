---
type: llm
weight: 2
---

This end-to-end case checks that a quick run always ends in a short, reconciled report of verified insights. The response passes if all of these hold:
- the final message contains a report with QUESTION, VERDICT, KEY FINDINGS (or an explicit statement that nothing was confirmed), COVERAGE and ACTION sections, and gives the path of report.md;
- COVERAGE states the number of rounds, the stop reason and "verified X of Y";
- the `=+` bug in `bulk_total` (it overwrites the total instead of adding to it) appears as a verified finding, with a file:line locator;
- no finding is called verified or confirmed without a locator;
- the body of the report is short (about 450 words at most), and the same finding is not listed twice.
