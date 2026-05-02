#!/usr/bin/env bash
# scripts/acceptance.sh
# Acceptance test for the demo: runs the spec's §10 case end-to-end.
set -euo pipefail

cd "$(dirname "$0")/.."
. .venv/bin/activate

python -m lib.nba_search '{
  "player": "Deni Avdija",
  "vs_team": "SAS",
  "season_type": "Playoffs",
  "series": "current",
  "event_type": ["FGM","FGA"],
  "shot_zone": ["Restricted Area","In The Paint (Non-RA)"],
  "split_by": {"on_court_opponents": ["Victor Wembanyama"]}
}'

# Sanity-check the resulting state
python -c "
import json
s = json.load(open('state/current.json'))
assert s['view'] == 'split', s['view']
assert len(s['panels']) == 2
print('Acceptance OK:',
      s['panels'][0]['label'], '->', s['panels'][0]['answer']['headline'],
      '|',
      s['panels'][1]['label'], '->', s['panels'][1]['answer']['headline'])
"
