#!/usr/bin/env bash
# Keeps the Project Anarchy pack current on macOS and Linux. Horizon runs it before each start of the
# profile (the instance's pre-launch command, set by setup.sh), in the game folder.
#
# It reads pack/pack.txt from github.com/Akshar-Tamhankar/horizon and downloads only what changed.
# It can only write sandboxed mods, resource packs and shaders: no programs, no files of yours. The one
# setting it touches is the list of resource packs in options.txt: a pack that is new to you is switched on
# there, once. Every file is checked against its SHA-256. If anything goes wrong it changes nothing and
# the game starts with the pack it has.
#
# A "link" line in pack.txt is a resource pack that comes from its author's page on Modrinth, and nowhere else.
set -uo pipefail
unset LD_LIBRARY_PATH LD_PRELOAD   # an AppImage's own libraries break the system's curl

MANIFEST=${ANARCHY_MANIFEST_URL:-https://raw.githubusercontent.com/Akshar-Tamhankar/horizon/main/project-anarchy/pack/pack.txt}
FILES=${ANARCHY_FILES_URL:-https://github.com/Akshar-Tamhankar/horizon/releases/download/project-anarchy-files}
PATHS='^(horizon-mods/[a-z0-9_]+\.hmod|resourcepacks/[A-Za-z0-9_-]+(\.[A-Za-z0-9_-]+)*\.zip|shaderpacks/[A-Za-z0-9_-]+(\.[A-Za-z0-9_-]+)*\.hshader)$'
CDN=https://cdn.modrinth.com
LINK_PATHS='^resourcepacks/[A-Za-z0-9_-]+(\.[A-Za-z0-9_-]+)*\.zip$'
LINK_URLS='^https://cdn\.modrinth\.com/data/[A-Za-z0-9]+/versions/[A-Za-z0-9]+/[A-Za-z0-9._%+-]+$'
DEADLINE=$((SECONDS + 180))        # a slow download goes on at the next start

keep() { echo "Project Anarchy pack: $1; starting with the pack you have"; exit 0; }
sha() { if command -v sha256sum >/dev/null; then sha256sum "$1"; else shasum -a 256 "$1"; fi 2>/dev/null | cut -d' ' -f1; }
listed() { awk -v k="$2" -v p="$3" '($1 == k || k == "any" && ($1 == "file" || $1 == "link")) && $3 == p { print $2; exit }' "$1"; }

# Switches the resource pack $1 on in options.txt: just above the server's own, so under any pack of yours.
switch_on() {
  [ -f options.txt ] || return 0      # the game writes it at its first start; the setup's profile has it
  awk -v e="\"file/$1\"" -v own='"file/ProjectAnarchy.zip"' '
    { cr = sub(/\r$/, "") ? "\r" : "" }
    !done && /^resourcePacks:\[.*\]$/ {
      done = 1
      if (!index($0, e)) {
        if (i = index($0, own)) $0 = substr($0, 1, i + length(own) - 1) "," e substr($0, i + length(own))
        else if ($0 == "resourcePacks:[]") $0 = "resourcePacks:[\"vanilla\"," e "]"
        else $0 = substr($0, 1, length($0) - 1) "," e "]"
      }
    }
    { print $0 cr }
    END { if (!done) print "resourcePacks:[\"vanilla\"," e "]" }' options.txt > .anarchy/options && mv -f .anarchy/options options.txt
}

main() {
  local game new old links version kind hash path url extra id count=0 todo=0 changed=() shader='' gone=''
  game=${1:-$PWD}; cd "$game" 2>/dev/null || keep "no game folder"
  mkdir -p .anarchy/files horizon-mods resourcepacks shaderpacks || keep "the game folder isn't writable"
  new=.anarchy/new.txt; old=.anarchy/installed.txt; [ -f "$old" ] || : > "$old"
  # The link lines dealt with so far. Updaters from before they existed skip them, and still call the list installed.
  links=.anarchy/links.txt; [ -f "$links" ] || : > "$links"

  curl -fsSL --connect-timeout 5 --max-time 15 -o "$new" "$MANIFEST" || keep "couldn't check for updates"
  { grep '^link ' "$new" || :; } | cmp -s - "$links" || todo=1
  [ "$todo" = 0 ] && cmp -s "$new" "$old" && { echo "Project Anarchy pack: up to date"; exit 0; }

  # Read all of it before doing anything.
  [ "$(head -n 1 "$new")" = 'project-anarchy-pack 1' ] && [ "$(tail -n 1 "$new")" = end ] || keep "the update list is damaged"
  version=$(awk '$1 == "version" { print $2; exit }' "$new")
  while read -r kind hash path url extra; do
    case $kind in
      file) [[ "$hash" =~ ^[0-9a-f]{64}$ && "$path" =~ $PATHS && -z "$url" ]] || keep "the update list has an entry it may not have"
        count=$((count + 1)); id=$old ;;
      link) [[ "$hash" =~ ^[0-9a-f]{64}$ && "$path" =~ $LINK_PATHS && "$url" =~ $LINK_URLS && -z "$extra" ]] || keep "the update list has an entry it may not have"
        id=$links ;;
      *) continue ;;
    esac
    [ "$(listed "$id" "$kind" "$path")" = "$hash" ] && continue      # had it already: yours to keep or remove
    changed+=("$hash $path $url")
  done < "$new"
  [ "$count" -gt 0 ] || keep "the update list is empty"

  for extra in ${changed[@]+"${changed[@]}"}; do
    read -r hash path url <<< "$extra"
    [ "$(sha "$path")" = "$hash" ] && continue
    [ "$(sha ".anarchy/files/$hash")" = "$hash" ] && continue
    [ "$SECONDS" -lt "$DEADLINE" ] || keep "the update is still downloading"
    if [ -n "$url" ]; then url=${ANARCHY_CDN_URL:-$CDN}${url#"$CDN"}; else url=$FILES/$hash-${path##*/}; fi
    curl -fsSL --connect-timeout 5 --max-time "$((DEADLINE - SECONDS))" -o .anarchy/files/part "$url" || keep "a download failed"
    [ "$(sha .anarchy/files/part)" = "$hash" ] || keep "a download didn't match its checksum"
    mv -f .anarchy/files/part ".anarchy/files/$hash" || keep "couldn't save a download"
  done

  # Everything is here and checked. A start cut short from here on is finished by the next one.
  # Resource packs you never had are noted first, then switched on once they are in place.
  for extra in ${changed[@]+"${changed[@]}"}; do
    read -r hash path url <<< "$extra"
    case $path in resourcepacks/*)
      [ -e "$path" ] || [ -n "$(listed "$old" file "$path")$(listed "$links" link "$path")" ] || grep -qxF "${path##*/}" .anarchy/switch-on.txt 2>/dev/null ||
        printf '%s\n' "${path##*/}" >> .anarchy/switch-on.txt ;;
    esac
  done
  for extra in ${changed[@]+"${changed[@]}"}; do
    read -r hash path url <<< "$extra"
    [ "$(sha "$path")" = "$hash" ] || mv -f ".anarchy/files/$hash" "$path" || keep "couldn't replace $path"
    case $path in
      horizon-mods/*)
        id=${path##*/}; id=${id%.hmod}
        grep -q "^mod\.$id:" horizon-mods.txt 2>/dev/null || printf 'mod.%s:true\n' "$id" >> horizon-mods.txt ;;
      shaderpacks/*) shader=${path##*/} ;;
    esac
  done
  if [ -f .anarchy/switch-on.txt ]; then
    while read -r extra; do [[ "resourcepacks/$extra" =~ $LINK_PATHS ]] && switch_on "$extra"; done < .anarchy/switch-on.txt
  fi
  # What the pack no longer has goes, unless you changed the file.
  while read -r kind hash path extra; do
    [[ "$kind" = file || "$kind" = link ]] && [[ "$path" =~ $PATHS ]] && [ -z "$(listed "$new" any "$path")" ] || continue
    [ "$(sha "$path")" = "$hash" ] && rm -f "$path"
    case $path in shaderpacks/*) gone=${path##*/} ;; esac
  done <<< "$(cat "$old" "$links")"
  # A shader replaced by its new version stays picked. Another pick, or none, is left alone.
  if [ -n "$gone" ] && [ -n "$shader" ] && grep -qxF "pickedShaderPack:$gone" horizon-graphics.txt 2>/dev/null; then
    awk -v a="pickedShaderPack:$gone" -v b="pickedShaderPack:$shader" '{ print ($0 == a ? b : $0) }' horizon-graphics.txt > .anarchy/graphics &&
      mv -f .anarchy/graphics horizon-graphics.txt
  fi
  grep '^link ' "$new" > .anarchy/links.new || :
  mv -f .anarchy/links.new "$links"; mv -f "$new" "$old"; rm -rf .anarchy/files .anarchy/switch-on.txt
  echo "Project Anarchy pack: updated to $version"
}
main "$@"
exit 0
