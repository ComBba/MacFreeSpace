# Disk Space for macOS

## Getting started

Run these commands from the repository root.

```sh
sh Desktop/build.sh
sh Desktop/test.sh
```

Open the app at the path printed by the build script in Finder. The app uses SwiftUI and AppKit and is built for the CPU architecture of the Mac compiling it. The target is macOS 14 or later. The operating system used for actual validation was macOS 27.0.1. The build has only a local ad hoc signature. It has not been Developer ID signed or notarized. Inspection requires `/Library/Frameworks/Python.framework/Versions/3.14/bin/python3`.

Preview 2 starts in English. Open the settings control in the top toolbar and select Korean under **Language**, or launch the executable with `--korean`, to use Korean. `--english` selects English explicitly. Preview 1 starts in Korean.

- **Inspect internal disk** reads metadata on the Data volume. It skips the current account's Music, Photos, Movies, Documents, Desktop, Downloads, Trash and some app libraries. Check **Partial scan** for exclusions. macOS may ask for access to other protected paths. Cancelling a scan does not finalize a new result.
- **Compare downloads** reads supported files directly inside Downloads and finds groups with identical content. Its aggregate logical size includes all but one copy in each group.
- **Choose a folder** supports metadata inspection, duplicate comparison, and compression analysis of logs last modified at least 90 days ago or source files and documents last modified at least 30 days ago. Use content analysis on local folders that are not synchronized. It creates no archive and leaves originals unchanged.
- **Open a previous report** loads JSON exported by `report.py`. Historical measurements display the inspection time. **Explore a sample** opens the bundled synthetic report, labeled separately from real measurements.

## Reading the results

Free space and the circular utilization display at the top refer to the entire disk. Private storage in the list is the verified total within the inspection scope. Each bar is scaled relative to the largest category. It does not represent estimated reclaimable space.

Selecting a category displays its inferred purpose, possible cleanup effects and checks to make first. A folder name does not establish usage history. Protected items can be filtered separately. Categories marked **Save for review** appear under **Saved**. These marks last only while the current report is open and do not authorize cleanup.

The top settings control changes the language and developer details. Developer details affect display only. Developer tool inspection is a separate inspection option. Command-O selects a folder, Return inspects the selected folder, and Escape cancels inspection. The minimum window size is 940 × 600. Appearance follows the system theme.

## Reproduction and verification

`test.sh` typechecks the complete module, runs report contract, risk guidance and list-state tests, and builds the app in a new temporary folder. It checks the start, synthetic, English dark-mode and bundled-engine views, and verifies that cancelling a scan creates no result. Exit code 2 is the expected failure for cancellation.

```sh
APP=$(sh Desktop/build.sh)
BIN="$APP/Contents/MacOS/DiskSpace"
"$BIN" --fixture "$PWD/Desktop/example.json" --english --render "$TMPDIR/storage-example-$$.png"
"$BIN" --fixture "$PWD/Desktop/example.json" --dark --english --category docker --width 940 --height 600 --render "$TMPDIR/storage-dark-$$.png"
```

`--snapshot` displays saved real aggregates. `--fixture` displays a synthetic report. `--render` does not activate the app and fails if the destination PNG already exists. `--inspect` and `--cancel-after` are for render tests only. During development, `--project-root` can specify a trusted engine path. Normal execution uses only the engine inside the app bundle.

## Cleanup tools

Open **Cleanup tools** in the top toolbar of a live inspection screen. From a sample or previous report, return to the start screen first. Leaving a cleanup tool clears the previous inspection result and displays refreshed free space.

- **Review download copies** requires the operator to select two files directly inside local `~/Downloads`. It checks identical content, matching permissions and extended attributes, current-user ownership, a single link and a size no greater than 512 MiB. After rechecking file identifiers and change times, it moves one copy to Trash. The operator must check synchronization and references from other apps. The app does not empty Trash.
- **Clean test builds** handles only this project's `contract`, `guidance` and `dashboard` executables under `disk-space-checks.XXXXXX` in the private temporary directory assigned by macOS. An older item is offered for review only when an identical newer copy exists. Immediately before permanent removal, the tool rechecks use, SHA-256, actual bytes, identifiers and timestamps. To recover, copy the retained file back to the original path or create a new test build with `sh Desktop/test.sh`. The retained file is also temporary and cannot serve as a long-term backup.
- Permanent deletion of other projects' build outputs, tool caches, Git workspaces and personal data is unsupported. Other activity can change volume free space between the measurements immediately before and after a task.

### Trash integration test

Ordinary tests substitute a function for the Trash operation. The separate test below creates two temporary files, moves one to the actual macOS Trash, restores it, and checks both files' content. It leaves pre-existing Trash items untouched.

```sh
OUT="$(mktemp -d)"
swiftc -swift-version 5 -warnings-as-errors -parse-as-library Desktop/DuplicateReview.swift Desktop/TrashIntegration.swift -o "$OUT/trash-check"
"$OUT/trash-check" --temporary-pair
```

Long-term observation with real user data, VoiceOver listening, general user task testing and notarization remain outstanding.
