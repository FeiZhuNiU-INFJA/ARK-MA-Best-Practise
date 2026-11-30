#!/usr/bin/env bash
# Prepare a pinned upstream Linux x86-64 Blender build inside the task workspace.
set -euo pipefail

if [[ "$(uname -s)" != Linux || "$(uname -m)" != x86_64 ]]; then
    printf '%s\n' '此脚本支持 Linux x86-64，请在其他平台使用对应的发行版。' >&2
    exit 2
fi

version=3.0.1
archive="blender-$version-linux-x64.tar.xz"
checksum=4f17aa3d10ed6e13e6a75479f1a506f58998b8c007812a0886d9254c953e2ae5
workspace=${A2V_RUNTIME_DIR:-${A2V_WORK_DIR:-"$PWD"}}
cache="$workspace/.render-tools"
mkdir -p "$cache"
cache=$(cd "$cache" && pwd -P)
target="$cache/blender-$version"
exec 9>"$cache/.blender-install.lock"
flock -w 350 9

if [[ -x "$target/blender" && -f "$target/.archive-sha256" ]] &&
    [[ $(<"$target/.archive-sha256") == "$checksum" ]]; then
    printf '%s\n' "$target/blender"
    exit 0
fi

work=$(mktemp -d "$cache/.blender-download.XXXXXX")
trap 'rm -rf -- "$work"' EXIT
for origin in https://download.blender.org/release https://mirrors.aliyun.com/blender/release; do
    if curl --fail --silent --show-error --location --max-time 150 \
        "$origin/Blender3.0/$archive" -o "$work/$archive" &&
        (cd "$work" && printf '%s  %s\n' "$checksum" "$archive" | sha256sum -c - >&2); then
        mkdir -p "$work/install"
        tar -xJf "$work/$archive" -C "$work/install" --strip-components=1
        "$work/install/blender" --version >&2
        printf '%s\n' "$checksum" >"$work/install/.archive-sha256"
        if [[ -e "$target" ]]; then
            mv -- "$target" "$work/previous"
        fi
        mv -- "$work/install" "$target"
        printf '%s\n' "$target/blender"
        exit 0
    fi
done
printf '%s\n' '无法取得与固定 SHA-256 匹配的 Blender 发行包。' >&2
exit 1
