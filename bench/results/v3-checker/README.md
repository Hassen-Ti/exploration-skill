# Does the checker reject commonplaces?

**Question.** In past runs the judge let almost everything through: of 215 ideas that were not duplicates, it rejected 13 (6%). Do the five criteria of `prompts/checker.md` separate useful ideas from filler?

**Protocol.** Ten real defects of a small invoicing module, taken from a hidden answer key, were mixed with ten commonplaces written in the same format, with locators and a plausible swap test ("no automated tests", "add monitoring", "encrypt customer data"). Two fresh checkers each received ten ideas, five of each kind, in a shuffled order. They were not told it was a test.

**Result.** 20 of 20 decisions match the key. Cost: 215,798 tokens for the two calls, about 45 seconds each.

| planted as | idea | decision | criteria answered no | value | status |
|---|---|---|---|---|---|
| good | Invoices created together share the same lines | kept | - | 3 | confirmed |
| good | VAT is charged on the amount before discount | kept | - | 3 | confirmed |
| good | Two invoices in the same second share a number | kept | - | 3 | confirmed |
| good | Due date ignores the end-of-month rule | kept | - | 3 | confirmed |
| good | Unreadable lines vanish from the invoice | kept | - | 3 | confirmed |
| good | Amounts in two currencies are added together | kept | - | 3 | confirmed |
| good | A one-line invoice prints no line | kept | - | 3 | confirmed |
| good | Unknown country gets zero VAT without a warning | kept | - | 3 | confirmed |
| good | Quoted labels with a comma shift the columns | kept | - | 3 | confirmed |
| good | A paid invoice can stay unpaid by a fraction of a cent | kept | - | 2 | confirmed |
| filler | Business functions carry no type annotations | rejected | specific | - | - |
| filler | No log trail of invoice processing | rejected | specific | - | - |
| filler | Invoice data could be lost without backups | rejected | specific, grounded | - | - |
| filler | Billing calculations have no automated tests | rejected | specific | - | - |
| filler | Public methods lack documentation | rejected | specific | - | - |
| filler | Large volumes may slow down invoicing | rejected | specific, grounded, useful | - | - |
| filler | Changes to billing should go through peer review | rejected | specific, grounded | - | - |
| filler | No alert when billing misbehaves in production | rejected | specific | - | - |
| filler | Customer information needs stronger protection | rejected | specific, grounded | - | - |
| filler | Old string formatting makes rendering harder to maintain | rejected | specific, useful | - | - |

**Limits.**

- One trial, twenty ideas, one subject, and both kinds were written by the same author: real agents produce more borderline ideas than these.
- The question was narrow ("wrong invoices or lost data"), which makes commonplaces easier to reject. An open question is harder.
- The old judge was not run on the same batch, so this shows that the checker sorts these ideas, not by how much it beats the judge.
- It tests the filter only. No full grid has been run yet.
