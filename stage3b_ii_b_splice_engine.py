#!/usr/bin/env python3
"""
Stage 3b-ii-b (director half) — splice the two-branch character engine into execute().
  * clean_pixel_frames/clean_latent_frames computed BEFORE the engine (engine reads them)
  * Engine block (fallback + MSR Prefix branch + Ghost Mask branch) lifted verbatim from cglide-msr
  * Engine produces patched/conditioning/conditioning_neg/latent/guide_data/total_latents
  * ltxv_length recomputed from total_latents so upstream's audio/retake tail stays in sync
  * 3b-i pre-return compute block removed (engine now sets conditioning_neg + clean frames)
Transactional + idempotent.
"""
import sys, subprocess, pathlib, re
TARGET, MSR_REF = "ltx_director.py", "cglide-msr"
src = pathlib.Path(TARGET).read_text()
if "LICON MSR DIRECTOR ENGINE" in src:
    print("[skip] 3b-ii-b engine already spliced."); sys.exit(0)

def fork_src():
    o = subprocess.run(["git","show",f"{MSR_REF}:ltx_director.py"],capture_output=True,text=True)
    if o.returncode: sys.exit(f"[ABORT] cannot read {MSR_REF}:ltx_director.py")
    return o.stdout.replace("\r","")

fk = fork_src().splitlines()
start = next(i for i,l in enumerate(fk) if "If no global prompt was entered" in l)
end   = next(i for i,l in enumerate(fk) if re.match(r'\s*ltxv_length = \(\(total_latents - 1\)', l))
engine = "\n".join(fk[start:end]).rstrip()

def replace_once(t, a, n, label):
    if t.count(a) != 1: sys.exit(f"[ABORT] {label} anchor matched {t.count(a)} (need 1). Nothing written.")
    return t.replace(a, n, 1)

relay = ("        patched, conditioning = _encode_relay(\n"
         "            model, clip, latent, processed_global, processed_local, segment_lengths, epsilon,\n"
         "        )")
newA = ("        # --- clean-region frame counts (engine reads these) ---\n"
        "        clean_pixel_frames = duration_frames + 1\n"
        "        clean_latent_frames = ((clean_pixel_frames - 1) // 8) + 1\n\n"
        + engine + "\n\n"
        "        # Re-sync the audio/retake tail to the engine's true latent length\n"
        "        ltxv_length = ((total_latents - 1) * 8) + 1")
src = replace_once(src, relay, newA, "relay->engine")

preret = ("        # --- MSR output additions (Ghost Mask path; the MSR engine may override these in 3b-ii) ---\n"
          "        clean_pixel_frames = duration_frames + 1\n"
          "        clean_latent_frames = ((clean_pixel_frames - 1) // 8) + 1\n"
          "        if negative is not None:\n"
          "            conditioning_neg = negative\n"
          "        else:\n"
          "            conditioning_neg = clip.encode_from_tokens_scheduled(clip.tokenize(\"\"))\n\n"
          "        return io.NodeOutput(")
src = replace_once(src, preret, "        return io.NodeOutput(", "drop 3b-i preret")

pathlib.Path(TARGET).write_text(src)
print(f"[ok] engine spliced ({engine.count(chr(10))+1} lines lifted from {MSR_REF})")
