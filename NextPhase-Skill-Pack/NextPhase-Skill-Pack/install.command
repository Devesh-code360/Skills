#!/bin/bash
# Installs the NextPhase skills into ~/.claude/skills so they work in every project.
set -e
cd "$(dirname "$0")"

echo "Installing NextPhase skills into ~/.claude/skills ..."
mkdir -p "$HOME/.claude/skills"

for s in .claude/skills/*/; do
  name="$(basename "$s")"
  if [ -d "$HOME/.claude/skills/$name" ]; then
    echo "  ! $name already exists — backing it up to $name.backup"
    rm -rf "$HOME/.claude/skills/$name.backup"
    mv "$HOME/.claude/skills/$name" "$HOME/.claude/skills/$name.backup"
  fi
  cp -R "$s" "$HOME/.claude/skills/"
  echo "  + $name"
done

echo
echo "Done. Restart Claude Code, then say: \"edit this video\""
echo
echo "Next: read SETUP.md for the render toolchain (ffmpeg, yt-dlp, Node)."
