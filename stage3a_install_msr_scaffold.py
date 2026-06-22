#!/usr/bin/env python3
"""
Stage 3a — install the (dormant) MSR scaffold into ltx_director.py.

Adds, but does NOT yet wire into execute():
  - 2 module constants (MSR_PREFIX_FRAMES, MSR_LATENT_DOWNSCALE)
  - 5 helper functions (pulled verbatim from the MSR branch)
  - 5 schema inputs (negative, vae, reference_mode, reference_strength, save_prompts_to_file)
  - 5 matching params on execute() (accepted, ignored)

Source of truth for the inserted code = the MSR branch itself (no hand-retyping).
Transactional: every anchor must match exactly once or NOTHING is written.
Idempotent: re-running is a no-op.
"""
import re, sys, subprocess, pathlib

TARGET   = "ltx_director.py"
MSR_REF  = "cglide-msr"            # branch holding the MSR engine
HELPERS  = ["_preprocess_prompts_with_characters", "_format_timeline_to_text",
            "_execute_comfy_node", "_unpack", "_load_image_source"]
INPUTS   = ["negative", "vae", "reference_mode", "reference_strength", "save_prompts_to_file"]

def fork_source():
    out = subprocess.run(["git", "show", f"{MSR_REF}:ltx_director.py"],
                         capture_output=True, text=True)
    if out.returncode != 0:
        sys.exit(f"[ABORT] cannot read {MSR_REF}:ltx_director.py — are you in the repo on msr-merge?")
    return out.stdout.replace("\r", "")          # normalise CRLF -> LF

def extract_func(src, name):
    lines = src.splitlines()
    i = next(k for k, l in enumerate(lines) if re.match(rf'^def {name}\(', l))
    j = i + 1
    while j < len(lines) and (lines[j][:1] in (" ", "\t") or lines[j].strip() == ""):
        j += 1
    while j > i and lines[j-1].strip() == "":
        j -= 1
    return "\n".join(lines[i:j])

def extract_block(src, start_re, end_re):
    lines = src.splitlines()
    s = next(i for i, l in enumerate(lines) if re.search(start_re, l))
    e = next(i for i, l in enumerate(lines[s:], s) if re.search(end_re, l))
    return "\n".join(lines[s:e+1])

def extract_input(src, iid):
    for m in re.finditer(r'io\.[A-Za-z]+\.Input\(', src):
        j, d = m.end(), 1
        while j < len(src) and d:
            d += src[j] == "("; d -= src[j] == ")"; j += 1
        block = src[m.start():j]
        q = re.search(r'["\']([a-zA-Z_]+)["\']', block)
        if q and q.group(1) == iid:
            return " ".join(block.split())     # collapse to one clean line
    sys.exit(f"[ABORT] input '{iid}' not found on {MSR_REF}")

def replace_once(text, anchor, new, label):
    n = text.count(anchor)
    if n != 1:
        sys.exit(f"[ABORT] anchor for {label} matched {n} times (expected 1). No changes written.")
    return text.replace(anchor, new, 1)

# ---------- load ----------
tgt = pathlib.Path(TARGET).read_text()
if "MSR_PREFIX_FRAMES" in tgt:
    print("[skip] MSR scaffold already installed."); sys.exit(0)

fork = fork_source()
consts  = extract_block(fork, r'# --- Licon MSR engine fixed parameters', r'^MSR_LATENT_DOWNSCALE = ')
helpers = "\n\n\n".join(extract_func(fork, h) for h in HELPERS)
inputs  = [extract_input(fork, i) for i in INPUTS]

# ---------- build new content (transactional) ----------
new = tgt
new = replace_once(new,
    "log = logging.getLogger(__name__)\n",
    "log = logging.getLogger(__name__)\n\n" + consts + "\n",
    "constants")
new = replace_once(new,
    "class LTXDirector(io.ComfyNode):",
    helpers + "\n\n\n" + "class LTXDirector(io.ComfyNode):",
    "helpers")
inputs_block = "".join("                " + ln + ",\n" for ln in inputs)
new = replace_once(new,
    "            ],\n            outputs=[",
    inputs_block + "            ],\n            outputs=[",
    "schema inputs")
new = replace_once(new,
    "override_audio=False) -> io.NodeOutput:",
    'override_audio=False,\n'
    '                negative=None, vae=None, reference_mode="Ghost Mask (End)",\n'
    '                reference_strength=1.0, save_prompts_to_file=False) -> io.NodeOutput:',
    "execute signature")

pathlib.Path(TARGET).write_text(new)
print("[ok] MSR scaffold installed:")
print(f"     + constants ({consts.count(chr(10))+1} lines)")
print(f"     + {len(HELPERS)} helper functions")
print(f"     + {len(INPUTS)} schema inputs + 5 execute params")
