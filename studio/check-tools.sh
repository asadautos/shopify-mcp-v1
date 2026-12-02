#!/usr/bin/env bash
# Asad Autos Reel Studio - tool health check. Run: bash check-tools.sh
cd "$(dirname "$0")"
[ -d .venv ] && . .venv/bin/activate
ok(){ printf "  [OK]   %-12s %s\n" "$1" "$2"; }
bad(){ printf "  [FAIL] %-12s %s\n" "$1" "$2"; }
echo "Asad Autos Reel Studio - tool check"
v=$(node --version 2>/dev/null) && ok Node.js "$v" || bad Node.js "not found"
v=$(python --version 2>&1) && ok Python "$v" || bad Python "not found"
v=$(ffmpeg -version 2>/dev/null | head -1 | cut -d' ' -f3) && ok FFmpeg "$v" || bad FFmpeg "not found"
v=$(yt-dlp --version 2>/dev/null) && ok yt-dlp "$v" || bad yt-dlp "not found (pip install yt-dlp)"
python -c "import whisper" 2>/dev/null && ok Whisper "models: $(ls ~/.cache/whisper 2>/dev/null | tr '\n' ' ')" || bad Whisper "not installed (pip install openai-whisper)"
v=$(npx --no-install hyperframes --version 2>/dev/null | tail -1) && ok HyperFrames "$v, skills: $(ls .agents/skills 2>/dev/null | wc -l)" || bad HyperFrames "run: npm install"
v=$(node -p "require('remotion/package.json').version" 2>/dev/null) && ok Remotion "$v" || bad Remotion "run: npm install"
