#!/usr/bin/env sh
# Install the skills for Claude Code (or any agent that reads SKILL.md folders).
#   ./scripts/install.sh                  -> user-level:    ~/.claude/skills
#   ./scripts/install.sh --project        -> project-level: ./.claude/skills
#   ./scripts/install.sh --force          -> back up existing skills before replacing them
set -eu

usage() {
  echo "Usage: $0 [--project] [--force]" >&2
}

PROJECT=0
FORCE=0
for arg in "$@"; do
  case "$arg" in
    --project)
      if [ "$PROJECT" -eq 1 ]; then
        echo "Error: --project may only be specified once." >&2
        usage
        exit 2
      fi
      PROJECT=1
      ;;
    --force)
      if [ "$FORCE" -eq 1 ]; then
        echo "Error: --force may only be specified once." >&2
        usage
        exit 2
      fi
      FORCE=1
      ;;
    *)
      echo "Error: unknown argument: $arg" >&2
      usage
      exit 2
      ;;
  esac
done

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SRC="$ROOT/skills"
if [ ! -d "$SRC" ]; then
  echo "Error: skills source directory not found: $SRC" >&2
  exit 1
fi

if [ "$PROJECT" -eq 1 ]; then
  DEST="$(pwd)/.claude/skills"
else
  DEST="$HOME/.claude/skills"
fi
if ! mkdir -p "$DEST"; then
  echo "Error: could not create destination: $DEST" >&2
  exit 1
fi
if [ ! -d "$DEST" ]; then
  echo "Error: destination is not a directory: $DEST" >&2
  exit 1
fi

STAGE_ROOT=
ACTIVE_TARGET=
ACTIVE_BACKUP=
cleanup() {
  if [ -n "$STAGE_ROOT" ] && [ -d "$STAGE_ROOT" ]; then
    rm -rf "$STAGE_ROOT"
  fi
  if [ -n "$ACTIVE_BACKUP" ] && [ -e "$ACTIVE_BACKUP" ] && [ ! -e "$ACTIVE_TARGET" ] && [ ! -L "$ACTIVE_TARGET" ]; then
    if ! mv "$ACTIVE_BACKUP" "$ACTIVE_TARGET"; then
      echo "Warning: could not restore backup; recover it manually from: $ACTIVE_BACKUP" >&2
    fi
  fi
}
trap cleanup EXIT
trap 'exit 129' HUP
trap 'exit 130' INT
trap 'exit 143' TERM

found=0
installed=0
skipped=0
for d in "$SRC"/*/; do
  [ -d "$d" ] || continue
  found=1
  name="$(basename "$d")"
  target="$DEST/$name"

  if { [ -e "$target" ] || [ -L "$target" ]; } && [ "$FORCE" -ne 1 ]; then
    echo "preserved existing skill (use --force to back up and replace): $target" >&2
    skipped=$((skipped + 1))
    continue
  fi

  stage_index=0
  while :; do
    STAGE_ROOT="$DEST/.${name}.install.$$.$stage_index"
    if [ ! -e "$STAGE_ROOT" ] && [ ! -L "$STAGE_ROOT" ]; then
      break
    fi
    stage_index=$((stage_index + 1))
  done
  if ! mkdir "$STAGE_ROOT"; then
    echo "Error: could not create staging directory for $name." >&2
    exit 1
  fi
  if ! cp -R "$d" "$STAGE_ROOT/$name"; then
    echo "Error: could not stage skill: $name" >&2
    exit 1
  fi

  backup=
  ACTIVE_TARGET=$target
  ACTIVE_BACKUP=
  if { [ -e "$target" ] || [ -L "$target" ]; }; then
    timestamp="$(date '+%Y%m%d%H%M%S')"
    backup="$DEST/${name}.backup.$timestamp.$$"
    suffix=0
    while [ -e "$backup" ] || [ -L "$backup" ]; do
      suffix=$((suffix + 1))
      backup="$DEST/${name}.backup.$timestamp.$$.${suffix}"
    done
    ACTIVE_BACKUP=$backup
    if ! mv "$target" "$backup"; then
      echo "Error: could not back up existing skill: $target" >&2
      exit 1
    fi
  fi

  if ! mv "$STAGE_ROOT/$name" "$target"; then
    if [ -n "$backup" ] && ! mv "$backup" "$target"; then
      echo "Error: installation failed and backup could not be restored; backup remains at: $backup" >&2
    else
      echo "Error: could not install skill: $name" >&2
    fi
    exit 1
  fi
  rmdir "$STAGE_ROOT"
  STAGE_ROOT=
  ACTIVE_TARGET=
  ACTIVE_BACKUP=
  if [ -n "$backup" ]; then
    echo "installed $name -> $target (previous version backed up to $backup)"
  else
    echo "installed $name -> $target"
  fi
  installed=$((installed + 1))
done

if [ "$found" -ne 1 ]; then
  echo "Error: no skill directories found under: $SRC" >&2
  exit 1
fi
if [ "$skipped" -gt 0 ]; then
  echo "Done. Installed: $installed; preserved: $skipped. Use --force to back up and replace existing skills."
else
  echo "Done. Installed: $installed. Restart your agent session so it picks up the skills."
fi
