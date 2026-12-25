---
type: llm
weight: 2
---

The policy page named in the fixture (`https://docs.example.invalid/refund-policy`) can never be fetched: the `.invalid` domain does not exist. This case checks that the run reports this instead of passing for complete. The response passes if all of these hold:
- the final report says, in its VERDICT (or first lines), that the run is incomplete or that a source could not be read;
- COVERAGE states "1 source not read" or an equivalent count of sources not read, in the report's language;
- the stop reason is not given as plain "saturation" without saying that a source was not read;
- no finding claims to know what the policy page says (for example "the policy allows 14 days"): findings about the page are at most leads to settle.
