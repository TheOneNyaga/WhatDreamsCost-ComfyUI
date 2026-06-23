#!/usr/bin/env python3
"""
MSR engine fix — uniform slideshow tensor dimensions.
Bug: identity + background slides were resized with the node's resize_method
("maintain aspect ratio"), producing per-image heights -> torch.stack() fails
(stack expects equal size: [1024,1856,3] vs [1056,1856,3]).
Fix: force exact canvas dims for slideshow sources.
  * identity references -> "pad"  (exact dims, no face distortion; letterboxed)
  * background slide    -> "pad"  (exact dims, consistent with identity)
Transactional + idempotent. Patches the lifted engine (intentional divergence from cglide-msr).
"""
import sys, pathlib
TARGET = "ltx_director.py"
p = pathlib.Path(TARGET); src = p.read_text()
if "# MSR slideshow: forced uniform dims" in src:
    print("[skip] slideshow resize fix already applied."); sys.exit(0)

def rep(s, anc, new, label):
    if s.count(anc) != 1: sys.exit(f"[ABORT] {label} anchor matched {s.count(anc)} (need 1). Nothing written.")
    return s.replace(anc, new, 1)

src = rep(src,
  "                _resize_image(c, derived_w, derived_h, resize_method, divisible_by)",
  '                _resize_image(c, derived_w, derived_h, "pad", divisible_by)  # MSR slideshow: forced uniform dims',
  "identity-resize")

src = rep(src,
  "                    bg_slide = _resize_image(bg_slide, derived_w, derived_h, resize_method, divisible_by)",
  '                    bg_slide = _resize_image(bg_slide, derived_w, derived_h, "pad", divisible_by)',
  "bg-resize")

p.write_text(src)
print("[ok] MSR slideshow resize fix: identity + bg forced to 'pad' (uniform dims)")
