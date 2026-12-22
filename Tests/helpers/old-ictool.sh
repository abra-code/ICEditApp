#!/bin/bash
# Stands in for an ictool from before macOS 27: it refuses --design-generation, and
# otherwise writes a file where it was told to. Named through $ICEDIT_ICTOOL.
output=""
previous=""
for argument in "$@"; do
    if [ "$argument" = "--design-generation" ]; then
        echo "Unknown argument --design-generation" >&2
        exit 255
    fi
    if [ "$previous" = "--output-file" ]; then
        output="$argument"
    fi
    previous="$argument"
done
if [ -z "$output" ]; then
    echo "old-ictool: no --output-file" >&2
    exit 1
fi
printf 'old look' > "$output"
