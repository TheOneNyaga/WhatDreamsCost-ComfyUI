#!/usr/bin/env python3
"""
Stage J3-fix — stop the character row from overlapping the segment-prompt box.
Root cause: createCharacterSlots was appended INTO the fixed-height propContainer
(the segment-prompt area), and the node height never reserved space for it.
Fix: (1) relocate the slot row to its own place in the editor column (a sibling in
this.wrapper, below the prompts), and (2) reserve CHARACTERS_ROW_HEIGHT in computeSize
so the node grows to fit it.
Transactional + idempotent. No code lifted; small local wiring edits only.
"""
import sys, pathlib
TARGET = "js/ltx_director.js"
p = pathlib.Path(TARGET); src = p.read_text()
if "CHARACTERS_ROW_HEIGHT" in src:
    print("[skip] J3-fix already applied."); sys.exit(0)

def rep(s, anc, new, label):
    if s.count(anc) != 1: sys.exit(f"[ABORT] {label} anchor matched {s.count(anc)} (need 1). Nothing written.")
    return s.replace(anc, new, 1)

src = rep(src,
  "const CANVAS_HEIGHT = RULER_HEIGHT + BLOCK_HEIGHT + MOTION_TRACK_HEIGHT + AUDIO_TRACK_HEIGHT;",
  "const CANVAS_HEIGHT = RULER_HEIGHT + BLOCK_HEIGHT + MOTION_TRACK_HEIGHT + AUDIO_TRACK_HEIGHT;\nconst CHARACTERS_ROW_HEIGHT = 140; // reserved vertical space for the MSR character-slot row",
  "const")

src = rep(src,
  "    this.propContainer = propContainer;\n\n    // --- MSR character reference slots ---\n    this.createCharacterSlots(propContainer);",
  "    this.propContainer = propContainer;",
  "unwire-propContainer")

src = rep(src,
  "    this.wrapper.appendChild(this.globalPropContainer);",
  "    this.wrapper.appendChild(this.globalPropContainer);\n\n    // --- MSR character reference slots (own row, below prompts) ---\n    this.createCharacterSlots(this.wrapper);",
  "rewire-wrapper")

src = rep(src,
  "canvasH + propH + globalPropH + 160];",
  "canvasH + propH + globalPropH + 160 + CHARACTERS_ROW_HEIGHT];",
  "computeSize")

p.write_text(src)
print("[ok] J3-fix: row relocated to own column row + node height reserves CHARACTERS_ROW_HEIGHT")
