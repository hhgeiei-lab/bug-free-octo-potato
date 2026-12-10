# YouTube Auto Studio — Short-Film Workflow

The channel is configured locally for original Arabic short-film stories for a general audience. `src/film_engine.py` rotates among original story concepts and creates a hook, script, and shot prompts. These are writing assets; the project does **not** currently have an AI video-generation provider, so prompts are not photorealistic footage.

## Prepare a film draft

```powershell
py -m pip install -r requirements.txt
py src\daily_run.py
```

The run writes a story package, Arabic narration script, Edge-TTS voice track, and a report. It only creates an MP4 when it finds footage that is both rights-cleared and tagged for that exact story. It does not reuse the previous documentary/Landsat clip for a fictional film. Wikimedia Commons is searched without a key; Pexels/Pixabay are optional keyed sources. Unauthorized or unverified stock is not rendered.

The current renderer edits real source clips into H.264/1080p and adds narration. A 720p source remains 720p in detail even if the export canvas is 1080p. Source audio, unlicensed music, and sound effects are not added. No click effects are generated. To add music or effects later, document and verify their licenses first.

For AI-written script variations, configure a text provider in the private `.env` and set `AI_FILM_SCRIPT=true`. This may incur provider costs and consumes that provider's quota; on a quota response the router stops rather than switching accounts to bypass limits. Without a configured model, the local original story seeds are used. No video-generation model is currently integrated.

## Rights and disclosures

Stories are written as new fictional premises and do not intentionally adapt or imitate named works, characters, scenes, dialogue, or soundtracks. Similarity cannot be ruled out, and original writing does not guarantee legal clearance, copyright-free status, monetization, or YouTube Partner Program acceptance. Review all source, voice, music, and visual rights before publishing. Label realistic altered/synthetic media as required by YouTube, and do not present fictional events as real.

## Analytics and schedule

`src/analytics.py` diagnoses performance only from data imported into `data/youtube_analytics.csv`. It cannot infer CTR or retention without channel analytics. Owner-authorized OAuth is required to fetch actual YouTube Analytics.

The Windows scheduled task may prepare drafts daily at 09:00 local time while the user is logged in. It does not authorize or publish videos automatically.

## Channel actions and publishing

`channel_identity.json` contains the proposed film name, description, and local avatar path. YouTube Studio profile changes require the channel owner's action. This project does not hide/delete the old catalog or change account permissions. Publishing defaults off and is private-only after OAuth, configuration, and an explicit per-video approval. A generated draft is not published by this workflow.
