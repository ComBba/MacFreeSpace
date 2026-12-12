<p align="center">
  <img src="Showcase/app-icon.png" width="88" alt="Disk Space app icon">
</p>

<h1 align="center">MacFreeSpace</h1>

<p align="center">
  <strong>See what uses your Mac’s storage and what you would lose by clearing it.</strong><br>
  Compare duplicate downloads, check which caches you’ll need again, and estimate how much an archive could save.
</p>

<p align="center">
  <a href="https://github.com/ComBba/MacFreeSpace/releases/tag/v0.1.0-preview.2">Download Preview 2</a> ·
  <a href="#get-started">Get started</a> ·
  <a href="#macbook-air-field-report">MacBook Air field report</a> ·
  <a href="#cleanup-tools">Cleanup tools</a> ·
  <a href="ko/README.md">Korean</a>
</p>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="Showcase/dashboard-dark.png">
  <img src="Showcase/dashboard-light.png" alt="Disk Space sample dashboard with storage by category, risk ratings and checks for the selected category" width="100%">
</picture>

**Disk Space** is the native macOS app in this repository. It runs locally on macOS 14 or later. The dashboard above uses sample data. The measurements below come from a working MacBook Air.

## MacBook Air field report

**Free space rose from 79.88 GB to 86.03 GB**, a net gain of **6.15 GB** on December 12, 2026. We kept the active CI runner, Android emulator and all 24 hourly backups.

We used Disk Space to inspect the Mac and separate local tools to perform the six steps. The [cleanup tools in this preview](#cleanup-tools) cover a smaller set of actions.

[![Field report showing free space before and after cleanup and the six measured changes](Showcase/macbook-air/00-overview.png)](Showcase/macbook-air/README.md)

Select a row to see the measurements and checks for that step.

| What changed | Scope | Measured | What to expect |
| --- | --- | ---: | --- |
| [Inactive CI dependencies](Showcase/macbook-air/01-ci.png) | 17 folders in 4 workspaces | 2.17 GB | The next build may need to reinstall packages. |
| [Old npx caches](Showcase/macbook-air/02-npx.png) | 11 entries unchanged for over 60 days | 1.53 GB | Running those tools again may trigger a download. |
| [Temporary test databases](Showcase/macbook-air/03-test-db.png) | 4 completed large-file tests | 1.08 GB | Production databases and the most recent test folders stayed in place. |
| [APFS block sharing](Showcase/macbook-air/04-apfs.png) | 41 files | 0.92 GB | Both paths remain editable. Modified blocks use extra space. |
| [Archived CI logs](Showcase/macbook-air/05-logs.png) | 934 logs in 2 ZIP files | 0.30 GB | Extract logs to read them. We restored and verified every file. |
| [Isolated uv caches](Showcase/macbook-air/06-uv.png) | 2 completed jobs | 0.27 GB | The default Python package cache stayed in place. |

**Why do the rows add up to 6.27 GB?** For logs we measured the drop in allocated bytes. For the other five steps we measured the change in free space during each step. Other apps kept writing to disk between readings. The net gain uses the first and last readings on the same volume, a difference of **6,152,003,584 bytes**. Your results will depend on your files.

[All six steps and verification](Showcase/macbook-air/README.md) · [Seven-page PDF](Showcase/macbook-air/DiskSpace-report.pdf) · [Later live app capture](Showcase/macbook-air/07-app-live.png)

## Get started

1. Download the [Apple Silicon ZIP and checksum](https://github.com/ComBba/MacFreeSpace/releases/tag/v0.1.0-preview.2). Unzip it and open `DiskSpace.app`.
2. Choose **Explore a sample** to try the dashboard without reading your files. Preview 2 starts in English. The language selector is in the top toolbar under Settings.
3. For a live scan, install [Python 3.14 for macOS](https://www.python.org/downloads/macos/). The app looks for `/Library/Frameworks/Python.framework/Versions/3.14/bin/python3`.

The preview has a local ad hoc signature and has not been notarized by Apple. If macOS blocks it, keep your security settings in place and build from source.

<details>
<summary>Build from source with Xcode Command Line Tools</summary>

```sh
git clone https://github.com/ComBba/MacFreeSpace.git
cd MacFreeSpace
APP="$(sh Desktop/build.sh)" && open "$APP"
```

The build script creates a temporary app for your Mac’s CPU architecture. See the [macOS guide](Desktop/README.md) for tests and launch options.

</details>

## Read your disk

1. **Inspect internal disk** groups files by purpose. It skips personal folders such as Documents, Downloads, Music and Photos. Open **Partial scan** to see what was excluded.
2. Select a category to see what it contains, what could change and what to check first. The top figure covers the whole volume. The bars show verified storage within the scan. A large bar alone cannot tell you how much space you can recover.
3. Choose **Save for review** if you need time to decide. The **Saved** filter keeps your choices until the next scan. Scanning and saving leave files in place.

![Sample review of app caches, CI data, downloads and protected backups](Showcase/guided-review.gif)

[View a still frame](Showcase/protected-backups.png) · [View in dark mode](Showcase/dashboard-dark.png)

## Cleanup tools

Open **Cleanup tools** from the toolbar during a live inspection. From a sample or a saved report, choose Home first.

| Item | Available action | Recovery and trade-offs |
| --- | --- | --- |
| Duplicate downloads | Choose the file to keep and the copy to move. Confirm one matching copy at a time. | Use **Put Back** in Finder’s Trash. The app never empties Trash. Immediate recovery is **0 B**. |
| Disk Space test builds | Permanently remove one older, identical test executable after review. | This bypasses Trash. Copy the retained executable back or rebuild it. Both copies are temporary. |
| Old logs, documents and source files | Test compression and decompression in memory on a selected local folder. | Originals stay in place. Estimated savings do not count as free space. |
| CI data, caches, Git workspaces, Docker and backups | Inspect usage and review risks. | Check active jobs, rebuild costs and restore needs. The app leaves these files in place. |

![Cleanup tools distinguish a reversible move to Trash from permanent test build removal](Showcase/cleanup-tools.png)

Download cleanup supports regular files up to **512 MiB** directly inside Downloads with these extensions: `txt`, `md`, `log`, `csv`, `json`, `pdf`, `png`, `jpg`, `jpeg`, `zip`. The scan reports group totals. You select both files yourself. Keep files that other apps reference or sync.

## Inspect from Terminal

```sh
python3 -B report.py "$HOME/Downloads" --duplicates
python3 -B report.py . --developer
python3 -B report.py "$HOME/Downloads" --archive documents
```

These commands print JSON. Duplicate and archive checks read file contents, so use local folders that are not synced. Open a saved report in the app or use `--compare` to check the same folder again.

[Developer tools](DEVELOPERS.md) · [Archive and restore tests](BUNDLE.md) · [Safety rules](SAFETY.md) · [Implementation status](DEVELOPMENT.md) · [Roadmap](PLAN.md) · [Screenshot guide](Showcase/README.md)
