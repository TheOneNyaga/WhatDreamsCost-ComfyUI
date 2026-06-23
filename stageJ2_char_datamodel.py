#!/usr/bin/env python3
"""
Stage J2 — character data model in ltx_director.js:
  * characters[] (3 slots) in the parseInitial default
  * pad-to-3 + legacy imageB64 migration on parse (lifted verbatim from cglide-msr)
  * characters in the runtime toSave -> timeline_data widget (what the Python engine reads)
Transactional + idempotent.
"""
import sys, subprocess, pathlib
TARGET, MSR_REF = "js/ltx_director.js", "cglide-msr"
p = pathlib.Path(TARGET); src = p.read_text()
if "parsed.characters = p.characters" in src:
    print("[skip] character data model already present."); sys.exit(0)

def fork():
    o = subprocess.run(["git","show",f"{MSR_REF}:js/ltx_director.js"],capture_output=True,text=True)
    if o.returncode: sys.exit(f"[ABORT] cannot read {MSR_REF}:js/ltx_director.js")
    return o.stdout.replace("\r","").splitlines()

fk = fork()
a = next(i for i,l in enumerate(fk) if "if (Array.isArray(p.characters)) {" in l)
parse_block = "\n".join(fk[a:a+16])   # verified 16-line block, ends at the closing '}'

def rep(s, anc, new, label):
    if s.count(anc) != 1: sys.exit(f"[ABORT] {label} anchor matched {s.count(anc)} (need 1). Nothing written.")
    return s.replace(anc, new, 1)

src = rep(src,
  "    normalStartFrame: 0,\n    normalDurationFrames: 120\n  };",
  "    normalStartFrame: 0,\n    normalDurationFrames: 120,\n    characters: [\n      { images: [], description: \"\" },\n      { images: [], description: \"\" },\n      { images: [], description: \"\" }\n    ]\n  };",
  "default-init")

seg = "      if (Array.isArray(p.segments)) {"
src = rep(src, seg, parse_block + "\n" + seg, "parse-pad")

src = rep(src,
  "      })\n    };\n\n    const jsonStr = JSON.stringify(toSave);",
  "      }),\n      characters: (this.timeline.characters || []).map(c => ({ ...c }))\n    };\n\n    const jsonStr = JSON.stringify(toSave);",
  "serialize")

p.write_text(src)
print("[ok] J2 data model: default + parse-pad + serialize")
