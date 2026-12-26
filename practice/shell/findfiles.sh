#!/bin/bash
# Find .txt files in Download

set -euo pipefail

# Usage: ./findfiles.sh [directory] [pattern] [days]
# Example: ./findfiles.sh ~/Downloads "*.txt" 7

DIR="${1:-.}"  # 1st argument, defaults to current folder
PATTERN="${2:-*}"  # 2nd argument, defaults to everything
DAYS="${3:-}"  # 3nd argument, optional

if [ ! -d "$DIR"]; then
    echo "Error: $DIR is not a directory." >&2
    exit 1  # Stop if failure code
fi

echo "Searching $DIR for '$PATTERN' ..."

if [ -n "$DAYS" ]; then
    find "$DIR" -type f -name "$PATTERN" -mtime +"$DAYS" -exec ls -lh {} +
else
    find "$DIR" -type f -name "$PATTERN" -exec ls -lh {} +
fi

COUNT=$(find "$DIR" -type f -name "$PATTERN" | wc -l)  
# wc -l counts lines
# $ runs command and capture its output

echo "Found $COUNT files matching '$PATTERN' in $DIR."