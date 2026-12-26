#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
PYTHON="${PYTHON:-python3}"
DEST="${1:-$PWD/dist/刊向双语版.app}"
TMP="$(mktemp -d "${TMPDIR:-/tmp}/jp.XXXXXXXX")"
trap 'rm -rf "$TMP"' EXIT
APP="$TMP/刊向双语版.app"
R="$APP/Contents/Resources"
mkdir -p "$R" "$APP/Contents/MacOS" "$TMP/Pilot.iconset"
if [[ -e "$DEST" ]]; then echo "目标已存在，请换一个输出路径"; exit 1; fi
cp mac/Info.plist "$APP/Contents/Info.plist"
swiftc -O -target "$(uname -m)-apple-macos13.0" -module-cache-path "${SWIFT_CACHE:-$TMP/swiftcache}" -framework Cocoa -framework WebKit mac/App.swift -o "$APP/Contents/MacOS/JournalPilot"
sips -s format png -z 1024 1024 ui/logo.svg --out "$TMP/pilot.png" >/dev/null
for i in 16 32 128 256 512; do
    sips -z "$i" "$i" "$TMP/pilot.png" --out "$TMP/Pilot.iconset/icon_${i}x${i}.png" >/dev/null
    sips -z $((2*i)) $((2*i)) "$TMP/pilot.png" --out "$TMP/Pilot.iconset/icon_${i}x${i}@2x.png" >/dev/null
done
iconutil -c icns -o "$R/Pilot.icns" "$TMP/Pilot.iconset"
"$PYTHON" -m PyInstaller --noconfirm --onedir --noupx --name JournalPilotEngine \
    --specpath "$TMP" --workpath "$TMP/build" --distpath "$TMP/dist" \
    --add-data "$PWD/ui:ui" --add-data "$PWD/data:data" --collect-data certifi \
    --exclude-module tkinter --exclude-module pandas --exclude-module PIL \
    "$PWD/main.py"
mv "$TMP/dist/JournalPilotEngine" "$R/engine"
cp LICENSE "$R/LICENSE"
cp ui/LICENSE-lucide.txt "$R/LICENSE-lucide.txt"
"$PYTHON" - "$R" <<'PY'
import sys,sysconfig,pathlib
from importlib import metadata
out=pathlib.Path(sys.argv[1])/'Notices'
out.mkdir()
for mod in ['certifi','defusedxml','et-xmlfile','openpyxl','pypdf','pyinstaller','numpy','protobuf','flatbuffers','tokenizers','onnxruntime']:
    d=metadata.distribution(mod)
    for f in d.files:
        if ('dist-info' in str(f) or mod=='onnxruntime') and ('LICEN' in f.name.upper() or f.name.startswith(('COPYING','ThirdPartyNotices'))):
            (out/(mod+'-'+str(f).replace('/','-'))).write_bytes(d.locate_file(f).read_bytes())
base=pathlib.Path(sysconfig.get_path('stdlib'))
for path in [base/'LICENSE.txt',base.parent.parent/'LICENSE']:
    if path.exists():
        (out/'Python-LICENSE.txt').write_bytes(path.read_bytes())
        break
PY
codesign --force --deep --sign - "$APP"
codesign --verify --deep --strict "$APP"
mkdir -p "$(dirname "$DEST")"
ditto "$APP" "$DEST"
echo "已生成 $DEST"
