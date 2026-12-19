#!/bin/bash
# Portable runtime. Usage: bash src/setup52.sh /path/to/dedicated-directory
set -eu
root=${1:-"$PWD"}
mkdir -p "$root"
cd "$root"
test "$(uname -s)" = Linux
test "$(uname -m)" = x86_64
slug=blender-5.2.6-linux-x64
expected=cb46b4a3f2cb033e4a1813d024ca5b184bd8738194e5aca8e6d313cd8a4cde4e
file="$slug.tar.xz"
mkdir -p apps
if [ ! -e "apps/$slug" ]; then
    tmp=$(mktemp -d "$PWD/apps/.staging.XXXXXXXX")
    trap 'rm -rf -- "$tmp"' EXIT
    if [ ! -f "$file" ]; then
        curl --proto '=https' --proto-redir '=https' --retry 2 -fLsS "https://download.blender.org/release/Blender5.2/$file" -o "$tmp/$file"
        file="$tmp/$file"
    fi
    printf '%s  %s\n' "$expected" "$file" | sha256sum --check -
    tar --extract --xz --file "$file" --directory "$tmp" --no-same-owner --no-same-permissions
    test -x "$tmp/$slug/blender"
    "$tmp/$slug/blender" --version |grep -Fx "Blender 5.2.6 LTS"
    mv -Tn -- "$tmp/$slug" "apps/$slug"
fi
"$PWD/apps/$slug/blender" --version |grep -Fx "Blender 5.2.6 LTS"
printf '%s\n' "$PWD/apps/$slug/blender"
