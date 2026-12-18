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

## Automatic daily Instagram publishing

The `.github/workflows/daily-reel.yml` workflow is scheduled for **7:00 PM India time every day**. It generates a new Hindi reminder script, creates a Hindi voiceover, renders a vertical reel, uploads the MP4 to Cloudinary, and publishes it through the Instagram Graph API. A manual workflow run makes a preview by default; publishing manually requires explicitly enabling the `publish` input.

### One-time GitHub setup

In the repository, open **Settings → Secrets and variables → Actions** and add these repository secrets:

| Secret | Value |
| --- | --- |
| `GEMINI_API_KEY` | Your Google Gemini API key |
| `INSTAGRAM_ACCESS_TOKEN` (or legacy `IG_ACCESS_TOKEN`) | A valid Meta/Instagram access token |
| `INSTAGRAM_USER_ID` (or legacy `IG_USER_ID`) | The numeric Instagram professional-account ID |
| `CLOUDINARY_CLOUD_NAME` | Cloudinary cloud name |
| `CLOUDINARY_API_KEY` | Cloudinary API key |
| `CLOUDINARY_API_SECRET` | Cloudinary API secret |
| `PEXELS_API_KEY` (optional) | Pexels API key for licensed stock visuals |

Optional image source:
- Add `PEXELS_API_KEY` as a repository secret for portrait stock visuals (free Pexels API subject to its limits). It is used when AI image generation is not configured.
- Add `GEMINI_IMAGE_MODEL` as a repository variable to generate a separate AI illustration for each scene; this may consume paid quota. If neither image source is configured or available, the renderer falls back to animated cinematic backgrounds.
- `GEMINI_MODEL` — defaults to `gemini-2.5-flash`.

The Instagram account must be eligible for Instagram Graph API publishing (professional account, correct linked Page where required, and `instagram_content_publish` permission). The access token must remain valid. Meta may change API requirements and publishing limits. In **Settings → Actions → General → Workflow permissions**, allow read/write repository contents so the workflow can persist the sequence ledger.

### How the daily run works
1. Generate a new topic/script for the next sequence day, starting at Day 44.
2. Create a Hindi voiceover and render a 1080×1920 MP4 with animated scenes and transitions.
3. Upload the video to Cloudinary so Meta can fetch it over HTTPS.
4. Commit a small sequence reservation **before** contacting Instagram. This prevents a retry from accidentally publishing the same day twice.
5. Publish and verify the returned Instagram media ID.
6. Advance the sequence only after verification, then delete the local render and the temporary Cloudinary video.

The public `state/sequence.json` stores only the next day and publication recovery metadata; it does not contain access tokens. Do not add credentials or personal account exports to the repository.

### Recovery safety
If a run is interrupted after reserving a day, the next run checks the latest Instagram media for its unique day marker before doing anything else. If it cannot confirm whether the reel was published, it stops rather than risking a duplicate. Check Instagram manually first; only if it definitely was not published, run:
```bash
python -m reelstudio auto-unlock <draft-id> --confirm-not-published
```
Do not unlock a reservation if the reel is already visible on Instagram.

For a manual preview without publishing, open **Actions → Daily AI Reel → Run workflow**, leave `publish` unchecked, and download the `islamic-reel-preview` artifact.

## Persistent state and cleanup
SQLite state lives at `data/studio.sqlite3`. Back it up. Set `STUDIO_DATA_DIR` to a persistent volume when deployed. Do not use ephemeral serverless filesystem for the sequence database. GitHub Actions runner storage is ephemeral; it is not the source of truth for the counter.

Cleanup is deliberately conservative. It runs only after the publisher confirms success, and removes files only under `renders/tmp/` and the matching generated draft render folder. It does not remove scripts, user uploads, assets, or the SQLite ledger.

## Privacy and security
- Never commit `.env`, tokens, private account exports, chat history, analytics exports, generated videos, or personal media.
- This public repository contains no credentials. The scheduled workflow uses only repository Actions secrets and does not print them.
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
