# Helping users decide what to clean

This document defines the design and acceptance criteria for a future development version. Read it alongside the [current implementation scope](DEVELOPMENT.md). A single detail view must explain who uses an item and why, what a change would affect, how to recover, and how much free space would remain. Keeping the item must remain an available choice.

## 1. From the first screen to a decision

1. **What is using this space?** Show current free space and inspection coverage, then group usage by purpose. Expand large categories into actual apps, projects, and jobs. Distinguish current use, retention for reuse, required preservation, and space needing further investigation. Show permission denials and accounting differences separately.
2. **What should I review first?** Separate items into Ready for review, Needs more evidence, and Protected. Present lower-impact actions first. Within the same risk level, prioritize the largest expected net saving. Put large unknown items at the top of the second list. If no candidates qualify, explain how to investigate the largest unknown item.
3. **Review one item.** The first line states its purpose and the app that uses it. The second gives its current status and supporting evidence. The third explains the impact of a change and the recovery options. Show reasons to act and reasons to keep it. Expanding the item reveals evidence and target files. Standard and developer modes permit the same actions.
4. **Compare the selected outcome.** Start with zero selections. Keep as is excludes an item from this plan. Always protect also applies to future scans. Check again refreshes only the relevant evidence. Group selection is available only for items with the same owner, purpose, risk, and recovery procedure. Individual items can be deselected. Removing protection does not make an item selectable until it has been scanned again.
5. **Confirm before changing anything.** Summarize the targets, the originals to retain and their locations, affected apps, recovery procedure, irreversible steps, and current and projected free space. Distinguish review from execution with labels such as Review selection and Move 3 selected files to Trash. If conditions change, stop that group and explain why.
6. **Check the result.** Distinguish completed, skipped, and failed items. Show the measured change in free space and its difference from the estimate. Offer Restore to original location for recoverable items and How to rebuild for items that can only be regenerated. Rescan unfinished items after an interruption.

## 2. Evidence required for usage status

| Status shown | Required evidence and wording | Decision |
|---|---|---|
| In use now | A direct connection between the file or workspace and a running job, with the observation time | Protect. Rescan after the job ends. |
| Needed again | A scheduled build, resumable session, or recovery or deployment reference | Protect. Identify the job that needs it. |
| Recent use confirmed | Actual usage records from the owning tool, with timestamps and the observation period | Keep. Show the cost of recreating it. |
| No usage recorded during the observation period | A known source and observation period, with complete coverage for that period | Consider eligibility only when additional evidence supports it. |
| Usage unverified | Location-based inference alone, failed or incomplete queries, conflicting evidence, or stale observations | Hold. Explain what to check again. |

Label a modification timestamp only as Last modified. Distinguish when a file was read, when an app last ran, and when that specific file was actually used. Missing usage records do not establish that an item can be cleaned. Without a confirmed owner, use wording such as Likely Android-related, based on folder location. Users may describe personal uses, but that response cannot override system protection or missing evidence.

## 3. Explain risk for the selected action

| Impact | What the user needs to know | Available choices |
|---|---|---|
| Low | The item is a one-time output that completed jobs and recovery paths no longer reference. Identify what will disappear and how to recreate it. | Select verified items individually or as a group. Explain separately that permanent removal cannot be undone. |
| Caution | The next run may take longer or need internet access, an account, downloads, extraction, or restoration. | Compare costs and alternatives before selecting. Label unmeasured time or storage costs as Not measured. |
| High | Personal files may move or links used by other jobs may break. | In the first release, allow individual Trash moves only for local duplicate downloads with a verified retained copy and independence from other uses. Keep other items inspection-only. |
| On hold | Purpose, recovery conditions, sharing relationships, or expected impact is unclear. | Allow Keep, Check again, and Protect only. Explain the evidence needed in one sentence. |
| Protected | A running job, unique user state, or recovery, security, or operational policy requires preservation. | Disable changes. Show the reason and policy. |

Do not rely on color alone. If several impacts apply, show the largest first. Evaluate the risks of a compression **test** and **replacing originals** separately. A large allocation does not reduce protection.

## 4. Explanations by purpose

The following wording depends on the evidence available. Show a statement only when that device provides evidence for it.

| Item | How to establish its purpose | Cleanup effects and possible decisions |
|---|---|---|
| App and package caches | Confirm that the owning app treats it as temporary storage, whether it is reused frequently, and whether it can be downloaded again. | The next run may be slower or fail offline. Keep frequently used caches and review one-time caches only. |
| CI and build outputs and dependencies | Check completed and scheduled jobs, rebuild tests, pinned versions, and deployment references. | The next build may be slower or unable to retrieve the same version. Distinguish finished releases from reproducible outputs. |
| CI logs and repeated diagnostic material | Check incident investigation and audit retention periods, tools that read the original path, and an actual restoration test. | Searching or diagnosing may require restoration after compression. Retain files whose locations are required and consider archiving the rest. |
| Duplicate downloads | Check every copy's location, identical contents, attributes, synchronization, references from other apps, and the copy to retain. | Identical content can still have path dependencies. Compare copies and designate a keeper. Immediate reclaimed space after a Trash move is 0. |
| Git worktrees and Orca | Check unsaved changes, commits absent from the remote, ignored files, session resumption, and other workers' use. | Edits or the location needed to resume work may be lost. Explain protection and hold decisions. Allow inspection only for original workspaces. |
| Docker | Separate build cache, images, and volumes. Verify current use, sharing, and the local engine. | Distinguish slower builds from database loss. Protect data volumes and review verified dedicated cache only. |
| Android and virtual devices | Distinguish installation tools, device images, and state stored inside each virtual device. | Redownloading and recovering internal test-device data require different procedures. Protect user state and make images inspection-only. |
| AI models and sessions | Distinguish model versions and download authorization from conversations, experiments, and recovery history. | Explain download costs or loss of session resumption. Make models inspection-only and protect sessions. |
| Backups and recovery copies | Check policy-required restore points, deployment versions used for rollback, and their references. | Removing them can eliminate a recovery point after an incident. Exclude required copies from selection. |
| Other and inaccessible space | Show the largest subfolders first and explain failed queries. | The purpose remains unknown. Offer Show in folder or Check again and exclude it from estimates. |

## 5. Examples shown to users

All examples below use synthetic data.

> **Video editor previews, 1.2 GB · Caution · Keep recommended**<br>
> This project used the previews four times in the last seven days. The source video is stored elsewhere.<br>
> Cleaning them would regenerate previews on the next edit. The last generation for this project took six minutes.<br>
> **[Keep as is] [View usage records]**

> **Completed-build error logs, 300 MB · On hold · Review archiving**<br>
> The job has finished. We have not confirmed whether any program reads the original location.<br>
> The estimated archive size is 20 MB. Keeping the originals would reduce free space by about 20 MB. An increase of about 280 MB requires verified restoration followed by replacement of the originals.<br>
> **[Check whether the original location is required] [Keep as is]** · Replacement is locked.

> **Three installers · Identical contents · No keeper selected**<br>
> The same content exists in three locations. Open each folder to establish which locations are needed.<br>
> Moving a copy to Trash immediately reclaims 0 B.<br>
> **[Compare copies] [Keep all]**

> **Temporary automated-build output, 600 MB · Low impact · Removal recommended**<br>
> The job has finished. Future jobs and recovery procedures do not use this file. A rebuild test with the same inputs passed.<br>
> Removal would free about 600 MB. The original file cannot be restored and must be rebuilt if needed.<br>
> **[Add to cleanup list] [Keep as is]** · Files remain unchanged at this stage.

## 6. Implementation order and acceptance criteria

1. **Connect evidence in M1 and M2.** Separate category totals from individual targets in <code>report.py</code>. Each target has an identifier, owner and purpose, usage status, evidence source, time, observation period and gaps, reasons to recommend or retain it, and the next verification step. Record each action's impact, restoration procedure, required time, network and temporary space, immediate and conditional net changes, eligibility, and blocking reasons. Distinguish unmeasured values from zero. Keep sensitive paths in local detail views only.
2. **Connect the scenarios in M3 through M6.** Start with duplicate-download comparison, CI log archiving, and protection of active worktrees. Then expand to app and build caches and large unclassified areas. Display the inspection limits of <code>developer_audit.py</code>, <code>duplicates.py</code>, and <code>archive_review.py</code>. Use the same decision rules across modes.
3. **Verify selection previews before M7.** In <code>preview.py</code>, allow only one action for the same original. With no selection, projected free space must equal the baseline. Subtract the cost of an archive when it is created. Count net savings only after replacing the originals. Count a Trash move as zero reclaimed space. Do not subtract a cost twice. Recommendations must not change the selection automatically.
4. **Connect confirmation and results in M7 and M8.** Inject a new job, a missing keeper, expiration, file or evidence changes, and access denial. Verify blocked execution and specific explanations. Distinguish restoration from regeneration and separate storage changes caused by other jobs from cleanup results.
5. **Measure comprehension in M9 and M10.** Give five general users and five developers tasks resembling the examples. In each group, at least four people must independently explain the purpose, cleanup effect, recovery method, and immediate storage gain, then make an appropriate choice within three minutes. There must be zero selections of protected items, removal recommendations for unverified items, changes outside the selection, and losses of retained originals.

### Decision cases to add to automated tests

| Input | Expected result |
|---|---|
| A file was modified a year ago but a job has it open. | In use now, protected. Age does not produce a removal recommendation. |
| Usage-record lookup fails or covers only part of the data. | Usage unverified, with the failure reason and a rescan option. |
| A frequently used cache is also known to be reproducible. | Explain repeated use and regeneration costs first, then keep it. |
| A keeper disappears or synchronization or attribute differences are found. | Deselect moves for that group and display the blocking reason. |
| Original-path dependencies, restoration failure, or insufficient temporary space are found after compression. | Block replacement, retain originals, and exclude unconfirmed savings. |
| An active build or resumable session is found after selection. | Stop group execution and show the changed usage evidence. |
| Compression and removal are selected for the same file. | Reject the duplicate action and leave the selection total unchanged. |
| A new category, unknown action, or missing evidence is encountered. | Hold, with no change button. Standard mode, developer mode, and the CLI reach the same conclusion. |
