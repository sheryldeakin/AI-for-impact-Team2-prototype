"""Pilot 2: draw one scene with a local image model, for comparison in the gallery.

usage: <the image-model environment's python> explainer/pilot/make_model_picture.py
Fetches the Stable Diffusion XL base 1.0 half-precision weights from Hugging Face on first run
(about 7 GB, kept in the usual Hugging Face cache), then makes four pictures of the same scene
from one written description, with four fixed seeds, on the graphics card. Writes
model-1.png to model-4.png beside this file and copies the first to model.png, which
build_gallery.py shows in its third slot. Refuses to run off the graphics card. Exits 1 unless
all four files are new.

The scene is step 5 of the scrolling story: it is late, and Sarah turns to a tool on her phone.
"""
import os
import shutil
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
MODEL = "stabilityai/stable-diffusion-xl-base-1.0"
PROMPT = ("flat vector illustration, a young woman with long brown hair sitting on a navy blue couch at night in a cozy living room, "
          "holding a glowing smartphone in both hands, worried expression, a window with a crescent moon and stars, curtains, a bookshelf, "
          "a floor lamp, a small side table with a mug, a rug, navy blue and warm gold color palette, simple clean shapes, soft lighting, "
          "modern editorial illustration, wide shot, no text")
NEGATIVE = "text, letters, watermark, signature, photo, photorealistic, 3d render, extra fingers, deformed hands, blurry"
SEEDS = (11, 23, 37, 51)


def main():
    import torch
    from diffusers import StableDiffusionXLPipeline
    if not torch.cuda.is_available():
        sys.exit("not run: no graphics card available to PyTorch, and this is not run on the processor")
    free, total = torch.cuda.mem_get_info()
    print("graphics card: %.1f GB free of %.1f GB" % (free / 1e9, total / 1e9), flush=True)
    if free < 12e9:
        sys.exit("not run: under 12 GB free on the graphics card; something else is using it")
    started = time.time()
    pipe = StableDiffusionXLPipeline.from_pretrained(MODEL, torch_dtype=torch.float16, variant="fp16", use_safetensors=True, add_watermarker=False)
    pipe.to("cuda")
    made = []
    for n, seed in enumerate(SEEDS, 1):
        g = torch.Generator(device="cuda").manual_seed(seed)
        image = pipe(prompt=PROMPT, negative_prompt=NEGATIVE, width=1216, height=640, num_inference_steps=30, guidance_scale=6.5, generator=g).images[0]
        path = os.path.join(HERE, "model-%d.png" % n)
        image.save(path)
        made.append(path)
        print("wrote", os.path.basename(path), flush=True)
    if len(made) != len(SEEDS) or any(os.path.getmtime(p) < started for p in made):
        sys.exit("failed: not every picture is new")
    shutil.copyfile(made[0], os.path.join(HERE, "model.png"))
    print("done: %d pictures in %.0f seconds; model.png is the first" % (len(made), time.time() - started))


main()
