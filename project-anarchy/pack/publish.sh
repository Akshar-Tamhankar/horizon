#!/usr/bin/env bash
# Publishes the pack to players: ./publish.sh 1.1.0, after changing lock.json. Needs gh, signed in.
# Uploads the files first, then pushes nothing: review and push the changed files yourself, and
# players get the new pack at their next Play.
set -euo pipefail
v=${1:?a version, such as 1.1.0}; cd "$(dirname "$0")"; repo=Akshar-Tamhankar/horizon
[[ "$v" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || { echo "not a version: $v" >&2; exit 1; }
out=$(mktemp -d); trap 'rm -rf "$out"' EXIT
python3 - <<'PY'
import hashlib, json, os, urllib.request
os.makedirs('dl', exist_ok=True)
for l in json.load(open('lock.json')):   # fetch.py writes lock.json, from Horizon's registry index
    path = 'dl/' + os.path.basename(l['file'])
    if not os.path.exists(path):
        data = urllib.request.urlopen(l['url'], timeout=60).read()
        open(path, 'wb').write(data)
    assert hashlib.sha256(open(path, 'rb').read()).hexdigest() == l['sha256'], path
PY
python3 build.py "$v" "$out/Project-Anarchy.mrpack"; python3 manifest.py "$v" "$out/Project-Anarchy.mrpack" "$out/files"
cp "$out/CREDITS.md" ../CREDITS.md
have=$(gh release view project-anarchy-files -R $repo --json assets --jq '.assets[].name')
for f in "$out"/files/*; do grep -qxF "${f##*/}" <<<"$have" || gh release upload project-anarchy-files "$f" -R $repo; done
gh release create "project-anarchy-$v" "$out/Project-Anarchy.mrpack" "$out/CREDITS.md" -R $repo --latest=false --title "Project Anarchy pack $v" \
  --notes "Set up in one line: https://github.com/$repo/tree/main/project-anarchy"
sum=$(shasum -a 256 "$out/Project-Anarchy.mrpack" | cut -d' ' -f1)
perl -pi -e "s{project-anarchy-\\d+\\.\\d+\\.\\d+/Project}{project-anarchy-$v/Project}g; s{((?:PACK_SHA=|packSha = ')).{64}}{\${1}$sum}" ../setup.sh ../setup.ps1 ../README.md
echo "Uploaded $v. Now commit and push: pack/pack.txt, pack/lock.json, setup.sh, setup.ps1, README.md, CREDITS.md"
