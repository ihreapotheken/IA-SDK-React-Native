---
name: native-sdk-update
description: Update the React Native SDK to a new native ia.de AppSDK version (Android + iOS) on its own branch. Bumps ANDROID_APPSDK_VERSION/IOS_APPSDK_VERSION in .env, tests against the newest published or pre-release (beta/rc) native build of that version, adapts the native modules and TypeScript API to the native public API changes, adds a demo-app test utility for every new API, builds the example app on both platforms and commits. Use when asked to update, bump or move the SDK to a native SDK version. The "Native SDK update (agent)" workflow runs it on the self-hosted runner.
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
and don't redo the earlier steps. `NATIVE_SDK_QUALITY_CHECK` is the quality check script, and a
second agent reviews the result after you (see "Review").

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
6. **Add a test utility in the demo app for every new or changed API**, so QA can try it in
   the deployed demo (`example/packages/demo/src/`). Each one is a button, toggle or log entry
   whose title names the feature:
   - a method: an `ActionRow` in the matching section of `tabs/ServicesTab.tsx` (or
     `tabs/CardLinkTab.tsx`) that calls it and shows the result;
   - a configuration or QA option: an option in `sdk/initConfig.ts` with a toggle in the
     "Initialization" section of `tabs/HomeTab.tsx`, like "Show test pharmacies in Apofinder
     (QA)", so it can be switched before the SDK starts;
   - a callback or event: logged in `testing/sdkListeners.ts` (Events tab), plus a choice in
     `testing/testSettings.ts` when the host answers it;
   - a screen or view: an entry in `tabs/ScreensTab.tsx` or `tabs/ViewsTab.tsx`;
   - new fields of a model that an existing button returns (e.g. Get Pharmacy): check that the
     result shows them, otherwise extend the button.
   Follow the demo's structure and the shared components (`@ia-example/shared`).
7. **Improve existing code** where it helps the update, in separate commits prefixed like the
   repo's history (`fix:`, `refactor:`, `docs:`):
   - bugs or platform mismatches in the code you touch, native APIs that are already proxied
     but mapped incompletely, outdated docs or comments, and TODOs in that area (for example
     an option the demo hardcodes instead of letting QA switch it);
   - keep the public API compatible unless it is wrong, and keep every change small and easy
     to review: no repo-wide reformatting, renames or rewrites;
   - list every improvement and its reason in the report.
8. **Verify** and fix until everything passes:
   - `yarn install --immutable || yarn install`, then typecheck each workspace you changed
     (`yarn workspace <name> typecheck`). On `develop` the packages that import siblings
     already fail with TS6059 (`rootDir`); fix only errors your change introduces.
   - The example apps are typechecked by the quality check (step 9), with the SDK packages
     resolved from their sources the way Metro does; it must pass. Don't go by a plain
     `yarn tsc --noEmit -p .` at the root: it resolves the packages to their stale `lib/`
     builds and reports errors that aren't real.
   - Android: `cd example/android && ./gradlew assembleDemoDebug --no-daemon`
   - iOS: `cd example/ios && bundle install && bundle exec pod install` (for a pre-release
     test build: `bundle exec pod update IACardLink IACore IAIntegrations IAOrdering
     IAOverTheCounter IAPharmacy IAPrescription`), then
     `xcodebuild -workspace IaSdkReactNativeExample.xcworkspace -scheme IaSdkReactNativeExample
     -configuration Debug -sdk iphonesimulator -destination 'generic/platform=iOS Simulator'
     CODE_SIGNING_ALLOWED=NO build`
   - If a build fails because of the native SDK itself (not the packages), stop and report it.
9. **Quality check.** Run `bash scripts/ci/quality-check.sh` (in CI the workflow's copy,
   `bash "$NATIVE_SDK_QUALITY_CHECK"`, which compares with the run's base branch) and fix what
   it reports. It checks Prettier formatting only in new files and in files that were
   formatted on the base: run `node_modules/.bin/prettier --write` on those you changed, and
   leave the older unformatted files it lists as skipped as they are. Then review your own diff
   (`git diff origin/develop...HEAD` plus the working tree) against these rules and the native
   API changes: every new API proxied on both platforms where the SDKs have it, each with its
   demo test utility, docs updated, nothing unrelated. In CI a second agent reviews it again
   after you (see "Review" below) and the workflow runs the quality check as a gate.
10. **Commit** the code changes by path, with messages like the repo's history
   (e.g. `fix: align wrapper with native 2.11.0 API`). The committed `.env` must still hold
   `VERSION` (check `git show HEAD:.env`).
11. **Report.** Write Markdown to `$NATIVE_SDK_UPDATE_REPORT` (default
   `native-sdk-update-report.md` in the system temp dir, never inside the repo):
   - the target version and the builds tested against (`*_version`, `*_mode`, `*_ref`);
   - the native API changes found, and for each, what the packages do about it (or why
     nothing is needed);
   - a table of every new or changed wrapper API: the API, the change in the wrapper, and its
     test utility in the demo (tab or section, and the button or setting title);
   - the improvements to existing code, each with its reason;
   - a `## Checks` section: the quality check result and the build results per platform (the
     `## Quality check` section belongs to the review agent);
   - open points for the reviewer (native bugs, APIs not proxied on purpose, the
     Podfile.lock follow-up, other follow-ups).

## Review (the quality check agent in CI)

After the update agent, the workflow starts a second agent with a fresh context to review the
branch like a strict reviewer and fix what is wrong. When you are that agent:

1. Read the report and `git diff <base>...HEAD`. Check the native API changes yourself (step 4)
   rather than trusting the report.
2. Check that:
   - every host-facing native API change is handled: proxied on both platforms where the SDKs
     have it, or the report explains why not;
   - every new or changed wrapper API has a demo test utility (step 6) that calls it with
     sensible arguments and shows the result or the effect;
   - mappings match the native types (names, nullability, units, enum values) on both
     platforms, and follow the existing patterns (QA options included);
   - docs and the CHANGELOG match the code;
   - the rules above hold (no test pins, local paths or secrets; Git rules of CLAUDE.md);
   - improvements are small, correct and listed; nothing unrelated changed.
3. Fix what you find in new commits (e.g. `fix: review of the native 2.11.0 update`), then
   rerun the quality check and the builds your fixes affect (step 8).
4. Append a `## Quality check` section to the end of the report: what you checked, what you fixed (with
   the commits), and what is left for the human reviewer. Don't rewrite the rest of the report,
   except to correct statements that are wrong.
