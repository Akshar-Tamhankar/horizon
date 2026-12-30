#!/usr/bin/env bash
# Keeps the Project Anarchy pack current on macOS and Linux. Horizon runs it before each start of the
# profile (the instance's pre-launch command, set by setup.sh), in the game folder.
#
# It reads pack/pack.txt from github.com/Akshar-Tamhankar/horizon and downloads only what changed.
# It can only write sandboxed mods, resource packs and shaders: no programs, no settings, no files of
# yours. Every file is checked against its SHA-256. If anything goes wrong it changes nothing and
# the game starts with the pack it has.
set -uo pipefail
unset LD_LIBRARY_PATH LD_PRELOAD   # an AppImage's own libraries break the system's curl

MANIFEST=${ANARCHY_MANIFEST_URL:-https://raw.githubusercontent.com/Akshar-Tamhankar/horizon/main/project-anarchy/pack/pack.txt}
FILES=${ANARCHY_FILES_URL:-https://github.com/Akshar-Tamhankar/horizon/releases/download/project-anarchy-files}
PATHS='^(horizon-mods/[a-z0-9_]+\.hmod|resourcepacks/[A-Za-z0-9_-]+(\.[A-Za-z0-9_-]+)*\.zip|shaderpacks/[A-Za-z0-9_-]+(\.[A-Za-z0-9_-]+)*\.hshader)$'
DEADLINE=$((SECONDS + 180))        # a slow download goes on at the next start

keep() { echo "Project Anarchy pack: $1; starting with the pack you have"; exit 0; }
sha() { if command -v sha256sum >/dev/null; then sha256sum "$1"; else shasum -a 256 "$1"; fi 2>/dev/null | cut -d' ' -f1; }
listed() { awk -v p="$2" '$1 == "file" && $3 == p { print $2; exit }' "$1"; }

main() {
  local game new old version kind hash path extra id count=0 changed=() shader='' gone=''
  game=${1:-$PWD}; cd "$game" 2>/dev/null || keep "no game folder"
  mkdir -p .anarchy/files horizon-mods resourcepacks shaderpacks || keep "the game folder isn't writable"
  new=.anarchy/new.txt; old=.anarchy/installed.txt; [ -f "$old" ] || : > "$old"

  curl -fsSL --connect-timeout 5 --max-time 15 -o "$new" "$MANIFEST" || keep "couldn't check for updates"
  cmp -s "$new" "$old" && { echo "Project Anarchy pack: up to date"; exit 0; }

  # Read all of it before doing anything.
  [ "$(head -n 1 "$new")" = 'project-anarchy-pack 1' ] && [ "$(tail -n 1 "$new")" = end ] || keep "the update list is damaged"
  version=$(awk '$1 == "version" { print $2; exit }' "$new")
  while read -r kind hash path extra; do
    [ "$kind" = file ] || continue
    [[ "$hash" =~ ^[0-9a-f]{64}$ && "$path" =~ $PATHS && -z "$extra" ]] || keep "the update list has an entry it may not have"
    count=$((count + 1))
    [ "$(listed "$old" "$path")" = "$hash" ] && continue      # had it already: yours to keep or remove
    changed+=("$hash $path")
  done < "$new"
  [ "$count" -gt 0 ] || keep "the update list is empty"

  for extra in ${changed[@]+"${changed[@]}"}; do
    hash=${extra%% *}; path=${extra#* }
    [ "$(sha "$path")" = "$hash" ] && continue
    [ "$(sha ".anarchy/files/$hash")" = "$hash" ] && continue
    [ "$SECONDS" -lt "$DEADLINE" ] || keep "the update is still downloading"
    curl -fsSL --connect-timeout 5 --max-time "$((DEADLINE - SECONDS))" -o .anarchy/files/part "$FILES/$hash-${path##*/}" || keep "a download failed"
    [ "$(sha .anarchy/files/part)" = "$hash" ] || keep "a download didn't match its checksum"
    mv -f .anarchy/files/part ".anarchy/files/$hash" || keep "couldn't save a download"
  done

  # Everything is here and checked. A start cut short from here on is finished by the next one.
  for extra in ${changed[@]+"${changed[@]}"}; do
    hash=${extra%% *}; path=${extra#* }
    [ "$(sha "$path")" = "$hash" ] || mv -f ".anarchy/files/$hash" "$path" || keep "couldn't replace $path"
    case $path in
      horizon-mods/*)
        id=${path##*/}; id=${id%.hmod}
        grep -q "^mod\.$id:" horizon-mods.txt 2>/dev/null || printf 'mod.%s:true\n' "$id" >> horizon-mods.txt ;;
      shaderpacks/*) shader=${path##*/} ;;
    esac
  done
  # What the pack no longer has goes, unless you changed the file.
  while read -r kind hash path extra; do
    [ "$kind" = file ] && [[ "$path" =~ $PATHS ]] && [ -z "$(listed "$new" "$path")" ] || continue
    [ "$(sha "$path")" = "$hash" ] && rm -f "$path"
    case $path in shaderpacks/*) gone=${path##*/} ;; esac
  done < "$old"
  # A shader replaced by its new version stays picked. Another pick, or none, is left alone.
  if [ -n "$gone" ] && [ -n "$shader" ] && grep -qxF "pickedShaderPack:$gone" horizon-graphics.txt 2>/dev/null; then
    awk -v a="pickedShaderPack:$gone" -v b="pickedShaderPack:$shader" '{ print ($0 == a ? b : $0) }' horizon-graphics.txt > .anarchy/graphics &&
      mv -f .anarchy/graphics horizon-graphics.txt
  fi
  mv -f "$new" "$old"; rm -rf .anarchy/files
  echo "Project Anarchy pack: updated to $version"
}
main "$@"
exit 0
