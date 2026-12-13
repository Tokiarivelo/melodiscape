"""Open-source stand-in for the image-generator step: a chibi figurine image from a face photo, on CPU.

DreamShaper 8 (SD 1.5) + LCM-LoRA (few steps, CPU friendly) + IP-Adapter Plus Face (likeness from a face crop).
~/.venvs/sd/bin/python gen_figurine.py face.png out_dir --prompt "..." --seeds 1,2,3 [--ip 0.6] [--steps 6]
"""
import argparse
import os
import time

import torch
from diffusers import LCMScheduler, StableDiffusionImg2ImgPipeline, StableDiffusionPipeline
from PIL import Image

ap = argparse.ArgumentParser()
ap.add_argument("face")
ap.add_argument("out")
ap.add_argument("--prompt", required=True)
ap.add_argument("--negative", default="photo, realistic skin pores, blurry, lowres, cropped, cut off feet, text, "
                "watermark, extra limbs, deformed, multiple people, dark background")
ap.add_argument("--seeds", default="1,2,3,4")
ap.add_argument("--ip", type=float, default=0.6, help="IP-Adapter face strength (likeness vs prompt)")
ap.add_argument("--steps", type=int, default=6)
ap.add_argument("--cfg", type=float, default=1.5)
ap.add_argument("--w", type=int, default=512)
ap.add_argument("--h", type=int, default=768)
ap.add_argument("--tag", default="fig")
ap.add_argument("--init", default=None, help="img2img start (e.g. a chibi collage of the photo): keeps outfit, colours, layout")
ap.add_argument("--strength", type=float, default=0.6)
a = ap.parse_args()
os.makedirs(a.out, exist_ok=True)
torch.set_num_threads(os.cpu_count())

t0 = time.time()
pipe = StableDiffusionPipeline.from_pretrained("Lykon/dreamshaper-8", variant="fp16", torch_dtype=torch.float32,
                                               safety_checker=None, requires_safety_checker=False)
pipe.scheduler = LCMScheduler.from_config(pipe.scheduler.config)
pipe.load_lora_weights("latent-consistency/lcm-lora-sdv1-5")
pipe.fuse_lora()
if a.init:
    pipe = StableDiffusionImg2ImgPipeline(**pipe.components)
pipe.load_ip_adapter("h94/IP-Adapter", subfolder="models", weight_name="ip-adapter-plus-face_sd15.safetensors")
pipe.set_ip_adapter_scale(a.ip)
print("loaded %.0fs" % (time.time() - t0), flush=True)
face = Image.open(a.face).convert("RGB")
for s in [int(x) for x in a.seeds.split(",")]:
    t = time.time()
    extra = dict(image=Image.open(a.init).convert("RGB").resize((a.w, a.h)), strength=a.strength) if a.init else \
        dict(width=a.w, height=a.h)
    im = pipe(a.prompt, negative_prompt=a.negative, ip_adapter_image=face, num_inference_steps=a.steps,
              guidance_scale=a.cfg, **extra, generator=torch.Generator().manual_seed(s)).images[0]
    f = os.path.join(a.out, "%s_ip%.2f_st%.2f_s%d.png" % (a.tag, a.ip, a.strength if a.init else 0, s))
    im.save(f)
    print("%s %.0fs" % (f, time.time() - t), flush=True)
