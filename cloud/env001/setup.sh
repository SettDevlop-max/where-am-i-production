#!/bin/bash
# Debian 13 cloud image. Do not install a separate PyPI bpy.
set -euo pipefail
export PATH=/usr/bin:/bin
export LC_ALL=C
source /etc/os-release
if [[ $ID != debian || $VERSION_ID != 13 || $(dpkg --print-architecture) != amd64 ]]; then
    echo 'ENV-001 requires the Debian 13 amd64 cloud image.' >&2
    exit 1
fi

packages=(blender=4.3.2+dfsg-2 blender-data=4.3.2+dfsg-2 ffmpeg=7:7.1.5-0+deb13u1)
missing=()
for spec in "${packages[@]}"; do
    name=${spec%%=*}
    actual=$(dpkg-query -W -f='${db:Status-Status} ${Version}' "$name" 2>/dev/null || true)
    if [[ $actual != installed\ * ]]; then
        missing+=("$spec")
    elif [[ $actual != "installed ${spec#*=}" ]]; then
        echo "Version mismatch: $name $actual. Restore the tested image ($spec)." >&2
        exit 1
    fi
done
if (( ${#missing[@]} )); then
    # Only use configured, signed Debian repositories. Never downgrade or remove.
    elevate=()
    if (( EUID != 0 )); then
        command -v sudo >/dev/null || { echo "Need admin to install: ${missing[*]}" >&2; exit 1; }
        elevate=(sudo -n)
    fi
    "${elevate[@]}" apt-get -o APT::Update::Error-Mode=any update
    "${elevate[@]}" env DEBIAN_FRONTEND=noninteractive apt-get install -y --no-remove --no-install-recommends "${missing[@]}"
fi

ffmpeg -version | sed -n '1p'
ffprobe -version | sed -n '1p'
blender -b --factory-startup --disable-autoexec -t 4 --python-exit-code 1 --python-expr '
import bpy
if bpy.app.version != (4, 3, 2) or not bpy.app.build_options.cycles:
    raise RuntimeError("Expected Blender/bpy 4.3.2 with Cycles")
s = bpy.context.scene
s.render.engine = "CYCLES"
s.cycles.device = "CPU"
print("ENV-001 setup OK:", bpy.app.binary_path, bpy.app.version_string, s.render.engine, s.cycles.device)
'
