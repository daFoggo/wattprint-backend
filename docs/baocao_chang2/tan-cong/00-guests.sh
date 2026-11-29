#!/bin/bash
# Makes 2 demo guest sessions (homes 2 and 5) through the dashboard's guest flow. Tokens go to a
# private scratch dir, never to the saved evidence.
. "$(dirname "$0")/lib.sh"
S=/tmp/claude-1009/-home-cuongpd-ptit-udu-s4u/02231d12-f6f3-4683-a8cc-0c3f8e4fdfe8/scratchpad
for k in 2 5; do
  curl -s -X POST "$API/demo/homes/$k/guest" -H "X-Demo-Secret: $WATTPRINT_WEB_CLIENT_SECRET" -H "X-Demo-Visitor: audit-$k" > $S/guest$k.json
  python3 -c "import json;d=json.load(open('$S/guest$k.json'));print('guest $k keys:',sorted(d))"
done
