"""Draws a sketch properly with a small open image model on this machine's CPU (DreamShaper 8 and LCM, about 50 s a picture): nothing leaves it.

    ~/.venvs/sd/bin/python refine.py JOBS.json          (setup of the environment: LEGACY.md section 2b)
JOBS: [{"init": "sketch.png", "out": "drawing.png", "prompt": "...", "strength": 0.45, "seed": 1, "steps": 10, "w": 512, "h": 640}, ...]
strength 0.45 keeps the places and colours and draws the matter; over 0.6 it invents. Then the head and the body alone, enlarged to 768 x 768, at 0.32.
A picture prompt ("style": image, "ip": 0-1) is only for the owner's own character: never a picture of a protected one.
"""
import json
import sys
import time

import torch
from diffusers import LCMScheduler, StableDiffusionImg2ImgPipeline
from PIL import Image

NEG = "photo of a real child, realistic, blurry, lowres, noise, text, watermark, extra limbs, extra fingers, deformed, asymmetrical eyes, teeth"


def main(path):
    torch.set_num_threads(4)
    t0 = time.time()
    q = StableDiffusionImg2ImgPipeline.from_pretrained("Lykon/dreamshaper-8", variant="fp16", torch_dtype=torch.float32, safety_checker=None, requires_safety_checker=False)
    q.scheduler = LCMScheduler.from_config(q.scheduler.config)
    q.load_lora_weights("latent-consistency/lcm-lora-sdv1-5", weight_name="pytorch_lora_weights.safetensors")
    q.fuse_lora()
    jobs = json.load(open(path))
    if any(j.get("ip") for j in jobs):
        q.load_ip_adapter("h94/IP-Adapter", subfolder="models", weight_name="ip-adapter-plus_sd15.safetensors")
    print("loaded %.0f s" % (time.time() - t0), flush=True)
    for j in jobs:
        t, more = time.time(), {}
        if any(i.get("ip") for i in jobs):
            q.set_ip_adapter_scale(j.get("ip", 0.0))
            more["ip_adapter_image"] = Image.open(j.get("style", j["init"])).convert("RGB")
        im = q(j["prompt"], image=Image.open(j["init"]).convert("RGB").resize((j.get("w", 512), j.get("h", 640)), Image.LANCZOS), strength=j.get("strength", 0.45),
               negative_prompt=j.get("neg", NEG), num_inference_steps=j.get("steps", 10), guidance_scale=j.get("cfg", 1.7), generator=torch.Generator().manual_seed(j.get("seed", 1)), **more).images[0]
        im.save(j["out"])
        print(j["out"], "%.0f s" % (time.time() - t), flush=True)


if __name__ == "__main__":
    main(sys.argv[1])
