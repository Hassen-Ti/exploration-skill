#!/bin/bash
# K02.3 reproduction on a scratch run: standard profile, 3 dry angles, dry angle-gap,
# two unread blind rounds, then extend --rounds 6, then next.
W=$1; L="python3 -I $W/ledger.py"; R=$W/k023
rm -rf $R
$L init $R --mode explore --question q --angle "A | a" --angle "B | b" --angle "C | c" --profile standard --presence headless > /dev/null
dry(){ # $1 round $2 kind $3 angle-or-empty $4 readline
  printf '# Round %s\n\n%s\n\nZERO ITEMS\n' "$1" "$4" > $R/rounds/r$1-candidates.md
  if [ -n "$3" ]; then printf '{"round":"%s","kind":"%s","angle":"%s","verdicts":[]}' "$1" "$2" "$3" > $R/rounds/r$1-verdicts.json
  else printf '{"round":"%s","kind":"%s","verdicts":[]}' "$1" "$2" > $R/rounds/r$1-verdicts.json; fi
  $L record $R | python3 -I -c "import json,sys;d=json.load(sys.stdin);print('record r$1:',d.get('kind'),d.get('angle'),d.get('outcome'),'next=',d.get('next'))"
}
mkdir -p $R/rounds
echo "next: $($L next $R | tr -d '\n ')"
dry 01 items A1 "Read: 10/10"
dry 02 items A2 "Read: 10/10"
dry 03 items A3 "Read: 10/10"
dry 04 angles "" "Read: 10/10"
dry 05 blind "" "Read: 0/5"
dry 06 blind "" "Read: 0/5"
echo "--- before extend"
python3 -I -c "
import json;s=json.load(open('$R/state.json'));i=s['investigations'][0]
print('total_rounds',s['counters']['total_rounds'],'stop',i['stop'],'closures',i['closures'],'gap_checked_at',i['gap_checked_at'],'blind_checked_at',i['blind_checked_at'],'blind_blocked',i.get('blind_blocked'),'coverage',i.get('coverage_estimate'))
print([(a['id'],a['status']) for a in i['angles']])"
echo "--- extend --rounds 6"
$L extend $R --rounds 6 | python3 -I -c "import json,sys;d=json.load(sys.stdin);print('extend next=',d['next'])"
echo "--- next"
$L next $R | tr -d '\n'; echo
echo "--- after"
python3 -I -c "
import json;s=json.load(open('$R/state.json'));i=s['investigations'][0]
print('total_rounds',s['counters']['total_rounds'],'stop',i['stop'],'blind_checked_at',i['blind_checked_at'],'closures',i['closures'],'blind_blocked',i.get('blind_blocked'),'coverage',i.get('coverage_estimate'))"
