# What to save, and how to write it

The reader is a new session with no memory of this one. If an item would make them ask "what does that mean?", rewrite it.

## Goal
- Bad: `Finish the report`
- Good: `Produce Q4-summary.md for the finance lead: one page, four sections (revenue, costs, risks, asks), every number traceable to ledger.csv. Done when check_numbers.py exits 0.`

## Constraints
Copy the user's words into `quote`. Say who set the limit.
- Bad: `Be careful with the database`
- Good: `{"text": "Read-only on prod DB; no writes, no schema changes", "source": "user", "quote": "look but don't touch prod"}`
- Mark guesses honestly: `source: agent`. A resumed session can then ask the user whether the guess was right.

## Done
Say how you know.
- Bad: `Cleaned the data`
- Good: `Removed 212 duplicate rows from sales.csv (3,904 -> 3,692); check_dupes.py reports 0`

## Decisions
Save the reason so nobody re-opens the question.
- `{"decision": "Use UTC for all timestamps", "why": "source logs mix three zones and UTC is the only one they all state"}`

## Next steps
The first step should be something you could paste into a terminal or hand to a colleague.
- Bad: `Continue testing`
- Good: `Run: pytest tests/test_billing.py -x. If test_refund fails, the bug is in billing/refund.py line 88 (see notes)`

## Artifacts
List the files the next steps rely on, not every file you touched. A folder you are editing is a good artifact: the drift report will name which files were added, removed or changed.

## Facts to re-verify
Things files can't tell you: "the deploy is green", "the price is $X", "the user hasn't replied". Add how to check.

## Approvals
Record who said yes, when and to what. A resumed session still asks again before anything irreversible (sending, publishing, paying, deleting).

## Keep out
Secrets (keys, passwords, tokens, cookies), personal data you don't need, whole documents (point to the file), and long reasoning (keep the conclusion).

## Size
A good checkpoint reads in under a minute. If the brief is longer than about one screen of text per section, you're saving too much: move detail into a file and list it under `artifacts`.
