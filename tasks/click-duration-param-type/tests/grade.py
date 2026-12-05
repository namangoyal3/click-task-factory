import json, sys
import xml.etree.ElementTree as ET

xml, f2p_path, p2p_path = sys.argv[1:4]
status = {}
for tc in ET.parse(xml).getroot().iter("testcase"):
    s = "passed"
    for ch in tc:
        if ch.tag in ("failure", "error"):
            s = "failed"
        elif ch.tag == "skipped":
            s = "skipped"
    status[f"{tc.get('classname')}::{tc.get('name')}"] = s
f2p = json.load(open(f2p_path))
p2p = json.load(open(p2p_path))
# any regression -> 0.0; otherwise share of passing feature tests
bad = [t for t in p2p if status.get(t) == "failed"]
print("regressions:", bad[:5], file=sys.stderr)
if bad:
    print("0.0")
else:
    print(round(sum(status.get(t) == "passed" for t in f2p) / len(f2p), 4))
