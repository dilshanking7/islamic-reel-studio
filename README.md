# Islamic Reel Studio

A privacy-first, cinematic 9:16 Islamic educational reel production studio.

## What it does
- Turns a structured script into a multi-scene vertical video with designed typography, motion, transitions, and optional narration/music.
- Supports local visual assets per scene and optional Gemini-generated scene artwork.
- Starts the sequence at **Day 44** and stores the counter in SQLite. A day is consumed only after a verified publish record.
- Keeps a durable publication ledger with unique day/draft constraints, so cleaning rendered files does not reset the sequence.
- Cleans only generated temporary/render folders after a successful publish. Source scripts, uploaded assets, and published records are never cleanup targets.
- Optional Instagram Graph API publisher; publishing is disabled until explicitly configured and approved.
- Local web dashboard and CLI.

## Requirements
- Python 3.11+
- FFmpeg and FFprobe installed and available on PATH
- Pillow, requests, python-dotenv (install with `pip install -r requirements.txt`)

## Quick start
```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env
python -m reelstudio init
python -m reelstudio next-day
python -m reelstudio render examples/day44.json
python -m reelstudio serve
```
On PowerShell, use `Copy-Item .env.example .env` instead of `copy` if preferred.

Dashboard: http://127.0.0.1:8765

## Script format
See `examples/day44.json`. Each scene has narration, title, visual description, optional local image path, duration and accent label. Keep religious claims sourced and have a human review scripts before publishing.

## Visual generation and rendering
The built-in renderer creates local animated scenes from gradients, typography and supplied images. An optional Gemini image-generation step can create a distinct illustrated background for each scene; these still images are then animated with Ken Burns movement and crossfades. This is not text-to-video generation. The configured image model may consume paid quota or be rate-limited. A language model does not itself render video.

## Instagram publishing
Set `INSTAGRAM_ACCESS_TOKEN` and `INSTAGRAM_USER_ID` in `.env`. Host the rendered MP4 yourself at a public HTTPS URL before publishing. The rendered MP4 must be hosted at a publicly accessible HTTPS URL that Meta can fetch. Then use:
```bash
python -m reelstudio publish <draft-id> --video-url https://your-host.example/reel.mp4 --approve
```
The approval flag is mandatory. A per-day SQLite lock prevents two drafts from publishing the same sequence day. If a network error leaves a draft locked, first verify in Instagram that it was not published; only then run `python -m reelstudio unlock-draft <draft-id> --confirm-not-published`. Test with a non-production account first. Meta permissions, account eligibility, API version, publishing limits and review requirements apply. The app never auto-posts on a schedule by default.

## Persistent state and cleanup
SQLite state lives at `data/studio.sqlite3`. Back it up. Set `STUDIO_DATA_DIR` to a persistent volume when deployed. Do not use ephemeral serverless filesystem for the sequence database. GitHub Actions runner storage is ephemeral; it is not the source of truth for the counter.

Cleanup is deliberately conservative. It runs only after the publisher confirms success, and removes files only under `renders/tmp/` and the matching generated draft render folder. It does not remove scripts, user uploads, assets, or the SQLite ledger.

## Privacy and security
- Never commit `.env`, tokens, private account exports, chat history, analytics exports, generated videos, or personal media.
- This public repository contains no credentials and no production automation workflows.
- The dashboard binds to localhost by default. Do not expose it publicly without HTTPS, authentication, and a persistent database.
- Review generated religious content for accuracy. Do not depict Prophets, Companions, or sacred figures; use symbolic architecture, calligraphy, landscapes, books, and abstract visuals.
- Use only media you own or have permission to use.

## Development
```bash
python -m unittest discover -s tests -v
```

## Roadmap
- Optional provider adapters for image/video generation.
- More transitions, motion presets, audio ducking and subtitle themes.
- Authenticated remote dashboard and managed persistent storage.
- Meta insights and comment moderation through explicitly enabled permissions.

## AI scripts, analytics and comments
Optional AI script generation (requires your own Gemini API key; check your provider's pricing and quota):
```bash
python -m reelstudio generate-script --topic "Sabr aur umeed" --output examples/day44-ai.json
python -m reelstudio render examples/day44-ai.json
```
Read-only Instagram insights and comment review require the Meta permissions available to your professional account:
```bash
python -m reelstudio analytics --limit 30
python -m reelstudio comments <MEDIA_ID>
python -m reelstudio reply-comment <COMMENT_ID> "Shukriya!" --approve
```
Comment replies require an explicit approval flag. This public build does not run unattended comment/DM automation or send unsolicited messages. It does not persist comment text in a local history file. API availability and permissions vary by account and Meta API version.

Optional generated scene artwork (requires an image-capable Gemini model ID in `GEMINI_IMAGE_MODEL`; this can consume paid quota):
```bash
python -m reelstudio generate-visuals examples/day44-ai.json --confirm-ai
python -m reelstudio render examples/day44-ai.json
```
The generated backgrounds are stored in the draft's render folder and removed after a verified publish. The renderer adds animated Ken Burns movement, scene-to-scene crossfades, title cards and narration overlays. AI image generation is opt-in; rendering itself works locally without AI keys.
