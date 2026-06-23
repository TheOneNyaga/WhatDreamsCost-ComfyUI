#!/usr/bin/env python3
"""
MSR guide fix — match upstream LTXDirectorGuide's 5-output contract.
Bug: upstream's guide returns (positive, negative, latent, model, latent_downscale_factor),
but the lifted _inject_msr returned only (positive, negative, latent) and never received
the model -> in MSR mode 'model' came back None -> sampler crashes:
  AttributeError: 'NoneType' object has no attribute 'get_model_object'
Fix: pass model into _inject_msr and return the full 5-tuple (model passes through unchanged;
the MSR LoRA is already loaded on the model upstream via the Lora Loader).
Transactional + idempotent.
"""
import sys, pathlib
TARGET = "ltx_director_guide.py"
p = pathlib.Path(TARGET); src = p.read_text()
if "MSR guide: 5-output contract" in src:
    print("[skip] guide contract fix already applied."); sys.exit(0)

def rep(s, anc, new, label):
    if s.count(anc) != 1: sys.exit(f"[ABORT] {label} anchor matched {s.count(anc)} (need 1). Nothing written.")
    return s.replace(anc, new, 1)

src = rep(src,
  "            return cls._inject_msr(positive, negative, vae, latent_image, noise_mask, _msr)",
  "            return cls._inject_msr(positive, negative, vae, latent_image, noise_mask, _msr, model)",
  "dispatch-model")

src = rep(src,
  "    def _inject_msr(cls, positive, negative, vae, latent_image, noise_mask, msr, msr_strength=0.0):",
  "    def _inject_msr(cls, positive, negative, vae, latent_image, noise_mask, msr, model=None, msr_strength=0.0):",
  "inject-signature")

src = rep(src,
  "        return io.NodeOutput(positive, negative, latent)",
  "        # MSR guide: 5-output contract (positive, negative, latent, model, latent_downscale_factor)\n        return (positive, negative, latent, model, float(downscale))",
  "inject-return")

p.write_text(src)
print("[ok] MSR guide contract fix: model passthrough + 5-tuple return")
