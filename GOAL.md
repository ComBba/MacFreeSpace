# Product completion goal

Begin non-destructive development and isolated testing. Evaluate staged validation, changes to real user data and release separately.

```text
Complete a macOS app and diagnostic CLI in ComBba/MacFreeSpace that identify genuinely unnecessary data for safe cleanup and retain valuable material through compressed archives. Users do not enter a storage target. The project determines expected final free space from the inspection results.

[Acceptance criteria]
Apply DECISIONS.md at every stage. Users must understand each item's purpose, evidence of actual use, unknowns, potential losses and inconvenience, recovery method and expected free space before deciding whether to keep, protect, recheck or clean it. Actions with insufficient explanations or evidence cannot be selected.

1. Follow M0–M10 in PLAN.md and the requirements in SAFETY.md. On a physical device, show the logical, allocated and private storage for the selected folders, unmeasurable areas and current free space in the app and CLI. Do not confirm long-term effects before 7-day and 30-day observations of the same device and scope.

2. Classify downloads and caches in standard mode and CI, builds, packages, Git, Orca, Docker and virtual devices in developer mode under the same protection policy. Connect evidence for removal, archiving, keeping and deferral with individual or equivalent-group selection, confirmation, revalidation and result review in one flow.

3. Convert every case in acceptance.json into an automated test. Inject link substitution, mid-operation changes, interruption, original loss, permission failures and approval replay. Verify zero changes to protected items or items outside the selection. Demonstrate Trash moves and restoration, original preservation under archive corruption or insufficient space, full hash and metadata comparison and restore, and removal of reproducible items using isolated APFS test data.

4. Determine the project's final free-space projection by adding the net reclaimable bytes of non-overlapping unnecessary items and the net savings from eligible archives to baseline free space. Separate unverified projections from the user's selected plan. Process only the selected scope on the real Mac. Verify before-and-after bytes, prediction error, services, backups and workspaces, plus failures, deferrals and restoration. Record an outcome or deferral reason for every candidate. Do not end execution or increase risk to reach a storage number.

5. Record evidence for English and Korean screens, keyboard and VoiceOver use, usability tasks for both user groups, comparisons under equal conditions, builds, tests, installation, signing, notarization and uninstall. Never mark unverified items complete.

[Authorization and prior experience]
Prioritize project rules and lessons from earlier physical measurements. Proceed autonomously with local implementation, real-device diagnosis, isolated tests and revalidation. For each runnable version, report its code, test results and remaining limitations. Keep local audit records and raw sessions private.

[Protection]
Select zero items by default. Do not change administrator privileges or services. Revalidate targets and originals before execution. Exclude system files, credentials, retained backups, recovery paths, operational databases, sessions, active work and items with uncertain eligibility. Do not remove originals before archive verification, create unnecessary copies or delete automatically. Development approval does not substitute for the selection of real user data. Restore test changes at the end of each test and prove restoration. If a time or turn limit is reached, record unmet criteria and the supporting evidence.
or stop after 100 turns
```
