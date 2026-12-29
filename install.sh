#!/usr/bin/env bash
set -euo pipefail

# One-command installer for prd-bench-skills
# Supports: Antigravity (~/.agents/skills), Claude Code (~/.claude/skills), Codex (~/.codex/skills)

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILLS_SRC="${REPO_DIR}/skills"
MODE="${1:---copy}" # --copy (default, standalone) or --symlink

SKILLS=(
  "prd-spec-writer"
  "prd-edge-bench"
  "interactive-prototype"
  "bench-driven-dev"
)

TARGETS=(
  "${HOME}/.agents/skills"
  "${HOME}/.claude/skills"
  "${HOME}/.codex/skills"
)

install_into() {
  local target_root="$1"
  mkdir -p "${target_root}"
  for sk in "${SKILLS[@]}"; do
    local src="${SKILLS_SRC}/${sk}"
    local dst="${target_root}/${sk}"
    rm -rf "${dst}"
    if [[ "${MODE}" == "--symlink" ]]; then
      ln -s "${src}" "${dst}"
      echo "  [symlink] ${dst} -> ${src}"
    else
      cp -R "${src}" "${dst}"
      chmod +x "${dst}/scripts/"*.py 2>/dev/null || true
      echo "  [copied]  ${dst}"
    fi
  done
}

echo "Installing prd-bench-skills (4-skill suite)..."
install_into "${HOME}/.agents/skills"

for optional_dir in "${HOME}/.claude" "${HOME}/.codex"; do
  if [[ -d "${optional_dir}" ]]; then
    install_into "${optional_dir}/skills"
  fi
done

echo ""
echo "Done! Installed 4 skills:"
for sk in "${SKILLS[@]}"; do
  echo "  - ${sk}"
done
