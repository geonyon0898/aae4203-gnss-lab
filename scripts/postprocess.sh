#!/bin/sh
set -eu

if [ "$#" -lt 4 ]; then
    printf '%s\n' \
        'Usage: scripts/postprocess.sh RNX2RTKP ROVER_OBS BASE_OBS NAV [NAV ...]' >&2
    exit 2
fi

rtkbin=$1
rover=$2
base=$3
shift 3

if ! command -v "$rtkbin" >/dev/null 2>&1; then
    printf 'RTKLIB executable not found: %s\n' "$rtkbin" >&2
    exit 2
fi
for input in "$rover" "$base" "$@"; do
    if [ ! -f "$input" ] || [ ! -r "$input" ]; then
        printf 'Input is missing or unreadable: %s\n' "$input" >&2
        exit 2
    fi
done

config=$(dirname "$0")/../config/postprocess.conf
mkdir -p generated

"$rtkbin" -k "$config" -p 0 -o generated/single.pos "$rover" "$@"
"$rtkbin" -k "$config" -p 1 -o generated/dgps.pos "$rover" "$base" "$@"
"$rtkbin" -k "$config" -p 2 -o generated/kinematic.pos "$rover" "$base" "$@"
