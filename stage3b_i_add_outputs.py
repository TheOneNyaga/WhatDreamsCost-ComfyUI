#!/usr/bin/env python3
"""
Stage 3b-i — add the three MSR output sockets (no engine yet).
  + outputs: negative, clean_latent_frames, clean_pixel_frames  (appended, preserves upstream order)
  + computes conditioning_neg (passthrough or empty-encode) and clean-frame counts before return
Transactional + idempotent.
"""
import sys, pathlib

TARGET = "ltx_director.py"
src = pathlib.Path(TARGET).read_text()

if "clean_pixel_frames" in src:
    print("[skip] 3b-i already applied."); sys.exit(0)

def replace_once(text, anchor, new, label):
    n = text.count(anchor)
    if n != 1:
        sys.exit(f"[ABORT] anchor for {label} matched {n} times (expected 1). Nothing written.")
    return text.replace(anchor, new, 1)

out_anchor = '                io.Audio.Output(display_name="combined_audio", tooltip="Combined timeline audio layout."),'
out_new = (out_anchor + "\n"
    '                io.Conditioning.Output(display_name="negative"),\n'
    '                io.Int.Output(display_name="clean_latent_frames"),\n'
    '                io.Int.Output(display_name="clean_pixel_frames"),')
src = replace_once(src, out_anchor, out_new, "schema outputs")

ret_anchor = "        return io.NodeOutput(patched, conditioning, latent, audio_latent, guide_data, motion_guide_data, float(frame_rate), audio_out)"
ret_new = (
    "        # --- MSR output additions (Ghost Mask path; the MSR engine may override these in 3b-ii) ---\n"
    "        clean_pixel_frames = duration_frames + 1\n"
    "        clean_latent_frames = ((clean_pixel_frames - 1) // 8) + 1\n"
    "        if negative is not None:\n"
    "            conditioning_neg = negative\n"
    "        else:\n"
    "            conditioning_neg = clip.encode_from_tokens_scheduled(clip.tokenize(\"\"))\n"
    "\n"
    "        return io.NodeOutput(patched, conditioning, latent, audio_latent, guide_data, motion_guide_data, float(frame_rate), audio_out, conditioning_neg, clean_latent_frames, clean_pixel_frames)"
)
src = replace_once(src, ret_anchor, ret_new, "return")

pathlib.Path(TARGET).write_text(src)
print("[ok] 3b-i applied: +3 output sockets, +conditioning_neg/clean-frame compute, extended return")
