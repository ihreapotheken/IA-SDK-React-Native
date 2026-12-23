#!/bin/sh
# Builds a flavor of the example app and launches it on the booted simulator. Used by .vscode/launch.json.
#
# `yarn ios` does the same, but the React Native CLI opens Simulator.app at a path that Xcode 27 no longer has, and
# fails before building.
#
# Usage: sh scripts/run-ios-simulator.sh [demo|showcase]    (Metro has to run already)
set -eu

case "${1:-demo}" in
  demo) scheme=IaSdkReactNativeExample; configuration=Debug ;;
  showcase) scheme=showcase; configuration=Debug-showcase ;;
  *) echo "Unknown flavor '$1', use demo or showcase." >&2; exit 1 ;;
esac

cd "$(dirname "$0")/../example/ios"

udid=$(xcrun simctl list devices booted | grep -Eo '[0-9A-F]{8}(-[0-9A-F]{4}){3}-[0-9A-F]{12}' | head -n 1 || true)
if [ -z "$udid" ]; then
  echo "No booted simulator. Start one, then run again." >&2
  exit 1
fi

set -- -workspace IaSdkReactNativeExample.xcworkspace -scheme "$scheme" -configuration "$configuration" \
  -destination "id=$udid"

echo "Building $scheme ($configuration) for simulator $udid..."
xcodebuild "$@" -quiet build

settings=$(xcodebuild "$@" -showBuildSettings 2>/dev/null)
setting() {
  echo "$settings" | awk -F ' = ' -v key="$1" '{ name = $1; gsub(/ /, "", name) } name == key { print $2; exit }'
}
app="$(setting TARGET_BUILD_DIR)/$(setting FULL_PRODUCT_NAME)"
bundle_id=$(setting PRODUCT_BUNDLE_IDENTIFIER)

xcrun simctl install "$udid" "$app"
xcrun simctl launch --terminate-running-process "$udid" "$bundle_id"
