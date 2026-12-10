#!/usr/bin/env bash
# Clone-based install (alternative to the plugin marketplace).
# Copies each skill into ~/.claude/skills/ with a `wtf-` prefix so they never
# clash with same-named skills you may already have. Skips anything already
# installed, except aliases refreshed with a backup. The plugin marketplace is
# the recommended path — see README.md.

set -euo pipefail

SRC_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/plugins/wtf/skills"
DEST_ROOT="$HOME/.claude/skills"

SKILLS=(humanizer modern-web-guidance mission multillm multi-llm visual-qa premortem wrapup end idiocycheck idiocy-check release-gate content-gate og-meta-check moodboard websitegrounding website-build riff grilling grillme skill-test verify-claim review-feedback knowledgepanel architectureaudit improve-codebase-architecture codebase-design tdd domain-modeling axi debug memory-consolidate sop lavish screamingfrog-check broken-links video-analyze videoedit video-use cinematic-ad mcp-server viral)

# Skills moved to archive/: archive copies left by earlier installs.
RETIRED=(grill-me pangram ultrahumanizer longterm diagnose writing-for-agents skill-writing)

mkdir -p "$DEST_ROOT"

for skill in "${RETIRED[@]}"; do
  if [ -d "$DEST_ROOT/wtf-$skill" ]; then
    archive_root="$HOME/.claude/skills-disabled"
    mkdir -p "$archive_root"
    mv "$DEST_ROOT/wtf-$skill" "$archive_root/wtf-$skill-$(date +%s)-$$"
    echo "✗  archived retired skill: wtf-$skill"
  fi
done

for skill in "${SKILLS[@]}"; do
  src="$SRC_DIR/$skill"
  dest="$DEST_ROOT/wtf-$skill"

  if [ ! -d "$src" ]; then
    echo "⚠️  source missing, skipping: $src"
    continue
  fi
  if [ -e "$dest" ]; then
    case "$skill" in
      grillme|end|multi-llm|video-use|improve-codebase-architecture|idiocy-check|website-build)
        # Aliases contain no workflow. Preserve the old copy, then point at the
        # canonical skill with the current invocation policy.
        if cmp -s <(awk -v n="wtf-$skill" '/^name:/ { print "name: " n; next } { print }' "$src/SKILL.md") "$dest/SKILL.md" &&
           cmp -s "$src/agents/openai.yaml" "$dest/agents/openai.yaml"; then
          echo "↷  skip (alias current): wtf-$skill"
          continue
        fi
        archive_root="$HOME/.claude/skills-disabled"
        mkdir -p "$archive_root"
        mv "$dest" "$archive_root/wtf-$skill-$(date +%s)-$$"
        echo "↻  archived previous alias: wtf-$skill"
        ;;
      *)
        echo "↷  skip (already installed): wtf-$skill"
        continue
        ;;
    esac
  fi

  cp -R "$src" "$dest"

  # Make the prefixed name real: rewrite the first `name:` line in SKILL.md.
  skfile="$dest/SKILL.md"
  if [ -f "$skfile" ]; then
    awk -v n="wtf-$skill" '
      BEGIN { done = 0 }
      /^name:/ && !done { print "name: " n; done = 1; next }
      { print }
    ' "$skfile" > "$skfile.tmp" && mv "$skfile.tmp" "$skfile"
  fi

  echo "✓ installed: wtf-$skill"
done

echo
echo "Done. Restart Claude Code (fresh terminal window) to pick up new skills."
echo "Invoke them as /wtf-humanizer, /wtf-multillm, /wtf-visual-qa, /wtf-premortem."
