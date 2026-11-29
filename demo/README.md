# demo — the demonstration client

This directory is a working demonstration of the records product: a fictional
land trust with public records from 2024 onward, a validator that passes on
them, and a compliance board that shows an honest mix of states. It
exists so the board, the receipts, and (later) the Ask box have something real
to run against, and so anyone can fork a realistic vault as a reference.

It is **not** a starting point for a real organization. A real client
instantiates the empty records template and fills it with their own records; it
never copies this seed. See [docs/adr/0001](../docs/adr/0001-demo-identity-in-one-file-generated-seed.md)
for why the demo is generated rather than hand-written.

## What's here

| Path | What it is |
|---|---|
| `org.yaml` | The **only** place the demo's identity lives: name, short name, domain, contact, accent colour, and an SVG logo. |
| `templates/` | The record templates. Tokens like `{{ org_name }}` are filled in at generation time; the identity never appears literally here. |
| `seed.py` | Reads `org.yaml`, renders the templates, and writes the vault under `generated/` as of the one pinned date, `ASOF`. Standard library only; deterministic. |
| `generated/` | The generated vault, committed so it is browsable and so CI can diff it. In the same layout a real vault uses. |
| `check_name_leak.py` | Fails if the identity appears anywhere it should not. |
| `tests/` | Behavioural tests, including a fixture that proves the name-leak guard can fail. |

## Regenerate it

> **What:** rebuild `generated/` from `org.yaml` and `templates/`.
> **Why:** the committed vault must always match its source — CI fails if it
> drifts. **How long:** a second or two. **How you know it worked:** it prints
> the record count and the board summary, and `git status` is clean.

```sh
python3 demo/seed.py
```

## Rename or rebrand it — one edit, one re-run

> **What:** change the demonstration client's identity everywhere at once.
> **Why:** to prove the product's central promise — that a client's identity
> lives in one file. **How long:** under a minute. **How you know it worked:**
> the regenerated `generated/` carries the new identity, the diff touches
> nothing outside `generated/`, and the name-leak check stays green.

1. Edit the five identity fields at the top of [`org.yaml`](org.yaml)
   (`name`, `short_name`, `domain`, `contact`, `accent`). The logo picks up the
   new short name and accent automatically.
2. Run `python3 demo/seed.py`.
3. Commit. The diff is the new identity flowing through the generated vault and
   nothing else.

That is the whole rename. Nothing else in the repository carries the identity,
and CI (`demo/check_name_leak.py`) fails if anything ever does — which is what
makes the one-file rename trustworthy.

## The board is a fixed snapshot, as of one date

The demo has one "as of" instant: `ASOF` near the top of
[`seed.py`](seed.py), printed by `python3 demo/seed.py --print-asof`. It is
currently **2026-10-03T12:00:00Z**. The seed and the evaluation both read it:

- the seed writes the records that exist by that date, and
- `core/evaluate.py` evaluates the board at that same instant, both inside the
  seed (the committed `standing.json`) and in CI (`--now "$(python3 demo/seed.py --print-asof)"`).

Because they share one value, the committed output never depends on the day
the seed or CI happens to run, and at the committed as-of no record is stamped
after the instant the board is evaluated at (a test checks exactly that). The
annual reports follow the as-of; the seed's other records are written at fixed
dates, so an as-of earlier than the latest of them would not keep that
property. `python3 demo/seed.py` with no arguments reproduces
`generated/` exactly. The tests pass other dates to the seed and write into a
temporary directory; they never touch `generated/`.

The annual reports to the Secretary of the Commonwealth follow the as-of date.
The seed writes one for every year from 2024 to the newest one due by
`ASOF` (effective 1 November). History only grows: a later as-of adds reports
and receipts and never removes or renumbers one already written
(invariant 3 in [CLAUDE.md](../CLAUDE.md)). Every other seeded record has a fixed
date.

As of 2026-10-03 the board shows, against the Massachusetts obligations pack:

- **red**: meeting notices. The most recent board-meeting notice was posted
  the day before the meeting, inside the 48-hour window. Two notices in the
  history are late on purpose (see `LATE_NOTICE_INDICES` in `seed.py`); the
  most recent one is why the current row is red.
- **amber**: the annual charity (Form PC) filing. The seed's Form PC filings
  are for 2024 and 2025, and the next falls due on 2026-10-08, five days after
  the as-of and inside the seven-day warning window.
- **green**: the annual report (the 2025 report; the 2026 report is not due
  until 2026-11-01, so it is not generated at this date) and the most recent
  minutes.

The date is 2026-10-03 on purpose. `generated/` is a fixture, and it has to
show a red, an amber and a green so the board's three states are all
exercised. `demo.yml` and `tests/` require that. At this date it does.

This seed does not feed the published demo. The public demo vault lives in
its own records repository, which was seeded once by hand and has since run on
its own intake; none of its workflows reads `generated/`. Moving the as-of here
changes the fixture, not the public board.

### Moving the as-of forward

> **What:** bring the demo up to a newer date. **Why:** so the annual reports
> keep pace with the calendar. **How long:** a minute. **How you know it
> worked:** the seed prints the new date in its board summary, the tests pass,
> and `git diff --stat -- demo/generated` shows only new files plus `index.md`,
> `library/manifest.json` and `standing.json`.

1. Change `ASOF` in [`seed.py`](seed.py).
2. Run `python3 demo/seed.py`.
3. Commit both in one pull request.

The new date needs a deadline that falls inside the seven-day warning window
near it. Without one the board loses its amber, and `demo.yml` and
`test_board_has_a_red_and_an_amber` fail. Check the board summary the seed
prints before you commit.

A real vault is evaluated at real "now"; the pin is only so the demonstration
stays still. The receipts under `generated/.../receipts/` each carry the board
as it honestly stood at that publish, so the history shows the state changing
over time, never a retroactively faked green.

## How CI checks it

[`.github/workflows/demo.yml`](../.github/workflows/demo.yml) runs on every pull
request: it regenerates and fails on drift, runs `core/validate.py` and
`core/evaluate.py` over the generated vault, requires a red and an amber on the
board, runs `check_name_leak.py`, and runs the tests in `tests/`. The name-leak
guard reads the forbidden strings from `org.yaml` at runtime, so it renames
along with the demo; design documents that name the demonstration client
(`README.md`, `docs/`) are prose, not part of the generated vault, and are not
scanned.
