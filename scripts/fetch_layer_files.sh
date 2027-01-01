#!/usr/bin/env bash
# Downloads a static arm64 ffmpeg/ffprobe and the subtitle fonts into the FFmpeg layer folder.
# Run once on a computer with internet BEFORE "sam build". If a font URL has moved, download
# the same font file by hand and drop it into backend/layers/ffmpeg/fonts/.
set -euo pipefail
cd "$(dirname "$0")/../backend/layers/ffmpeg"
mkdir -p bin fonts tmp
curl -fL --retry 3 -o tmp/ffmpeg.tar.xz https://johnvansickle.com/ffmpeg/releases/ffmpeg-release-arm64-static.tar.xz
tar -xf tmp/ffmpeg.tar.xz -C tmp
cp tmp/ffmpeg-*-arm64-static/ffmpeg tmp/ffmpeg-*-arm64-static/ffprobe bin/
chmod +x bin/ffmpeg bin/ffprobe
G=https://github.com/notofonts/notofonts.github.io/raw/main/fonts
curl -fL --retry 3 -o fonts/NotoSansBengali-Bold.ttf "$G/NotoSansBengali/hinted/ttf/NotoSansBengali-Bold.ttf"
curl -fL --retry 3 -o fonts/NotoSansDevanagari-Bold.ttf "$G/NotoSansDevanagari/hinted/ttf/NotoSansDevanagari-Bold.ttf"
curl -fL --retry 3 -o fonts/Inter-Variable.ttf "https://github.com/google/fonts/raw/main/ofl/inter/Inter%5Bopsz%2Cwght%5D.ttf"
rm -rf tmp
ls -la bin fonts
