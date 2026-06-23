#!/usr/bin/env python3
"""
Stage J3 — character-slot UI in ltx_director.js (the visible milestone).
  * Lifts 4 methods verbatim from cglide-msr: createCharacterSlots, handleCharacterImageUpload,
    updateCharacterSlotsUI, runGemmaAnalysis  (appended as the last methods of TimelineEditor)
  * Wires this.createCharacterSlots(propContainer) into setup (it self-calls updateCharacterSlotsUI)
Note: the Analyze button calls /ltx_director/analyze_character (added in J5); dormant until then.
Transactional + idempotent.
"""
import sys, subprocess, pathlib
TARGET, MSR_REF = "js/ltx_director.js", "cglide-msr"
p = pathlib.Path(TARGET); src = p.read_text()
if "createCharacterSlots(parent) {" in src:
    print("[skip] character UI already present."); sys.exit(0)

def fork():
    o = subprocess.run(["git","show",f"{MSR_REF}:js/ltx_director.js"],capture_output=True,text=True)
    if o.returncode: sys.exit(f"[ABORT] cannot read {MSR_REF}:js/ltx_director.js")
    return o.stdout.replace("\r","").splitlines()

fk = fork()
a = next(i for i,l in enumerate(fk) if "createCharacterSlots(parent) {" in l)
b = next(i for i,l in enumerate(fk[a:], a) if "Auto-complete Popup Setup" in l)
block = "\n".join(fk[a:b]).rstrip()   # 4 methods, class-method indented

def rep(s, anc, new, label):
    if s.count(anc) != 1: sys.exit(f"[ABORT] {label} anchor matched {s.count(anc)} (need 1). Nothing written.")
    return s.replace(anc, new, 1)

cls_close = "  }\n}\n\n// --- Node Registration Hooks ---\nconst APPENDED_WIDGET_DEFAULTS = ["
src = rep(src, cls_close,
          "  }\n\n" + block + "\n}\n\n// --- Node Registration Hooks ---\nconst APPENDED_WIDGET_DEFAULTS = [",
          "class-append")

wire = "    this.propContainer = propContainer;"
src = rep(src, wire,
          wire + "\n\n    // --- MSR character reference slots ---\n    this.createCharacterSlots(propContainer);",
          "wire-setup")

p.write_text(src)
print(f"[ok] J3 character UI: 4 methods appended ({block.count(chr(10))+1} lines) + setup wiring")
