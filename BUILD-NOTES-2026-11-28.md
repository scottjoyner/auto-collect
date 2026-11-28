# Build, test & provenance notes — 2026-11-28

Dated, read-only survey of this worktree (`agent/repo-slice-auto-collect-20261128`,
base `d1833f9`). Records how the project is actually built and what "tests"
mean here, so a new contributor does not have to reverse-engineer the Xcode
project. No production code was changed.

## Provenance

- `origin`: https://github.com/scottjoyner/auto-collect.git
- `upstream`: https://github.com/aaronpk/Overland-iOS.git
- This is a fork of Overland-iOS. `README.md` line 1 states the AutoCollect
  intent: "extend the Overland Application to include capturing audio and
  lcoations of the audio, and log this info to a db" (typo is in the source).
- Base commit: `d1833f9` "Update README.md" (2025-10-10).
- License: Apache-2.0. Contributions 2017+ Aaron Parecki and contributors;
  2013–2016 Esri, Inc. (`LICENSE`, `README.md` §License).

## Build entry points

- Requirements per `README.md` §Development Setup: Xcode and Homebrew; a paid
  Apple Developer account is *not* required.
- Dependency bootstrap (exact content of `ci_scripts/ci_post_clone.sh`, which
  is executable and named as a CI post-clone hook):
  - `brew install cocoapods`
  - `pod install`
- Pinned dependencies (`Podfile` / `Podfile.lock`): AFNetworking `4.0.1`,
  FMDB `2.7.5`; lockfile generated with CocoaPods `1.14.2`. `Podfile` declares
  only one CocoaPods target, `Overland`; `Pods/` and `*.xcworkspace/` are
  git-ignored.
- Workspace to open after `pod install`: `Overland.xcworkspace`.
- Shared scheme: `Overland.xcodeproj/xcshareddata/xcschemes/Overland.xcscheme`.
  Its `BuildAction` builds exactly one buildable, `Overland.app`
  (BlueprintName `Overland`).
- The Xcode project contains exactly one `PBXNativeTarget` (`Overland`,
  `com.apple.product-type.application`). The `GPSLogger/` directory (AppDelegate,
  GLManager, LOLDatabase, view controllers, etc.) is a *source group* inside
  that target, not a separate build target.
- Project settings in `project.pbxproj`: `MARKETING_VERSION = 1.3`,
  `PRODUCT_BUNDLE_IDENTIFIER = com.aaronpk.overland`,
  `IPHONEOS_DEPLOYMENT_TARGET = 14.0` (Debug) / `15.0` (Release). The README
  asks you to change the bundle ID and signing team locally before running.
- On-device run flow (README): select *Overland*, set Identity → Bundle
  Identifier and Signing → Team (Personal Team), plug in device, Product →
  Destination → device, Product → Run (⌘R), then trust the developer profile
  on the device.

## Test entry points

- There is **no automated test target**. The scheme's `<TestAction>` has no
  `TestableReference` (empty), and `project.pbxproj` has no `XCTest` bundle.
  `shouldAutocreateTestPlan = YES` does not create tests by itself.
- Consequently `xcodebuild test -scheme Overland` would have no testable to
  run; "testing" in this repo is the manual on-device run above plus checking
  the HTTP endpoint receives the expected JSON (`{"result":"ok"}` by default,
  or any 2xx when "Consider HTTP 2XX Successful" is enabled — README §Trip
  Settings).
- Do not claim an automated suite exists; add a test target first.

## Discrepancies worth verifying (facts, not fixes)

1. `README.md` §Development Setup tells you to `git clone` the **upstream**
   URL (`aaronpk/Overland-iOS`), not this fork's `origin`. A clone following
   the README will not contain the AutoCollect changes.
2. `Podfile` declares `platform :ios, '11.0'`, while the Xcode project sets
   `IPHONEOS_DEPLOYMENT_TARGET` to `14.0`/`15.0`. The effective minimum is
   the project value; the Podfile line is stale.
3. `project.pbxproj` still carries `Pods-GPSLogger.*.xcconfig` file references,
   but there is no `GPSLogger` target or CocoaPods target today — stale
   references only.

## Scope of this review

Docs-only addition. Per the 2026-11-28 review constraints: no builds, test
execution, services, or network beyond `git push`; static checks only
(`git diff --check`). All statements above were read from the listed files at
base `d1833f9` (except the dated note itself).
