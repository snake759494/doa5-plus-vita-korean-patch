#!/bin/bash
# Make the 7 xdelta files (no compression, no secondary compression, no app header) and the release zip.
set -e
R="$(cd "$(dirname "$0")/.." && (pwd -W 2>/dev/null || pwd))"
V="${1:-v1.0}"
D="$R/work/dist"; mkdir -p "$D"; rm -rf "$D/xdelta" "$D"/*.zip; mkdir -p "$D/xdelta"
for f in "$R"/work/build/PCSG00167/*.lnk; do
  b=$(basename "$f")
  xdelta3 -e -f -0 -S none -A -s "$R/orig/$b" "$f" "$D/xdelta/${b%.lnk}_KR.xdelta"
done
cd "$D/xdelta" && python -c "import zipfile,glob,sys; z=zipfile.ZipFile('../DOA5Plus_Vita_KO_$V.zip','w',zipfile.ZIP_STORED); [z.write(f) for f in sorted(glob.glob('*.xdelta'))]; z.write(r'$R/tools/한글패치_적용.bat','한글패치_적용.bat'); z.close()"
ls -la "$D"
