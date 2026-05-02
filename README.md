# NBA Video Search Demo

A Claude Code-driven NBA play search. The skill takes a rich filter dict,
fetches plays + clips from public NBA endpoints, computes auto-stats, and
writes `state/current.json`. The website renders that file.

## Run it

Two terminals:

**Terminal 1 — website**

```bash
cd web && npm install && npm run dev
```

Open http://localhost:3000.

**Terminal 2 — Claude Code (or directly)**

In Claude Code, ask any NBA question. Claude invokes `/nba-search` which
runs:

```bash
python -m lib.nba_search '<json-dict>'
```

The website auto-refreshes when the state file updates.

## Tests

```bash
.venv/bin/pytest
```

## Demo prompt

> "Show Deni Avdija paint finishes vs San Antonio this series, with vs without Wembanyama on the court."
