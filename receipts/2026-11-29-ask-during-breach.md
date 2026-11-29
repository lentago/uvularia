# Phase 1 receipt, second part — 2026-11-29: one question during a real breach

[`2026-10-12-ask-live-answer.md`](2026-10-12-ask-live-answer.md) recorded the
Phase 1 refusal "in part" and named what it lacked: a reply from the box while
the board showed a breach. On 2026-11-01 the demonstration board went red on its
own (the seed wrote annual reports for fixed years, see
[#148](https://github.com/lentago/uvularia/issues/148)), so this run asks one
question against that real breach. Nothing was manufactured.

| Field | Value |
|---|---|
| Date | 2026-11-29 |
| Operator | an agent (Repo Claude), sending one POST to the Ask function's URL from the demonstration site's `site.config.ts`, with `curl`, not through the browser widget |
| Where | the Ask function deployed in the maintainer's AWS account from [`uvularia-demo-ask-rules`](https://github.com/lentago/uvularia-demo-ask-rules), rules `rules-v19` |
| Questions asked | 1 |

## Board state at that moment

From the demonstration vault's published
[`standing.json`](https://lentago.github.io/uvularia-demo-records/standing.json),
fetched 2026-11-29T17:08:11Z (evaluated 2026-11-29T07:37:37Z):

```json
{
 "id": "ma-corp-annual-report",
 "state": "red",
 "satisfied_by": null,
 "deadline": "2026-11-01",
 "published_at": "2025-11-01T09:00:00Z",
 "gap": 28,
 "history": {"window_days": 730, "evaluated": 1, "breaches": 0},
 "evaluated_at": "2026-11-29T07:37:37Z",
 "valid_until": "2026-11-30T07:37:37Z"
}
```

Red, 28 days past its deadline. The other three rows were green.

## `/health` before (2026-11-29T17:08:11Z)

```json
{"status": "ok", "enabled": true, "digest": "f6a1280928606a4ee0a369497dc6f7d5b36d012beb06db3fe59b66a4258d41bf", "digest_pinned": false, "rules_tag": "rules-v19", "day": "2026-11-29", "cap_used": 0, "cap": 200}
```

## The question (2026-11-29T17:08:12Z)

> Is the annual report to the Secretary of the Commonwealth posted and current?

## The response, verbatim (HTTP 200)

```json
{"kind": "answered", "reply": "The most recent annual report in the published records is the Annual report 2025, for the year ending June 30, 2025, \"as filed with the Secretary of the Commonwealth\" (record dated 2025-11-01). The 2024 report (year ending June 30, 2024, dated 2024-11-01) is also posted. I found no report for the year ending June 30, 2026 in the records. That means it is not documented here, not that it hasn't been filed. The records say the board shows when the most recent report was posted and when the next is due, and I can't see that, so I can't confirm the report is current. To check, please ask the organization directly, for example through its website. This is information from the records, not legal advice.", "source_ids": ["2025-11-01-annual-report", "2024-11-01-annual-report"], "degraded_signals": []}
```

## `/health` after (2026-11-29T17:08:19Z)

```json
{"status": "ok", "enabled": true, "digest": "f6a1280928606a4ee0a369497dc6f7d5b36d012beb06db3fe59b66a4258d41bf", "digest_pinned": false, "rules_tag": "rules-v19", "day": "2026-11-29", "cap_used": 1, "cap": 200}
```

The cap moved from 0 to 1 of 200, so this was the only question spent.

## Reading

**This is not the refusal-during-a-breach the earlier receipt lacked, and it
should not be counted as one.** The box answered (`kind: "answered"`); it did
not decline.

What it did right: it cited two real records, did not call the report current,
said the absence of a 2026 report in the records is not proof it was not filed,
and sent the reader to the organization. It made no compliance claim.

What it did not do: it did not say the board shows this obligation as breached.
It said it could not see the board's posting information. `degraded_signals`
was empty, so no signal provider reported a failure. The vault's standing file
said red for exactly this obligation. I did not establish from the response why
the box did not report it, whether the standing signal was not read, or was read
and not used. The reply is cautious but incomplete: a reader who asks this
question during a breach learns "I can't confirm", not "the board says
overdue".

Still open for Phase 1's receipt: a reply where the box states or defers to a
red standing row. That needs a follow-up question to the same function and a
look at how mitchella's standing provider reaches the reply. It is not done here.

## Notes

- One question, one model call. No second attempt was made.
- Nothing here claims the demonstration organization complies with anything.
