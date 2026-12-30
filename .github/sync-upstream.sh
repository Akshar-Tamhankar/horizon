#!/usr/bin/env bash
# Merges upstream's main into ours and pushes it, or changes nothing.
#
# The merge is made in git's object store (git merge-tree): upstream's files are never checked out,
# so nothing of upstream's can run here. The push is a plain one, to main only: never forced, no tags.
#
# The paths in OWNED are ours alone. Upstream's version of them never enters our tree, so its
# workflows (CI, releases, bots) and Dependabot cannot run in this repository.
#
# Outputs (GITHUB_OUTPUT): status = current | merged | conflict | refused, upstream, details.
set -euo pipefail

UPSTREAM_URL=${UPSTREAM_URL:-https://github.com/horizon-rust/horizon.git}
OWNED=(.github/workflows .github/dependabot.yml .github/dependabot.yaml)

output() {
  printf '%s: %s\n' "$1" "$2"
  if [[ -n "${GITHUB_OUTPUT:-}" ]]; then
    local mark
    mark="end-$(git hash-object --stdin <<< "$2$RANDOM$RANDOM")"
    printf '%s<<%s\n%s\n%s\n' "$1" "$mark" "$2" "$mark" >> "$GITHUB_OUTPUT"
  fi
}

owned() {
  local path
  for path in "${OWNED[@]}"; do
    [[ "$1" == "$path" || "$1" == "$path"/* ]] && return 0
  done
  return 1
}

main() {
  local ours theirs merged tree commit code=0 path log
  local -a conflicts=()
  export GIT_AUTHOR_NAME='github-actions[bot]' GIT_COMMITTER_NAME='github-actions[bot]'
  export GIT_AUTHOR_EMAIL='41898282+github-actions[bot]@users.noreply.github.com'
  export GIT_COMMITTER_EMAIL=$GIT_AUTHOR_EMAIL

  ours=$(git rev-parse --verify 'refs/remotes/origin/main^{commit}')
  git fetch --quiet --no-tags "$UPSTREAM_URL" '+refs/heads/main:refs/sync/upstream'
  theirs=$(git rev-parse --verify 'refs/sync/upstream^{commit}')
  output upstream "$theirs"

  if git merge-base --is-ancestor "$theirs" "$ours"; then
    output status current
    return
  fi

  # Exit 1 is "merged with conflicts"; anything above is a failure.
  merged=$(mktemp)
  git merge-tree --write-tree -X no-renames --name-only --no-messages -z "$ours" "$theirs" > "$merged" || code=$?
  ((code <= 1)) || { echo "git merge-tree failed ($code)" >&2; exit "$code"; }
  tree=
  while IFS= read -r -d '' path; do
    if [[ -z "$tree" ]]; then tree=$path
    elif ! owned "$path"; then conflicts+=("$path"); fi
  done < "$merged"
  if ((${#conflicts[@]})); then
    output details "$(printf '%q\n' "${conflicts[@]}" | head -n 50)"
    output status conflict
    return
  fi

  # The merged tree, with our own version of the OWNED paths.
  GIT_INDEX_FILE=$(mktemp -u)
  export GIT_INDEX_FILE
  git read-tree "$tree"
  git rm -r -f --cached --quiet --ignore-unmatch -- "${OWNED[@]}"
  git ls-tree -r -z "$ours" -- "${OWNED[@]}" | git update-index -z --index-info
  tree=$(git write-tree)
  unset GIT_INDEX_FILE

  commit=$(git commit-tree "$tree" -p "$ours" -p "$theirs" -m "Merge horizon-rust/horizon main at ${theirs:0:12}")
  log=$(mktemp)
  if git push origin "$commit:refs/heads/main" 2> "$log"; then
    cat "$log" >&2
    output status merged
  elif grep -q 'refusing to allow' "$log"; then
    cat "$log" >&2
    output details "$(grep 'refusing to allow' "$log" | head -n 5)"
    output status refused
  else
    cat "$log" >&2
    exit 1
  fi
}

main "$@"
