#!/usr/bin/env python3
"""
Stage J1 — inject the MSR character-slot CSS into ltx_director.js's <style> template.
Cosmetic only; lifts the .pr-character-* (+ .pr-autocomplete-menu) rules verbatim from cglide-msr.
Transactional + idempotent.
"""
import sys, subprocess, pathlib
TARGET, MSR_REF = "js/ltx_director.js", "cglide-msr"
p = pathlib.Path(TARGET); src = p.read_text()
if ".pr-character-slot" in src:
    print("[skip] character CSS already present."); sys.exit(0)

def fork():
    o = subprocess.run(["git","show",f"{MSR_REF}:js/ltx_director.js"],capture_output=True,text=True)
    if o.returncode: sys.exit(f"[ABORT] cannot read {MSR_REF}:js/ltx_director.js")
    return o.stdout.replace("\r","").splitlines()

fk = fork()
a = next(i for i,l in enumerate(fk) if ".pr-characters-container {" in l)
b = next(i for i,l in enumerate(fk[a:], a) if ".pr-autocomplete-menu {" in l)
css = "\n".join(fk[a:b+1])

anchor = "`;\n\nlet styleEl = document.getElementById(\"prompt-relay-styles\");"
if src.count(anchor) != 1:
    sys.exit(f"[ABORT] style-close anchor matched {src.count(anchor)} (need 1).")
src = src.replace(anchor, "\n  /* --- MSR character reference slots (J1) --- */\n" + css + "\n" + anchor, 1)
p.write_text(src)
print(f"[ok] J1 char CSS injected ({css.count(chr(10))+1} rules-lines)")
