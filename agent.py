"""Bhatnagar Built | YouTube Agent"""
import argparse
import json
import re
from datetime import datetime
from pathlib import Path

from intelligence import DATA, analytics, plan, read, save, scan
from media import render, thumbnail


def export(folder):
    draft = read(folder/"plan.json")
    if not draft:
        raise ValueError("No checked script")
    evidence = read(folder/"research.json", {})
    scenes = draft["scenes"]
    entry = dict(title=draft["title"], used=False,
                 description=draft["title"]+"\n"+"\n".join(evidence.get("sources", [])),
                 tags=["Shorts"], visual_keywords=[
                     " ".join(re.findall(r"[a-zA-Z]+", s["shot"])[:4]) for s in scenes],
                 voiceover_script=" ".join(s["line"] for s in scenes))
    save(folder/"scripts.json", [entry])
    thumbnail(draft["headline"], folder/"thumbnail.jpg")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(required=True, dest="action")
    parsers = {name: commands.add_parser(name) for name in ("scan", "plan", "build", "render")}
    for name in ["scan", "plan", "build"]:
        p = parsers[name]
        p.add_argument("--region", default="US")
        p.add_argument("--channel", action="append", default=[])
        p.add_argument("--niche", default="")
        if name != "scan":
            p.add_argument("--topic")
            p.add_argument("--refresh-analytics", action="store_true")
    commands.add_parser("analytics")
    commands.add_parser("demo")
    for name in ["build", "render"]:
        p = parsers[name]
        if name == "render":
            p.add_argument("folder", type=Path)
        p.add_argument("--voice", type=Path)
        visual = p.add_mutually_exclusive_group(required=True)
        visual.add_argument("--avatar", type=Path)
        visual.add_argument("--runway", action="store_true")
        visual.add_argument("--footage", type=Path)
        score = p.add_mutually_exclusive_group()
        score.add_argument("--music", type=Path)
        score.add_argument("--vibetrap", action="store_true")
    args = cli.parse_args()
    if args.action == "analytics":
        print(json.dumps(analytics(), indent=2))
        return
    if args.action == "scan":
        print(json.dumps(scan(args.region, args.channel, args.niche), indent=2))
        return
    if args.action == "render":
        folder = args.folder
    else:
        folder = DATA/datetime.now().strftime("%Y%m%d-%H%M%S-%f")
        folder.mkdir(parents=True)
        print(folder.resolve(), flush=True)
        if args.action == "demo":
            save(folder/"plan.json", dict(title="Why does a short script feel long?",
                 headline="Cut the wait", scenes=[
                     dict(line="Start with the question.", shot="Close up of clock"),
                     dict(line="Then cut the pause.", shot="Editor trimming a timeline")]))
        else:
            if args.refresh_analytics:
                analytics()
            topic = args.topic or scan(args.region, args.channel, args.niche)[0]["title"]
            plan(topic, folder)
        export(folder)
    if args.action in ("render", "build"):
        render(folder, args.voice, args.avatar, args.music, args.runway,
               args.vibetrap, args.footage)


if __name__ == "__main__":
    main()
