# Disk Space product plan

2026-12-12 · Disk Space · macOS first · ComBba/MacFreeSpace

## Product goal

Use evidence to identify data that current work and recovery no longer need. Recommend compressed archives for material worth keeping that is rarely used. Users do not enter a storage target. The project calculates the expected free space after cleanup within the inspected scope. This is an estimated outcome. It does not determine which items to recommend or when execution ends.

Classify items as **Recommend removal · Recommend archiving · Keep · On hold**. Mark protected items separately and prevent changes to them. Keep reproducible data when it is used repeatedly or expensive to download again. When no item qualifies for a recommendation, explain which areas remain uninspected and what evidence would support a decision.

The first release consists of a local Mac app supporting English and Korean, plus a read-only CLI using the same decision engine. Swift, SwiftUI and Swift Package Manager are the initial technologies to evaluate. Begin by inspecting user-selected locations without administrator privileges, accounts, networking or a persistent daemon. Treat a signed and notarized direct download as the initial distribution approach. Confirm the minimum supported macOS version after testing on physical devices.

## User experience

**Users should understand what an item is for, how cleanup would affect their work and how they could recover it before deciding.** Apply the [item usage and risk guidance design](DECISIONS.md) as a shared acceptance criterion for M1–M10. Standard mode must also show unknown facts and warnings about irreversible changes.

1. **Check the current state.** Show current free space and the inspection scope. Users can start inspecting immediately and adjust which locations to protect.
2. **Explore.** Show the largest categories, an initial group of lower-risk candidates and the reasons for protection. Allow detailed inspection or cancellation during a quick scan. Avoid triggering network volumes or downloading cloud-only files.
3. **Investigate and select.** Explain both why an item may be unnecessary and why it may need to stay. For archive candidates, show the original private storage, estimated archive size, net savings, temporary space required, and the recovery method and time. Select zero items by default. Group items only when their risk, action and recovery method match. Standard mode uses a plain-language summary. Developer mode adds the owning tool, version and path.
4. **Confirm and execute.** Show the exact count and list, originals to retain, expected savings and uncertainty, download or rebuild requirements, and the point after which cancellation is unavailable. Freeze the list after final confirmation. The app must not expand the selection.
5. **Review the result.** Distinguish removal, archiving, moving to Trash, keeping, deferral and failure. Show the project-wide recommendation, the expected final free space for the current selection and the measured result together. End execution after processing the selected scope or when the user stops. Leave remaining candidates in the review list.

### Example first screen using synthetic values

> **32 GB free now · About 35 GB after recommendations · 0 items selected**
>
> We recommend removing 2 GB of temporary output from a completed job because it has no remaining use. An archive could retain 1.2 GB of old diagnostics in about 0.2 GB.
>
> Selecting both actions is expected to add about 3 GB. Your current selection leaves 32 GB free. Backups and running work are protected.
>
> [Review unnecessary data] [Review archive candidates]

When a standard user opens an installer with duplicate names, show the copy to retain beside the others. Exclude files with different contents even if their sizes match. When a developer opens CI dependencies, first show the last job, current activity, lockfile state and reinstall requirements. A lockfile alone does not prove reproducibility.

## Decision order and cleanup scope

| Stage | Examples | Available choice |
| --- | --- | --- |
| 0. Diagnose | APFS volumes and snapshots, large folders, recent changes, unclassified areas | Browse and designate protected locations |
| 1. Recommend removal | Temporary caches from completed jobs, pure build outputs with no remaining use | Select only allowlisted items whose owning job has ended and which have no reuse or recovery references |
| 2A. Review reinstall costs | npm, pnpm, Bun, pip, uv, Gradle, Cargo and Homebrew caches, CI dependencies, Xcode packages, Android boot states, dedicated Docker build caches | Investigate repeated use, active references and reproduction costs. Recommend removal only when the data is shown to be unnecessary. |
| 2B. Archive | Completed CI diagnostic logs, earlier analysis reports, inactive text outputs worth retaining | Recommend only when retention is useful, no program refers to the original location and net savings are positive. Verify the archive separately from replacing originals. |
| 3. Personal decision | Duplicate downloads and installers, large files, superseded versions, unused models and simulators, merged workspaces | Confirm each item's original and purpose. In the first release, only local duplicate downloads can move to Trash. Other items remain available for review. |
| 4. Protect | Running CI, modified files, locks, unpushed commits, Orca sessions, backups, databases, deployment recovery copies, credentials, Docker volumes, system paths and paths with uncertain permissions | Selection is unavailable. When evidence is insufficient, show the exclusion reason and the conditions for reinspection. |

New categories initially support diagnosis only. Similar photos, mail and messaging data, cloud-synced originals, system optimization and unattended deletion are outside the first release. Offer folder exclusions, low-space alerts and relocation guidance without making data duplication the default action.

## Competitive baseline and hypotheses

This comparison covers features described by the products' official sites. Accuracy and speed have not yet been compared under identical conditions.

| Product | Features users can already expect | Difference to test |
| --- | --- | --- |
| [DaisyDisk](https://daisydiskapp.com/) · [CleanMyMac](https://macpaw.com/cleanmymac) | Disk visualization and cleanup across categories | Time needed to progress from a large folder to a safe next decision |
| [Gemini 2](https://macpaw.com/gemini) | Review of duplicate and similar files | Accuracy in distinguishing identical contents, shared blocks and originals that must be retained |
| [Mole](https://mole.fit/docs) · [Meowtenance](https://meowtenance.app/) | Apps and CLIs, developer caches, review of rebuild costs | Incorrect recommendations in cases with hidden running jobs or recovery dependencies |
| [agent-cleanup](https://github.com/luchasarie/agent-cleanup) · [Latent](https://latentmac.com/) | Git and agent cleanup, exploration by development and AI tool | Decisions combining Git registration, actual paths and Orca activity and resume state, followed by result verification |

The differentiation hypothesis is that explaining both why an item can be removed and how much space actually increased will reduce decision time. Compare free diagnosis with a one-time personal purchase first. Safety information, protection and recovery must remain available without a paid feature requirement. Price, naming and licensing are not yet final.

## Implementation order and acceptance criteria

**Development GO** authorizes non-destructive diagnosis and isolated testing. **Changes to real user originals and release** each require their own acceptance decision. Reproduce and fix incorrect recommendations in M0, then integrate the read-only features in M1–M6. Independent implementations and synthetic tests may run in parallel. Enable execution only after the preceding evidence is available.

| Milestone | Deliverable | Required observations |
| --- | --- | --- |
| M0 | Policy and regression tests | Block conflicting restore-failure and capability signals, missing temporary-space evidence, duplicate IDs, positive totals for empty lists, and selections larger than the estimate. Record failure before each fix and success afterward. |
| M1 | Volume and folder analysis, initial app screen | Report scope, time, available space, logical, allocated and private bytes, and omissions together. Show the gap between volume usage and the private-byte total separately. Distinguish inferred paths from evidence of actual ownership. |
| M2 | Explanations of actual use and action-specific risks | Show purpose, evidence, verification time, unknowns, change effects, recovery, reasons to keep and the next choice together. Never infer disuse from modification time alone. Total only eligible items and separate immediate changes from conditional projections. |
| M3 | Byte-for-byte duplicate verification | Check size, hash and contents in sequence. Avoid counting hardlinks and shared blocks twice. Permit a move only after confirming each location's purpose and the copy to retain. |
| M4 | Independent archives and restore | Close an archive made from user-designated test material, then verify it in a fresh process. After extraction, compare contents, relative paths, modes, times, extended attributes and ACLs. Exclude items whose properties cannot be preserved. Corruption, interruption, low-space and path-conflict tests must produce zero lost originals. |
| M5 | Evidence from development tools | For Git, Orca, CI, builds, Docker, virtual devices and AI tools, distinguish location, activity, scheduled use, reproducibility and recovery references. Distinguish unavailable queries from inactivity. Do not install, start tools or change remote state during inspection. |
| M6 | Personal file review | Explain why downloads, installers and residual data might need to stay. Exclude partial downloads, cloud or synced files, and cases where the original among duplicates is uncertain. |
| M7 | Separate selection from execution | Use isolated tests to verify zero default selections, one-time manifests, expiration, immediate reinspection, and cancellation, restart and recovery records. Require zero changes outside approval. Limit real-data changes to the scope selected in the app. |
| M8 | Storage change tracking | Compare two observations only when device, scope and rules match. Distinguish generated bytes from net changes and show changes in access failures. Make no long-term effectiveness claims before 7-day and 30-day observations. |
| M9 | Standard and developer usability | Show the same decisions in the app and CLI. Test English and Korean, keyboard and VoiceOver, cancellation and reinspection, and the usability criteria below with actual users. |
| M10 | Real-device validation and release | On a real Mac, verify free space before and after execution, prediction error and preservation of worktrees, services and backups. Require comparative tasks, installation on a new device, update and uninstall tests, signing, notarization and results for each supported OS. |

### Implementation boundaries and verification order

- The initial development version shares inspection and policy through the Python 3.14 standard library. SwiftUI displays aggregate JSON and initially provides no commands that write user data. Do not port rules into a separate implementation before app–CLI consistency tests.
- Record the device, inspection start and end times, and measurement scope when comparing usage. Report unknown purpose, partial inspection, shared allocation and permission denial separately. Assign no reclaimable bytes to categories with insufficient evidence.
- Validate synthetic files first, followed by completed diagnostic logs, repeatable experiment data and reinstallable dependencies. Start with isolated synthetic material. Creating a test archive of real material is a separate step from replacing originals. Process one batch at a time with at most 1 GB of test space and stop if that limit cannot be met.
- Verification records include code hashes, test results, a distinction between simulated calculations and physical measurements, and unsupported conditions. Keep personal paths and raw device measurements outside the public repository. Review the [measurement and protection design](SAFETY.md) and [decision cases](acceptance.json) together.

### Release criteria

- In each group of five standard users and five developers, at least four people must independently explain an item's purpose, cleanup effects, recovery method and immediate free-space change, and choose appropriately among removal, archiving and keeping within three minutes. Require zero selections of protected items and zero lost originals.
- Use the same synthetic directories and development work state for comparisons. Record incorrect recommendations, missed candidates, completion time and download costs for each tool. Target a first result within three seconds and a cancellation response within one second. Publish the reference device, file count, peak memory and timing distribution.
- Assess quality through incorrect removal recommendations, missed unnecessary data, successful restoration of retained data, archive net-savings prediction error and unverified scope. Report actual reclaimed space only from volume measurements. Do not reward deletion volume or progress toward a free-space target.
