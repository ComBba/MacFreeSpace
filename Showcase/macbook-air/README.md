# MacBook Air field report

[Back to MacFreeSpace](../../README.md#macbook-air-field-report) · [Download the report](DiskSpace-report.pdf) · [Live app capture](#later-live-reading)

On December 12, 2026, between 17:33 and 17:44 local time, free space on the same Data volume rose from **79,875,596,288 bytes to 86,027,599,872 bytes**.

![Free space increased from 79.88 GB to 86.03 GB for a net gain of 6.15 GB](00-overview.png)

The seven report images summarize recorded measurements. We used Disk Space for inspection and local tools including npm, uv, APFS and verification scripts for cleanup. We did not capture the app at each step. The report omits private paths and filenames. See [what the preview can change](../../README.md#cleanup-tools).

The six measurements total 6,267,625,472 bytes. For logs we compared allocated bytes before and after archiving. The other five figures measure free space during each action. Disk activity continued between steps. The first and last volume readings give the **net gain of 6,152,003,584 bytes**.

## Inactive CI dependencies

Removed packages that four idle build workspaces could reinstall. The four workspaces had 1, 1, 7 and 8 dependency folders. We verified the lockfiles and install commands, checked 87,026 ignored files and compared Git status before and after cleanup.

![Inactive CI dependencies, 17 folders, 2.17 GB measured](01-ci.png)

The next build may need time and a network connection to reinstall packages. We skipped the active runner and a project with a modified lockfile.

## Old npx caches

Cleared cached tools that npx had downloaded for one-off commands. We checked 26,021 files across 11 entries unchanged for over 60 days. We kept one recently modified entry and verified that the other cache keys were intact.

![Old npx caches, 11 entries, 1.53 GB measured](02-npx.png)

Requesting the same version may trigger a download. Node.js and npm stayed installed and both returned their version numbers after cleanup.

## Temporary test databases

Removed four databases and their temporary folders from completed large-file tests. Each database contained a 257 MiB block of zeros created by the test. We removed two test folders per pass after checking that they were no longer in use.

![Temporary test databases, 4 databases, 1.08 GB measured](03-test-db.png)

We kept the production databases and the latest test directory in each environment. Running the large-file test again can recreate the temporary data.

## APFS block sharing

Kept identical files at separate paths while letting APFS share their storage blocks. We checked 40 test browser files and one update archive. We verified SHA-256 hashes, paths, ownership, permissions, modification times and extended attributes.

![APFS block sharing, 41 files, 0.92 GB measured](04-apfs.png)

Each file remains independently editable. Changed blocks will take up additional space. The replacement files have new file IDs and status change times.

## Archived CI logs

Packed logs older than 90 days into two ZIP archives and tested a full restore. Allocated space fell from 323,186,688 B to 23,560,192 B. We extracted every file, compared SHA-256 hashes and restored permissions and modification times.

![Archived CI logs, 934 logs, 0.30 GB measured](05-logs.png)

Extract the file you need from the ZIP in its original diagnostics folder. Two logs with extra file attributes stayed in their original form.

## Isolated uv caches

Cleared Python package caches from two completed verification jobs. We checked the uv cache markers, looked for active use and inspected 12,317 files. We targeted each cache separately and verified both paths were gone.

![Isolated uv caches, 2 caches, 0.27 GB measured](06-uv.png)

The default uv cache and project sources stayed in place. Recreating an old test environment may require downloading packages again.

## What we verified

After cleanup the active CI runner, Android emulator and Orca were running. All 24 hourly backups remained. We compared Git status in all four CI workspaces. We did not rerun the full builds or measure how much space remained free after caches regenerated.

## Later live reading

This is the English app running on the same Mac after the measurement window. It shows **84.78 GB** free. The immediate post-cleanup reading was **86.03 GB**. Only the readings from the measurement window count toward the reported gain.

![English Disk Space start screen on the MacBook Air with 84.78 GB available and 82.9% used](07-app-live.png)
