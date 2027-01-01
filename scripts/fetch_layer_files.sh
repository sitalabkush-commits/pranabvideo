#!/usr/bin/env bash
# Downloads arm64 ffmpeg/ffprobe (shared build) and subtitle fonts into the FFmpeg layer folder.
set -euo pipefail
cd "$(dirname "$0")/../backend/layers/ffmpeg"
rm -rf tmp lib
mkdir -p bin lib fonts tmp
curl -fL --retry 3 -o tmp/ffmpeg.tar.xz https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/ffmpeg-master-latest-linuxarm64-gpl-shared.tar.xz
tar -xf tmp/ffmpeg.tar.xz -C tmp
cp tmp/ffmpeg-*/bin/ffmpeg tmp/ffmpeg-*/bin/ffprobe bin/
for f in tmp/ffmpeg-*/lib/*.so.*; do
  if [[ $f =~ \.so\.[0-9]+$ ]]; then cp -L "$f" lib/; fi
done
chmod +x bin/ffmpeg bin/ffprobe
G=https://github.com/notofonts/notofonts.github.io/raw/main/fonts
curl -fL --retry 3 -o fonts/NotoSansBengali-Bold.ttf "$G/NotoSansBengali/hinted/ttf/NotoSansBengali-Bold.ttf"
curl -fL --retry 3 -o fonts/NotoSansDevanagari-Bold.ttf "$G/NotoSansDevanagari/hinted/ttf/NotoSansDevanagari-Bold.ttf"
curl -fL --retry 3 -o fonts/Inter-Variable.ttf "https://github.com/google/fonts/raw/main/ofl/inter/Inter%5Bopsz%2Cwght%5D.ttf"
rm -rf tmp
du -sh bin lib fonts
