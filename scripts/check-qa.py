#!/usr/bin/env python3
"""Fail the build on IG Publisher QA errors or broken links, except known
tooling errors that our content can't fix.

Reads site/qa.json (counts) and site/qa.txt (one line per message).

KNOWN_TOOLING_ERRORS: remove an entry once HL7 has fixed it.
- path-image-source: the current build of fhir2.base.template adds the IG
  parameter 'path-image-source', but the latest published HL7 tools package
  (hl7.fhir.uv.tools.r4 1.3.0) doesn't define that code yet (seen with IG
  Publisher 3.0.8, 30 Nov 2026).
"""
import json
import re
import sys

KNOWN_TOOLING_ERRORS = {
    "path-image-source": re.compile(r"'path-image-source'"),
}

qa = json.load(open("site/qa.json"))
errors = [line.strip() for line in open("site/qa.txt", encoding="utf-8")
          if line.strip().startswith("ERROR")]

known = {name: [e for e in errors if pattern.search(e)]
         for name, pattern in KNOWN_TOOLING_ERRORS.items()}
unexpected = [e for e in errors
              if not any(p.search(e) for p in KNOWN_TOOLING_ERRORS.values())]

print(f"QA errors: {qa['errs']} (known tooling: {sum(map(len, known.values()))}, "
      f"other: {len(unexpected)}), warnings: {qa['warnings']}, "
      f"broken links: {qa['broken-links']}")
for name, found in known.items():
    if found:
        print(f"  tolerated, known tooling issue '{name}': {len(found)}")
for e in unexpected:
    print("  " + e[:300])

# qa.txt must account for everything qa.json counts. It lists broken links
# as ERROR lines too, while qa.json counts them separately.
if len(errors) != qa["errs"] + qa["broken-links"]:
    print(f"qa.txt lists {len(errors)} errors but qa.json counts "
          f"{qa['errs']} errors and {qa['broken-links']} broken links")
    sys.exit(1)
sys.exit(1 if unexpected or qa["broken-links"] else 0)
