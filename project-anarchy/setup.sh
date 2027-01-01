#!/usr/bin/env bash
# Project Anarchy: one-step setup for macOS and Linux.
#   curl -fsSL https://raw.githubusercontent.com/Akshar-Tamhankar/horizon/main/project-anarchy/setup.sh | bash
# Installs the official Horizon launcher (github.com/horizon-rust/horizon), checks it against the
# release's own checksums, and adds the "Project Anarchy" profile. You sign in yourself in the launcher.
set -euo pipefail

PACK_URL=${ANARCHY_PACK_URL:-https://github.com/Akshar-Tamhankar/horizon/releases/download/project-anarchy-1.1.0/Project-Anarchy.mrpack}
PACK_SHA=da8561ebb6d87dac4a2ce0815719d188f7a2a8109021ba0bac05bb785676220f
RAW=${ANARCHY_RAW_URL:-https://raw.githubusercontent.com/Akshar-Tamhankar/horizon/main/project-anarchy}
RELEASES='https://api.github.com/repos/horizon-rust/horizon/releases?per_page=100'

say() { printf '\n\033[1m%s\033[0m\n' "$*"; }
die() { printf '\nSetup stopped: %s\nInstall by hand instead: https://github.com/Akshar-Tamhankar/horizon/tree/main/project-anarchy\n' "$*" >&2; exit 1; }
sha() { if command -v sha256sum >/dev/null; then sha256sum "$1"; else shasum -a 256 "$1"; fi | cut -d' ' -f1; }

main() {
  local file app launcher tmp urls url sums want have dir
  case "$(uname -s)-$(uname -m)" in
    Darwin-arm64) file=horizon-launcher-macos-arm64.zip ;;
    Darwin-x86_64) file=horizon-launcher-macos-x64.zip ;;
    Linux-x86_64) file=horizon-launcher-linux-x86_64.AppImage ;;
    *) die "Horizon has no build for $(uname -s) on $(uname -m)" ;;
  esac
  tmp=$(mktemp -d); trap 'rm -rf "${tmp:-}"' EXIT

  if [ "$(uname -s)" = Darwin ]; then
    app=${ANARCHY_APPS:-/Applications}
    if [ -z "${ANARCHY_APPS:-}" ] && [ ! -d /Applications/Horizon.app ] && { [ -d "$HOME/Applications/Horizon.app" ] || [ ! -w /Applications ]; }; then app=$HOME/Applications; fi
    launcher=$app/Horizon.app/Contents/MacOS/horizon-launcher
  else
    app=${ANARCHY_APPS:-$HOME/.local/bin}
    launcher=$app/horizon-launcher.AppImage
  fi

  if [ -x "$launcher" ]; then
    say "1/3 Horizon is already installed (it updates itself)"
  else
    say "1/3 Downloading the official Horizon launcher"
    urls=$(curl -fsSL "$RELEASES" | grep -oE 'https://github\.com/horizon-rust/horizon/releases/download/launcher(@|%40)[^"]*') || die "couldn't reach GitHub"
    url=$(grep -m1 "/$file\$" <<<"$urls") || die "no launcher download found"
    sums=${url%/*}/SHA256SUMS
    curl -fL --progress-bar -o "$tmp/$file" "$url" || die "the download failed"
    want=$(curl -fsSL "$sums" | awk -v f="$file" '$2 == f || $2 == "*" f { print $1 }')
    [ -n "$want" ] && [ "$(sha "$tmp/$file")" = "$want" ] || die "the launcher didn't match its checksum"
    mkdir -p "$app"
    if [ "$(uname -s)" = Darwin ]; then ditto -xk "$tmp/$file" "$app"; else install -m 755 "$tmp/$file" "$launcher"; "$launcher" desktop-entry >/dev/null 2>&1 || true; fi
    [ -x "$launcher" ] || die "the launcher isn't where it should be"
  fi

  # Read the whole list first: piped into grep -q, the launcher dies on the closed pipe and the check fails.
  have=$("$launcher" instance list 2>/dev/null) || have=
  if [[ "$have" == *'(project-anarchy)'* ]]; then
    say "2/3 The Project Anarchy profile is already there"
  else
    say "2/3 Adding the Project Anarchy profile"
    curl -fL --progress-bar -o "$tmp/Project-Anarchy.mrpack" "$PACK_URL" || die "the pack download failed"
    [ "$(sha "$tmp/Project-Anarchy.mrpack")" = "$PACK_SHA" ] || die "the pack didn't match its checksum"
    "$launcher" instance import "$tmp/Project-Anarchy.mrpack" >"$tmp/import.log" 2>&1 || { cat "$tmp/import.log" >&2; die "Horizon couldn't import the pack"; }
  fi
  "$launcher" instance select project-anarchy >/dev/null || die "couldn't select the profile"

  # Horizon runs update.sh before each start of this profile, so changes to the pack arrive on Play.
  have=$("$launcher" instance list 2>/dev/null) || have=
  dir=$(awk 'found { sub(/^ +/, ""); print; exit } /\(project-anarchy\)/ { found = 1 }' <<<"$have")
  if [ -d "$dir" ] && mkdir -p "$dir/.anarchy" && curl -fsSL -o "$tmp/update.sh" "$RAW/update.sh" && bash -n "$tmp/update.sh" &&
    mv -f "$tmp/update.sh" "$dir/.anarchy/update.sh" &&
    "$launcher" instance launch project-anarchy --pre-launch '/bin/bash "$INST_DIR/.anarchy/update.sh" "$INST_DIR" || true' >/dev/null; then
    bash "$dir/.anarchy/update.sh" "$dir"
  else
    printf 'Automatic pack updates could not be turned on. The pack still works; run this again later to retry.\n' >&2
  fi

  say "3/3 Done. In Horizon: sign in with Microsoft, press Play, then Multiplayer > Project Anarchy."
  [ -n "${ANARCHY_NO_OPEN:-}" ] && return 0
  if [ "$(uname -s)" = Darwin ]; then open "$app/Horizon.app"; else nohup "$launcher" >/dev/null 2>&1 & fi
}
main "$@"
