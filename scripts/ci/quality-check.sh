#!/usr/bin/env bash
# Static quality checks for a change, relative to a base ref. Run from the repo checkout.
# The "Native SDK update (agent)" workflow runs them as a gate after the agents, and the
# native-sdk-update skill runs them before committing.
#
#   bash scripts/ci/quality-check.sh [BASE_REF]   # default: $NATIVE_SDK_BASE_REF, else origin/develop
#
# - Prettier: the TypeScript/JavaScript files changed since BASE_REF, committed or not, that are
#   new or were formatted on the base. A few older files aren't formatted, and reformatting
#   them in an update would bury its real changes, so they are listed and skipped.
# - TypeScript in every package: any error fails, except TS6059 (`rootDir`), which the packages
#   that import siblings already report on develop.
# - TypeScript of the example's apps (example/packages): any error fails. The root config
#   resolves the SDK packages to their built lib/ (stale or missing in a checkout), so this
#   check resolves them to their sources (the `source` export condition, and a path for the
#   interface package, which has none), like Metro does, and regenerates the gitignored
#   generatedEnvConfig.ts the way Metro does.
set -o pipefail
cd "$(git rev-parse --show-toplevel)" || exit 1
BASE_REF="${1:-${NATIVE_SDK_BASE_REF:-origin/develop}}"
base="$(git merge-base HEAD "$BASE_REF")" || { echo "::error::No merge base with $BASE_REF"; exit 1; }
fail=0
step() { printf '\n==> %s\n' "$*"; }

step "yarn install"
yarn install --immutable >/dev/null 2>&1 || yarn install >/dev/null 2>&1 || { echo "::error::yarn install failed"; exit 1; }

step "Prettier (files changed since $BASE_REF)"
prettier=node_modules/.bin/prettier
formatted_on_base() { git show "$base:$1" | "$prettier" --stdin-filepath "$1" 2>/dev/null | cmp -s - <(git show "$base:$1"); }
changed=() skipped=()
while IFS= read -r f; do
  [ -f "$f" ] || continue
  case "$f" in */lib/*|*.d.ts) continue ;; esac
  if git cat-file -e "$base:$f" 2>/dev/null && ! formatted_on_base "$f"; then skipped+=("$f"); else changed+=("$f"); fi
done < <( { git diff --name-only --diff-filter=AMR "$base" -- 'packages/*.ts' 'packages/*.tsx' 'packages/*.js' 'example/*.ts' 'example/*.tsx' 'example/*.js';
  git ls-files --others --exclude-standard -- 'packages/*.ts' 'packages/*.tsx' 'packages/*.js' 'example/*.ts' 'example/*.tsx' 'example/*.js'; } | sort -u)
[ "${#skipped[@]}" -eq 0 ] || printf 'Skipped, not formatted on the base: %s\n' "${skipped[@]}"
if [ "${#changed[@]}" -eq 0 ]; then
  echo "No changed files to check."
elif ! "$prettier" --check "${changed[@]}"; then
  echo "::error::Run prettier --write on the files listed above"
  fail=1
fi

step "TypeScript (packages; TS6059 is a known issue on develop)"
for p in packages/*; do
  [ -f "$p/tsconfig.json" ] || continue
  out="$(cd "$p" && yarn tsc --noEmit -p . 2>&1)"
  errors="$(grep 'error TS' <<<"$out" | grep -v 'error TS6059' || true)"
  if [ -n "$errors" ]; then
    echo "$errors"
    echo "::error::TypeScript errors in $p"
    fail=1
  else
    echo "$p: ok"
  fi
done

step "TypeScript (example apps, SDK packages from source)"
root="$(pwd -P)"
(cd example && node -e "require('./metro.config.js')") >/dev/null 2>&1 ||
  echo "::warning::Could not regenerate example/packages/shared/src/generatedEnvConfig.ts"
tsconfig="$(mktemp -t ia-quality-tsconfig).json"
trap 'rm -f "$tsconfig" "${tsconfig%.json}"' EXIT
# The interface package has no `source` condition, so it is mapped to its sources directly
# (with the root config's own mapping, which `paths` here replaces).
cat > "$tsconfig" <<EOF
{
  "extends": "$root/tsconfig.json",
  "compilerOptions": {
    "customConditions": ["source", "react-native-strict-api"],
    "rootDir": "$root",
    "paths": {
      "ia-sdk-react-native": ["$root/src/index"],
      "@ihreapotheken/ia-sdk-interface": ["$root/packages/interface/src/index.ts"]
    }
  },
  "include": ["$root/example/packages/**/*"],
  "exclude": ["$root/**/node_modules", "$root/**/lib"]
}
EOF
# Errors in the SDK packages' files are the per-package check's job (their own configs);
# config errors (no file) still fail.
errors="$(node_modules/.bin/tsc --noEmit -p "$tsconfig" 2>&1 | grep 'error TS' | grep -E '^(example/|error TS)' || true)"
if [ -n "$errors" ]; then
  echo "$errors"
  echo "::error::TypeScript errors in the example apps"
  fail=1
else
  echo "example/packages: ok"
fi

echo
[ "$fail" -eq 0 ] && echo "Quality check passed." || echo "Quality check failed."
exit "$fail"
