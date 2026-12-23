#!/usr/bin/env bash
set -euo pipefail

# Portable one-command installer for the 5 canonical Visual Proof Bridge skills.
# Copies bundled skills into $HOME/.agents/skills/ and symlinks them into
# Antigravity (~/.gemini/config/skills), Codex CLI (~/.codex/skills), and Claude Code (~/.claude/skills).

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
SRC_SKILLS="$REPO_ROOT/skills"

SKILLS=(
  check-this-code
  astra-math-compiler
  think-deeper-reframe
  visual-witness-rig
  visual-math-rl-ratchet
)

mkdir -p \
  "$HOME/.agents/skills" \
  "$HOME/.gemini/config/skills" \
  "$HOME/.codex/skills" \
  "$HOME/.claude/skills"

for s in "${SKILLS[@]}"; do
  if [ ! -f "$SRC_SKILLS/$s/SKILL.md" ]; then
    echo "ERROR: Missing bundled skill $SRC_SKILLS/$s/SKILL.md" >&2
    exit 1
  fi
  rm -rf "$HOME/.agents/skills/$s"
  cp -R "$SRC_SKILLS/$s" "$HOME/.agents/skills/$s"
  find "$HOME/.agents/skills/$s" -name "__pycache__" -type d -exec rm -rf {} + 2>/dev/null || true
  rm -rf "$HOME/.gemini/config/skills/$s" "$HOME/.codex/skills/$s" "$HOME/.claude/skills/$s"
  ln -sfn "../../../.agents/skills/$s" "$HOME/.gemini/config/skills/$s"
  ln -sfn "../../.agents/skills/$s"    "$HOME/.codex/skills/$s"
  ln -sfn "../../.agents/skills/$s"    "$HOME/.claude/skills/$s"
done

echo "Installed and linked 5 skills into ~/.agents/skills, ~/.gemini/config/skills, ~/.codex/skills, and ~/.claude/skills."
