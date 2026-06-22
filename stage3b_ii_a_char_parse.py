#!/usr/bin/env python3
"""
Stage 3b-ii-a — character parsing + @char prompt substitution (no slideshow engine yet).

  * Parses timeline_data["characters"] -> char1/2/3_val (descriptions) + char_images + char_slot_images
  * @char1/2/3 text-substitution applied ONLY in Ghost Mask mode (MSR Prefix leaves tags for the image path)
  * Relay now encodes processed_global/processed_local instead of the raw prompts
  * Fully inert when no character data is present -> Ghost Mask cannot regress

Reuses helpers installed in 3a: _load_image_source, _preprocess_prompts_with_characters.
Transactional + idempotent.
"""
import sys, pathlib

TARGET = "ltx_director.py"
src = pathlib.Path(TARGET).read_text()

if "MSR character parse" in src:
    print("[skip] 3b-ii-a already applied."); sys.exit(0)

anchor = (
"        patched, conditioning = _encode_relay(\n"
"            model, clip, latent, global_prompt, local_prompts, segment_lengths, epsilon,\n"
"        )"
)
if src.count(anchor) != 1:
    sys.exit(f"[ABORT] relay-call anchor matched {src.count(anchor)} times (expected 1). Nothing written.")

block = (
"        # --- MSR character parse: pull character slots from timeline_data (inert if none) ---\n"
"        char_images, char_slot_images = [], []\n"
"        char1_val = char2_val = char3_val = \"\"\n"
"        try:\n"
"            _ct = json.loads(timeline_data) if timeline_data else {}\n"
"            _characters = _ct.get(\"characters\", [])\n"
"            if len(_characters) > 0: char1_val = _characters[0].get(\"description\", \"\")\n"
"            if len(_characters) > 1: char2_val = _characters[1].get(\"description\", \"\")\n"
"            if len(_characters) > 2: char3_val = _characters[2].get(\"description\", \"\")\n"
"            for _char_info in _characters:\n"
"                _images_list = _char_info.get(\"images\", [])\n"
"                _legacy = _char_info.get(\"imageB64\", \"\")\n"
"                if _legacy and not _images_list:\n"
"                    _images_list = [{\"b64\": _legacy, \"name\": _char_info.get(\"fileName\", \"\")}]\n"
"                _slot = []\n"
"                for _img in _images_list:\n"
"                    _t = _load_image_source(_img.get(\"b64\", \"\"), _img.get(\"name\", \"\"))\n"
"                    char_images.append(_t); _slot.append(_t)\n"
"                char_slot_images.append(_slot)\n"
"        except Exception as e:\n"
"            log.warning(\"[LTXDirector] MSR character parse failed: %s\", e)\n"
"\n"
"        # @char text-substitution only in Ghost Mask; MSR Prefix keeps tags for the image path\n"
"        if reference_mode == \"Licon MSR (Prefix)\":\n"
"            processed_global, processed_local = global_prompt, local_prompts\n"
"        else:\n"
"            processed_global, processed_local = _preprocess_prompts_with_characters(\n"
"                global_prompt, local_prompts, char1_val, char2_val, char3_val\n"
"            )\n"
"\n"
)
new_relay = (
"        patched, conditioning = _encode_relay(\n"
"            model, clip, latent, processed_global, processed_local, segment_lengths, epsilon,\n"
"        )"
)
src = src.replace(anchor, block + new_relay, 1)
pathlib.Path(TARGET).write_text(src)
print("[ok] 3b-ii-a applied: character parse + @char substitution; relay now uses processed prompts")
