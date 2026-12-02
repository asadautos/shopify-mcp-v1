# Asad Autos Reel Studio

Instagram Reels editing studio for Asad Autos (@asadautos.co.pk, asadautos.pk).

## Folders
| Folder | What goes in it |
|---|---|
| `brand/` | Logo files, fonts |
| `raw/` | Your recorded footage |
| `references/` | Downloaded reference reels + `references.md` notes |
| `transcripts/` | Whisper transcripts (JSON + SRT) |
| `storyboards/` | Storyboard per reel, approved before editing |
| `sfx/` | Sound effects |
| `renders/` | Final 1080x1920 MP4 exports |
| `remotion/` | Remotion compositions (captions/graphics) |

`brand-kit.md` (brand rules) lives in this folder once created.

## Tools
Node.js, Python (venv in `.venv`), FFmpeg, yt-dlp, OpenAI Whisper (`small` + `medium` models),
HyperFrames + its 9 agent skills (`.agents/skills`), Remotion.

Check everything works: `bash check-tools.sh`

Reinstall on a fresh machine:
```
python3 -m venv .venv && . .venv/bin/activate && pip install yt-dlp openai-whisper
npm install
npx skills add heygen-com/hyperframes --yes
```

## Workflow
1. Brand kit → 2. Reference reels → 3. Record + transcribe → 4. Storyboard → wait for "go"
→ 5. Edit (rules in `brand-kit.md`) → 6. Export 1080x1920 MP4 → revisions.
