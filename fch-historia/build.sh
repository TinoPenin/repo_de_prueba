#!/bin/sh
# One command: "Facultad de Ciencias Humanas · UNLPam" (Chalkboard) -> fch-historia.mp4, subtitles_es.srt, poster.jpg
# Needs the Lemo-Opuscar library (core, voice and music tiers) and ffmpeg 7+ on PATH.
# The voice (vo/narracion.mp3, ElevenLabs) is already in the folder; fonts and chalk recordings are downloaded here.
set -e
LIB=${LIB:-$HOME/lemo-opuscar}; export LIB
HERE=$(cd "$(dirname "$0")" && pwd)
PY="$LIB/.venv/bin/python"; FPS=30; NAME=fch-historia; FRAME=58.5
[ -f "$LIB/core/render/video.mjs" ] || { echo "set LIB to the Lemo-Opuscar library folder"; exit 1; }
cd "$HERE"
# fonts (OFL): single-line EMS fonts for the chalk; LXGW WenKai for the subtitles (subset)
EMS=https://gitlab.com/oskay/svg-fonts/-/raw/master/fonts/EMS
for f in EMSDelight EMSCasualHand; do [ -f fonts/$f.svg ] || curl -sfL -o fonts/$f.svg "$EMS/$f.svg"; done
[ -f fonts/LXGWWenKai-Regular.ttf ] || curl -sfL -o fonts/LXGWWenKai-Regular.ttf https://github.com/lxgw/LxgwWenKai/releases/download/v1.530/LXGWWenKai-Regular.ttf
"$PY" tools/subset.py
# chalk recordings (Wikimedia Commons, CC0 / CC BY 4.0), cut into grains
C=https://upload.wikimedia.org/wikipedia/commons; UA="LemoOpuscarFilmBuild/1.0 curl"; mkdir -p foley/raw
[ -f foley/raw/Chalkboard-writing.ogg ] || curl -sfL -A "$UA" -o foley/raw/Chalkboard-writing.ogg "$C/3/36/Chalkboard-writing.ogg"
[ -f foley/raw/WWS_Chalk.ogg ] || curl -sfL -A "$UA" -o foley/raw/WWS_Chalk.ogg "$C/2/20/WWS_Chalk.ogg"
[ -f foley/lib/index.json ] || "$PY" -I tools/foley_lib.py foley/lib tom=foley/raw/Chalkboard-writing.ogg wws=foley/raw/WWS_Chalk.ogg
# voice as WAV
[ -f vo/narracion.wav ] || ffmpeg -loglevel error -y -i vo/narracion.mp3 -ar 24000 -ac 1 vo/narracion.wav
# events from the picture, then the sound
cd "$LIB"
node core/render/events.mjs "$HERE"
"$PY" "$HERE/audio.py"
# picture, master, reading-time check, subtitles, poster
node core/render/video.mjs "$HERE" --fps $FPS --workers 4 --out "$HERE/out/video.mp4"
sh core/render/mux.sh "$HERE/out/video.mp4" "$HERE/mix.wav" "$HERE/$NAME.mp4" $FPS 1
node core/render/readcheck.mjs "$HERE" > "$HERE/out/readcheck.txt" && echo "readcheck ok" || { tail -20 "$HERE/out/readcheck.txt"; exit 1; }
"$PY" "$HERE/tools/srt.py" "$HERE/subtitles_es.srt"
node core/render/still.mjs "$HERE" $FRAME --q nosubs --out "$HERE/out" --prefix poster_
cp "$HERE/out/poster_$FRAME.jpg" "$HERE/poster.jpg"
echo "done: $HERE/$NAME.mp4"
