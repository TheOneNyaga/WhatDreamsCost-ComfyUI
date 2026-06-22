#!/usr/bin/env python3
"""
Stage 3b-ii-b (guide half) — teach LTXDirectorGuide to consume guide_data["msr"].
  * Dispatch after the latent shape-unpack: if msr present -> _inject_msr (IC-LoRA + AddGuide)
  * _inject_msr method lifted verbatim from cglide-msr (msr_strength defaults to Director's value)
Transactional + idempotent. Pairs with the director engine splice.
"""
import sys, subprocess, pathlib, re
TARGET, MSR_REF = "ltx_director_guide.py", "cglide-msr"
src = pathlib.Path(TARGET).read_text()
if "_inject_msr" in src:
    print("[skip] guide consumer already present."); sys.exit(0)

def fork():
    o = subprocess.run(["git","show",f"{MSR_REF}:ltx_director_guide.py"],capture_output=True,text=True)
    if o.returncode: sys.exit(f"[ABORT] cannot read {MSR_REF}:ltx_director_guide.py")
    return o.stdout.replace("\r","").splitlines()

fk = fork()
a = next(i for i,l in enumerate(fk) if re.match(r'\s*@classmethod', l) and "_inject_msr" in fk[i+1])
b = next(i for i,l in enumerate(fk[a:], a) if "return io.NodeOutput(positive, negative, latent)" in l)
method = "\n".join(fk[a:b+1]).rstrip()

def replace_once(t,anc,new,label):
    if t.count(anc)!=1: sys.exit(f"[ABORT] {label} matched {t.count(anc)} (need 1).")
    return t.replace(anc,new,1)

anchor = "        _, _, latent_length, latent_height, latent_width = latent_image.shape"
disp = (anchor + "\n\n"
        "        # MSR mode: Director handed us raw refs; inject at THIS node's resolution.\n"
        "        _msr = guide_data.get(\"msr\") if guide_data else None\n"
        "        if _msr is not None:\n"
        "            return cls._inject_msr(positive, negative, vae, latent_image, noise_mask, _msr)")
src = replace_once(src, anchor, disp, "dispatch")

# NOTE: insert as the LAST method of LTXDirectorGuide. The class ends BEFORE the
# module-level helpers (_conditioning_get_any_value etc.), not at LTXDirectorCropGuides,
# so anchor on the first such helper to keep _inject_msr inside the class body.
nextcls = "\ndef _conditioning_get_any_value(conditioning, key, default=None):"
src = replace_once(src, nextcls, "\n" + method + "\n\n" + nextcls, "method append")

pathlib.Path(TARGET).write_text(src)
print(f"[ok] guide consumer added ({method.count(chr(10))+1} lines)")
