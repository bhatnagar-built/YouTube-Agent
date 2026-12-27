# YouTube Agent · Bhatnagar Built

Build a YouTube Short from a topic, a research brief and a shot list. Inspect the evidence, narration and final cut in a local project folder. The agent makes no YouTube uploads.

**Python 3.11+** · **FFmpeg and ffprobe** · **MIT** · [Bhatnagar Built](https://github.com/bhatnagar-built)

## Try it offline

```sh
git clone https://github.com/bhatnagar-built/YouTube-Agent.git
cd YouTube-Agent
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python agent.py demo
python -m unittest -v
```

The demo prints a new folder under `studio/` with a sample storyboard, a 1280 × 720 thumbnail and an Auto_You-compatible script queue. Tests include a one-second synthetic video and audio mix. Set BB_FONT to a bold TrueType font path for custom typography.

## Run a production

Set only the environment variables required for each command. Use a secret manager or shell environment. No .env file is loaded.

| Command | Inputs | What you get |
| --- | --- | --- |
| scan | YT_API_KEY | Regional popular videos or a 14-day niche search, ranked by lifetime views per hour. Repeat --channel with channel IDs to include competitors. |
| analytics | YT_API_KEY and YT_ACCESS_TOKEN | Top ten videos by views over the previous 28 days, watched percentage, retention curves and largest adjacent falls. |
| plan | OPENAI_API_KEY, plus YT_API_KEY for automatic topics | Two web searches around a fresh script. Saves research, draft, audit and a checked plan with thumbnail and queue export. |
| render | A checked folder plus media options | A 1080 × 1920 H.264 preview, AAC audio and a frame-based thumbnail. |
| build | plan and render inputs | Both steps in one command. |

```sh
python agent.py scan --region IN --niche "consumer technology" --channel YOUR_CHANNEL_ID
python agent.py analytics
python agent.py plan --topic "Why does the same phone have different model numbers?"
python agent.py render studio/JOB --voice narration.wav --footage film.mp4 --music bed.wav
python agent.py build --region US --niche "hidden fees" --refresh-analytics --avatar presenter.png --vibetrap
python agent.py build --topic "How a mechanical watch ticks" --runway
```

Replace JOB with the printed folder name. Without --topic the highest-ranked result, including monitored channels, supplies a research lead. Each scan compares view counts with the previous snapshot in studio/monitor.json. Schedule repeated scans with your own scheduler. Keep the same options to compare equivalent sets. A regional chart is a discovery signal, not exhaustive coverage.

Enable YouTube Data API v3 and YouTube Analytics API. Supply a current channel OAuth access token with yt-analytics.readonly and youtube.readonly scopes for analytics. Refresh expired tokens externally. The agent stores local analytics.json and passes up to three top titles with at least 100 views, watched percentages and drop positions to the next script prompt. This is a ranking heuristic. It does not train a model. Sparse reports may have no curve.

Planning sends topic, recent draft titles and selected performance summaries to OpenAI Responses. Set OPENAI_MODEL to a model supporting web search and JSON mode. Both searches require citations from two hostnames. These can share an owner. A second search checks the draft and must end in PASS before rendering. Review the cited pages yourself, especially dates, accusations and numerical claims. A failed review leaves the draft on disk. Use a new plan for revisions.

## Media choices

- **Narration** — supply --voice or set HUMAN_VOICE to an installed [Human AI Voice](https://github.com/bhatnagar-built/human-ai-voice) checkout. The local Natural Reel preset uses Apple Silicon and downloaded weights.
- **Visuals** — choose one of --footage, --avatar with a prepared portrait and [Cartoon Avatar](https://github.com/bhatnagar-built/Cartoon-Avatar) in CARTOON_AVATAR, or --runway with RUNWAYML_API_SECRET. Runway sends each shot prompt to Gen-4.5 for a paid five-second clip, four to six tasks per plan. Clips loop or trim according to narration word counts. The avatar uses the finished narration.
- **Music** — use --music or --vibetrap with VIBETRAP pointing to an installed VibeTrap Producer folder containing producer.py and its model runtime. This optional external tool is not bundled. The adapter generates a Turbo instrumental and mixes the exported Mix.wav under the narration.
- Set paths to absolute directories. Voice and avatar default to their own .venv/bin/python. Override with HUMAN_VOICE_PYTHON or CARTOON_AVATAR_PYTHON. VIBETRAP_PYTHON defaults to the agent interpreter. Use trusted local installations only.

Planning and Runway can incur charges. No cloud keys are needed for local rendering with supplied files. Rerun render on the same unchanged plan to reuse completed audio, clips and saved task IDs. Check failed tasks at the provider before removing their shot JSON to retry. Use fresh folders for changed scripts. Preview exports replace earlier previews in the same folder.

## Handoff and privacy

Each checked folder includes scripts.json for the external Auto_You reader. Merge its entry into your own queue only after review. External upload settings are independent and may default to public. The agent leaves originals alone. It does not install scheduled jobs, upload thumbnails or publish videos.

Generated work, API responses, media and virtual environments are ignored by Git. Keep personal recordings outside the source tree. Review staged files before sharing. Use only media you have rights to use. The MIT license covers this repository's code only.
