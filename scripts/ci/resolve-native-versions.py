#!/usr/bin/env python3
"""Find the newest native ia.de AppSDK build to test a wrapper update against.

    python3 scripts/ci/resolve-native-versions.py 2.11.0 [--android X] [--ios Y] [--github-output FILE]

A wrapper ships with the plain target version in .env (e.g. 2.11.0), but while the
native SDKs are still in beta/rc that version usually isn't published yet. This
picks, per platform, the newest build of the target version, so the wrapper is
tested against the API it will ship with:

  stage order: VERSION-beta.N < VERSION-rc.N < VERSION   (higher N wins)

Android: published versions are the GitHub Packages versions of
  de.ihreapotheken.sdk.integrations (IA-SDK-Android, beta + stable only); candidate
  sources are the IA-SDK-Dev-Android tags (rc tags are never published to Maven).
iOS: published versions are the IA-SDK-iOS tags (SwiftPM + CocoaPods specs);
  candidate sources are the IA-SDK-Dev-iOS tags.

The newest candidate wins. If it is published the wrapper consumes it directly
(mode=published); otherwise it has to be built from the native repo at that ref
(mode=build) with scripts/ci/build-native.sh. Without any tag of the version, the
native repo's release/VERSION branch is built, else develop.

--android/--ios override the pick: a published version is consumed, anything else
is treated as a native-repo ref (tag/branch/sha) to build.

Prints KEY=VALUE lines (also appended to --github-output):
  android_mode, android_version, android_ref, ios_mode, ios_version, ios_ref
`*_version` is what goes into .env while testing: the published version, or for
mode=build a label for the local build (a beta/rc tag's name, else VERSION-local.<sha>;
never a plain release version, which would shadow the real artifact in mavenLocal).
Needs a token with read access to the org's repos and packages in GH_TOKEN /
GITHUB_TOKEN / PAT.
"""
import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

ORG = "ihreapotheken"
ANDROID_PACKAGE = "de.ihreapotheken.sdk.integrations"
ANDROID_DEV_REPO = "IA-SDK-Dev-Android"
IOS_PUBLIC_REPO = "IA-SDK-iOS"
IOS_DEV_REPO = "IA-SDK-Dev-iOS"
STAGES = {"beta": 0, "rc": 1, None: 2}


def token():
    for key in ("GH_TOKEN", "GITHUB_TOKEN", "PAT"):
        if os.environ.get(key):
            return os.environ[key]
    sys.exit("resolve-native-versions: set GH_TOKEN (or GITHUB_TOKEN / PAT) to a token that can read the org")


def api(path, allow_404=False):
    req = urllib.request.Request(
        "https://api.github.com" + path,
        headers={
            "Authorization": "Bearer " + token(),
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "ia-sdk-wrapper-ci",
        },
    )
    for attempt in range(1, 4):
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                return json.load(resp)
        except urllib.error.HTTPError as err:
            # The commits endpoint answers 422 for a ref that doesn't exist.
            if allow_404 and err.code in (404, 422):
                return None
            if err.code < 500 or attempt == 3:
                sys.exit(f"resolve-native-versions: GET {path} failed: HTTP {err.code} {err.read()[:300]!r}")
        except (urllib.error.URLError, TimeoutError, ConnectionError) as err:
            if attempt == 3:
                sys.exit(f"resolve-native-versions: GET {path} failed: {err}")
        time.sleep(5 * attempt)


def rank(version, target):
    """Sort key for VERSION, VERSION-beta.N, VERSION-rc.N; None for anything else."""
    m = re.fullmatch(re.escape(target) + r"(?:-(beta|rc)\.(\d+))?", version)
    if not m:
        return None
    return (STAGES[m.group(1)], int(m.group(2) or 0))


def newest(versions, target):
    ranked = [(rank(v, target), v) for v in versions]
    ranked = [rv for rv in ranked if rv[0] is not None]
    return max(ranked)[1] if ranked else None


def tags(repo, prefix):
    refs = api(f"/repos/{ORG}/{repo}/git/matching-refs/tags/{urllib.parse.quote(prefix)}") or []
    return [r["ref"][len("refs/tags/"):] for r in refs]


def commit_sha(repo, ref):
    """SHA of a branch, tag or commit in the repo, or None if it doesn't exist."""
    data = api(f"/repos/{ORG}/{repo}/commits/{urllib.parse.quote(ref, safe='')}", allow_404=True)
    return data["sha"] if data else None


def android_published():
    names = []
    for page in range(1, 6):
        batch = api(f"/orgs/{ORG}/packages/maven/{ANDROID_PACKAGE}/versions?per_page=100&page={page}") or []
        names += [v["name"] for v in batch]
        if len(batch) < 100:
            break
    return names


def build_label(target, dev_repo, ref):
    """Version label for a local build of ref. A pre-release tag keeps its name; anything else,
    including a release tag that isn't published yet, gets VERSION-local.<sha>, so a local build
    never takes a release version (it would shadow the real artifact in mavenLocal)."""
    if re.fullmatch(r"\d+\.\d+\.\d+-(beta|rc)\.\d+", ref):
        return ref
    sha = commit_sha(dev_repo, ref)
    if not sha:
        sys.exit(f"resolve-native-versions: {ref!r} is neither published nor a ref in {dev_repo}")
    return f"{target}-local.{sha[:9]}"


def resolve(target, published, dev_repo, override):
    """published(prefix) lists the published versions starting with prefix."""
    if override:
        if override in published(override):
            return "published", override, ""
        if not commit_sha(dev_repo, override):
            sys.exit(f"resolve-native-versions: {override!r} is neither published nor a ref in {dev_repo}")
        return "build", build_label(target, dev_repo, override), override
    candidates = published(target) + tags(dev_repo, target)
    best = newest(candidates, target)
    if best and best in published(target):
        return "published", best, ""
    if best:
        return "build", build_label(target, dev_repo, best), best
    for branch in (f"release/{target}", "develop"):
        if commit_sha(dev_repo, branch):
            return "build", build_label(target, dev_repo, branch), branch
    sys.exit(f"resolve-native-versions: nothing to test {target} against in {dev_repo}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("version", help="target native SDK version, e.g. 2.11.0")
    parser.add_argument("--android", default="", help="Android version or IA-SDK-Dev-Android ref to test against")
    parser.add_argument("--ios", default="", help="iOS version or IA-SDK-Dev-iOS ref to test against")
    parser.add_argument("--github-output", default="", help="file to append KEY=VALUE lines to")
    args = parser.parse_args()
    if not re.fullmatch(r"\d+\.\d+\.\d+", args.version):
        sys.exit(f"resolve-native-versions: version must look like 2.11.0, got {args.version!r}")

    android_versions = android_published()
    android = resolve(
        args.version,
        lambda prefix: [v for v in android_versions if v.startswith(prefix)],
        ANDROID_DEV_REPO,
        args.android.strip(),
    )
    ios_tags = {}
    ios = resolve(
        args.version,
        lambda prefix: ios_tags.setdefault(prefix, tags(IOS_PUBLIC_REPO, prefix)),
        IOS_DEV_REPO,
        args.ios.strip(),
    )

    lines = []
    for platform, (mode, version, ref) in (("android", android), ("ios", ios)):
        lines += [f"{platform}_mode={mode}", f"{platform}_version={version}", f"{platform}_ref={ref}"]
    print("\n".join(lines))
    if args.github_output:
        with open(args.github_output, "a", encoding="utf-8") as fh:
            fh.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
