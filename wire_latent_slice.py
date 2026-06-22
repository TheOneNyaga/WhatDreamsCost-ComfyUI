#!/usr/bin/env python3
"""Stage 1: wire CleanLatentSlice into __init__.py. Idempotent + reviewable."""
import re, sys, pathlib

init = pathlib.Path("__init__.py")
src = init.read_text()

if "CleanLatentSlice" in src:
    print("[skip] CleanLatentSlice already wired."); sys.exit(0)

import_line = "from .latent_slice import CleanLatentSlice"
imports = list(re.finditer(r'^from \.\w+ import .+$', src, re.M))
if not imports:
    print("[ERROR] could not locate local import block"); sys.exit(1)
pos = imports[-1].end()
src = src[:pos] + "\n" + import_line + src[pos:]

src = src.replace(
    '    "LTXDirectorCropGuides": LTXDirectorCropGuides,\n}',
    '    "LTXDirectorCropGuides": LTXDirectorCropGuides,\n    "CleanLatentSlice": CleanLatentSlice,\n}', 1)
src = src.replace(
    '    "LTXDirectorCropGuides": "LTX Director Crop Guides",\n}',
    '    "LTXDirectorCropGuides": "LTX Director Crop Guides",\n    "CleanLatentSlice": "Clean Latent Slice",\n}', 1)

init.write_text(src)
print("[ok] wired CleanLatentSlice into __init__.py")
