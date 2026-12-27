"""Local production adapters and optional paid Runway footage."""
import os
import subprocess
import sys
import textwrap
import time
from pathlib import Path

import requests
from PIL import Image, ImageDraw, ImageFont, ImageOps

from intelligence import read, request, save


def run(*cmd, cwd=None):
    subprocess.run(cmd, cwd=cwd, check=True)


def ff(*args):
    run("ffmpeg", "-loglevel", "error", "-y", *args)


def duration(file):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries",
                 "format=duration", "-of", "csv=p=0", file]))


def font(size):
    for name in [os.getenv("BB_FONT"), "Arial Bold.ttf", "DejaVuSans-Bold.ttf",
                 "/System/Library/Fonts/Supplemental/Arial Bold.ttf"]:
        if name:
            try:
                return ImageFont.truetype(name, size)
            except OSError:
                pass
    return ImageFont.load_default(size=size)


def thumbnail(headline, path, frame=None):
    art = Image.new("RGB", (1280, 720), "#101728")
    draw = ImageDraw.Draw(art)
    if frame:
        with Image.open(frame) as im:
            art.paste(ImageOps.fit(im.convert("RGB"), (505, 720)), (775, 0))
    else:
        for r in range(330, 60, -32):
            draw.ellipse((1060-r, 360-r, 1060+r, 360+r), outline="#304363", width=6)
        draw.polygon([(972, 239), (972, 481), (1175, 360)], fill="#ff6045")
    draw.rectangle((64, 64, 106, 106), fill="#ff6045")
    draw.text((126, 65), "BHATNAGAR BUILT", font=font(33), fill="#eef3ff")
    for size in range(128, 15, -4):
        face = font(size)
        label = textwrap.fill(headline.upper(), max(8, int(1070/size)))
        box = draw.multiline_textbbox((0, 0), label, font=face)
        if box[2] < 685 and box[3] < 430:
            break
    draw.multiline_text((60, 365-(box[3]+box[1])/2), label, font=face, fill="white")
    draw.rectangle((65, 623, 285, 635), fill="#ff6045")
    art.save(path, quality=94)


def local(tool, *args):
    root = Path(os.environ[tool]).expanduser().resolve()
    python = os.getenv(tool+"_PYTHON", str(root/".venv/bin/python"))
    run(python, *args, cwd=root)


def music(title, seconds, out):
    length = next((s for s in [15, 30, 45, 60, 90, 120, 135, 150, 180, 240, 300]
                   if s >= seconds), 300)
    code = """import sys, shutil, producer as p
p.render(dict(idea=sys.argv[1], duration=int(sys.argv[2]), mode='turbo'))
if p.state['status'] != 'Ready to audition':
    raise RuntimeError(p.state['status'])
shutil.copyfile(p.OUT/p.state['job']/'Mix.wav', sys.argv[3])
"""
    root = Path(os.environ["VIBETRAP"]).expanduser().resolve()
    run(os.getenv("VIBETRAP_PYTHON", sys.executable), "-c", code,
        "Cinematic instrumental underscore, no vocals, sparse pulse under speech. "+title,
        str(length), out, cwd=root)


def cinematic(prompt, file):
    api = "https://api.dev.runwayml.com/v1/"
    headers = {"Authorization": "Bearer "+os.environ["RUNWAYML_API_SECRET"],
               "X-Runway-Version": "2024-11-06"}
    job = file.with_suffix(".json")
    if not job.exists():
        result = request(api+"text_to_video", "POST", headers=headers,
                         json=dict(model="gen4.5", ratio="720:1280", duration=5,
                                   promptText=("Cinematic documentary, no lettering. "+prompt)[:1000]))
        save(job, {"id": result["id"]})
    task = read(job)["id"]
    for _ in range(120):
        info = request(api+"tasks/"+task, headers=headers)
        if info["status"] == "SUCCEEDED":
            temp = file.with_suffix(".part")
            with requests.get(info["output"][0], stream=True, timeout=180) as res:
                res.raise_for_status()
                with temp.open("wb") as out:
                    for block in res.iter_content(1024*256):
                        out.write(block)
            duration(temp)
            temp.replace(file)
            return
        if info["status"] in ("FAILED", "CANCELED"):
            raise RuntimeError(f"Runway task {task} failed. Inspect it before retrying.")
        time.sleep(6)
    raise TimeoutError(f"Resume task {task} by rerunning render.")


def render(folder, voice=None, portrait=None, bed=None, generate=False, score=False, footage=None):
    folder = folder.resolve()
    plan = read(folder/"plan.json")
    if not plan:
        raise ValueError("A checked plan.json is required")
    scenes = plan["scenes"]
    script = folder/"script.txt"
    script.write_text(" ".join(s["line"] for s in scenes), encoding="utf8")
    if not voice:
        voice = folder/"narration.wav"
        if not voice.exists():
            local("HUMAN_VOICE", "scripts/clone_voice.py", "--script-file", script,
                  "--name", "narration", "--out-dir", folder)
    seconds = duration(voice)
    if score:
        bed = folder/"music.wav"
        if not bed.exists():
            music(plan["title"], seconds, bed)
    if portrait:
        avatar = folder/"avatar.mp4"
        local("CARTOON_AVATAR", "avatar_studio/animate_avatar.py", "--image",
              Path(portrait).resolve(), "--audio", Path(voice).resolve(), "--out", avatar)
        footage = avatar
    if not footage and not generate:
        raise ValueError("Select footage, avatar or Runway")
    if generate:
        parts = []
        words = sum(len(s["line"].split()) for s in scenes)
        for i, scene in enumerate(scenes):
            shot = folder/f"shot{i}.mp4"
            if not shot.exists():
                cinematic(scene["shot"], shot)
            length = seconds*len(scene["line"].split())/words
            ff("-stream_loop", "-1", "-i", shot, "-an", "-t", str(length), "-vf",
               "scale=1080:1920,fps=30,setsar=1", "-c:v", "libx264", "-pix_fmt",
               "yuv420p", folder/f"part{i}.mp4")
            parts.append(f"file 'part{i}.mp4'")
        listing = folder/"cuts.txt"
        listing.write_text("\n".join(parts))
        footage = folder/"sequence.mp4"
        ff("-f", "concat", "-i", listing, "-c", "copy", footage)
    frame = folder/"frame.jpg"
    ff("-i", footage, "-frames:v", "1", frame)
    thumbnail(plan["headline"], folder/"thumbnail.jpg", frame)
    audio = ["-map", "1:a:0"]
    if bed:
        audio = ["-stream_loop", "-1", "-i", bed, "-filter_complex",
                 "[2:a]volume=0.12[m];[1:a][m]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[a]",
                 "-map", "[a]"]
    temp = folder/"preview.partial.mp4"
    ff("-stream_loop", "-1", "-i", footage, "-i", voice, *audio, "-map", "0:v:0",
       "-t", str(seconds), "-vf", "scale=1080:1920:force_original_aspect_ratio=increase,"
       "crop=1080:1920,setsar=1,fps=30", "-c:v", "libx264", "-preset", "veryfast",
       "-pix_fmt", "yuv420p", "-c:a", "aac", "-movflags", "+faststart", temp)
    temp.replace(folder/"preview.mp4")
