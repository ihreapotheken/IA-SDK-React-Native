---
name: native-sdk-update
description: Update the React Native SDK to a new native ia.de AppSDK version (Android + iOS) on its own branch. Bumps ANDROID_APPSDK_VERSION/IOS_APPSDK_VERSION in .env, tests against the newest published or pre-release (beta/rc) native build of that version, adapts the native modules and TypeScript API to the native public API changes, builds the example app on both platforms and commits. Use when asked to update, bump or move the SDK to a native SDK version. The "Native SDK update (agent)" workflow runs it on the self-hosted runner.
---

# Native SDK update

Moves the packages to native AppSDK `VERSION` (e.g. `2.11.0`). They ship with the plain
`VERSION` in `.env`, but are tested against the newest native build of that version, which is
usually still a beta or release candidate. Its public API is the one the packages will ship
with, so every API change must be handled now, not after the stable release.

## Inputs

- `VERSION` — target native version, `MAJOR.MINOR.PATCH`.
- Optional: the Android / iOS build to test against (a published version, or a ref in
  IA-SDK-Dev-Android / IA-SDK-Dev-iOS). Default: the newest build of `VERSION`.

In CI (`NATIVE_SDK_UPDATE_CI=1`) the workflow has already done steps 1–3 and exported:
`NATIVE_SDK_VERSION`, `NATIVE_SDK_PREVIOUS_VERSION`, `ANDROID_TEST_VERSION`/`_MODE`/`_REF`,
`IOS_TEST_VERSION`/`_MODE`/`_REF`, `DEV_ANDROID_DIR`, `DEV_IOS_DIR`,
`NATIVE_SDK_UPDATE_REPORT` and, for a local iOS build, `IA_LOCAL_PODS_DIR`. Start at step 4
and don't redo the earlier steps.

## Rules

- Never commit the test pins: the committed `.env` has `ANDROID_APPSDK_VERSION="VERSION"` and
  `IOS_APPSDK_VERSION="VERSION"`; the beta/rc/local versions live only in the working tree.
- `example/ios/Podfile.lock` is tracked. Commit it only when the iOS test build is the
  published `VERSION` itself; after testing a pre-release or local build, restore it
  (`git checkout -- example/ios/Podfile.lock`) and list "update Podfile.lock once VERSION is
  published" as an open point.
- Never commit `example/.secrets`, keystores, `key.properties`, generated typedoc output
  (`docs/` HTML from `yarn install`), or anything with a local path (`/Users/…`,
  `.cache/ia-native`). Stage files by path, never `git add -A` / `git add .`.
- Never push, open PRs or create tags; the workflow (or the developer) does that.
- Never print secrets or environment variables holding them.
- Run commands in the foreground and wait for them, builds included. In CI the run ends as
  soon as you end your turn, so finish every step first.
- Never publish a native build to mavenLocal under a plain release version such as `2.11.0`;
  local builds use the pre-release label (`2.11.0-rc.2`) or `VERSION-local.<sha>`. A fake
  `2.11.0` in `~/.m2` would shadow the real artifact later.
- The packages mirror the native SDKs; don't add behavior they don't have.
- Follow `.claude/CLAUDE.md`.

## Steps

1. **Branch.** From an up-to-date `develop`: `git switch -c chore/native-sdk-VERSION`.
   If that branch exists from an earlier attempt, start `chore/native-sdk-VERSION+N` (next
   free `N`) from `develop` instead; it supersedes the earlier one. Note the previous version from `.env`.
2. **Bump and commit `.env`.** Set both variables to `"VERSION"` and commit
   (`Native AppSDK VERSION`).
3. **Pick and wire the test builds** (working tree only):
   - `GH_TOKEN=… python3 scripts/ci/resolve-native-versions.py VERSION [--android X] [--ios Y]`
     prints `*_mode`, `*_version`, `*_ref` per platform.
   - `mode=published`: set that platform's variable in `.env` to `*_version`.
   - `mode=build`: check out the native repo at `*_ref`, then
     `PLATFORM=android|ios NATIVE_VERSION=<*_version> DEV_ANDROID_DIR=… DEV_IOS_DIR=… bash scripts/ci/build-native.sh`.
     It publishes Android to mavenLocal and pins `.env`; for iOS it stages local pods and
     prints `IA_LOCAL_PODS_DIR`, which `pod install` needs in the environment. The Android
     build needs the `STRAPI_*` / `CARDLINK_*` secrets in the environment (placeholders are
     enough to compile).
4. **Find the native API changes** between `NATIVE_SDK_PREVIOUS_VERSION` and the test refs.
   The native checkouts have the version tags (`git fetch --tags` if needed).
   - Android (`DEV_ANDROID_DIR`): `git diff <prev>..<ref> -- '*/api/*' '*/src/main/*/domain/model/*'`
     and the `changelog/*.md` fragments added in that range. The host-facing API is mostly
     `integrations/.../api/IaSdk.kt`, `IaSdkConfiguration`, `QaConfiguration`, listeners and
     the feature providers.
   - iOS (`DEV_IOS_DIR`): `git diff <prev>..<ref>` of the `public`/`open` declarations in
     IACore, IAIntegrations and the feature modules (skip tests, mocks and SwiftUI internals),
     `IACore/IACore/IASDK/`, and the IA-SDK-iOS `CHANGELOG.md` once the version is stable.
   - List every removed, renamed or re-typed symbol, and every new host-facing API.
5. **Adapt the packages.**
   - Removed or renamed APIs that the native modules use (Kotlin under
     `packages/*/android/`, Swift under `packages/*/ios/`): switch to the replacement, keep
     the TypeScript API unchanged where possible, and note anything that has to change.
   - New host-facing native API in an area the packages already proxy (a new `IaSdk`
     method, configuration option, model field, callback): add it on both platforms where
     the native SDKs have it, through the native module, the package's TypeScript and the
     shared types in `packages/interface/src/index.ts`. A member only one SDK has is
     documented as "(iOS only)" / "(Android only)", like `getPharmacy`.
   - New fields of models the packages map (e.g. `packages/pharmacy/ios/Pharmacy+ReactNative.swift`
     and its `IaPharmacy` type) go into the map and the type.
   - QA options (`IaQaConfiguration`) follow the existing pattern, the same in every wrapper:
     an option both native SDKs have (an iOS `QAFeature` case and an Android `QaConfiguration`
     field) is a `boolean` field mapped to both, like `showTestPharmaciesInApofinder`. An
     iOS-only `QAFeature` case is an `IaSdkQaFeature` value (the iOS-only `features` list). An
     Android-only `QaConfiguration` field is its own field, noted as Android only.
   - Update `docs/` and the package READMEs for any changed behavior.
6. **Verify** and fix until everything passes:
   - `yarn install --immutable || yarn install`, then typecheck each workspace you changed
     (`yarn workspace <name> typecheck`). Compare with the base branch and fix only errors
     your change introduces: on `develop` the packages that import siblings already fail with
     TS6059 (`rootDir`), which is not part of this update.
   - Android: `cd example/android && ./gradlew assembleDemoDebug --no-daemon`
   - iOS: `cd example/ios && bundle install && bundle exec pod install` (for a pre-release
     test build: `bundle exec pod update IACardLink IACore IAIntegrations IAOrdering
     IAOverTheCounter IAPharmacy IAPrescription`), then
     `xcodebuild -workspace IaSdkReactNativeExample.xcworkspace -scheme IaSdkReactNativeExample
     -configuration Debug -sdk iphonesimulator -destination 'generic/platform=iOS Simulator'
     CODE_SIGNING_ALLOWED=NO build`
   - If a build fails because of the native SDK itself (not the packages), stop and report it.
7. **Commit** the code changes by path, with messages like the repo's history
   (e.g. `fix: align wrapper with native 2.11.0 API`). The committed `.env` must still hold
   `VERSION` (check `git show HEAD:.env`).
8. **Report.** Write Markdown to `$NATIVE_SDK_UPDATE_REPORT` (default
   `native-sdk-update-report.md` in the system temp dir, never inside the repo):
   - the target version and the builds tested against (`*_version`, `*_mode`, `*_ref`);
   - the native API changes found, and for each, what the packages do about it (or why
     nothing is needed);
   - the build results per platform;
   - open points for the reviewer (native bugs, APIs not proxied on purpose, the
     Podfile.lock follow-up, other follow-ups).
