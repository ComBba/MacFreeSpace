# Disk Space screenshots

The [MacBook Air field report](macbook-air/README.md) contains measurements from a working Mac and a later live capture. The dashboard images and animation below use the bundled [sample report](../Desktop/example.json).

| Asset | View |
| --- | --- |
| [App icon](app-icon.png) | 512 × 512 icon |
| [Light dashboard](dashboard-light.png) | App caches and the cost of rebuilding them |
| [Dark dashboard](dashboard-dark.png) | Backup protection in dark mode |
| [Protected backups](protected-backups.png) | Backup protection in light mode |
| [Cleanup tools](cleanup-tools.png) | Move to Trash and permanent deletion |
| [Guided review](guided-review.gif) | App caches, CI data, downloads and backups |

## Regenerate the sample images

Run from the repository root on macOS with Xcode Command Line Tools installed.

```sh
APP="$(sh Desktop/build.sh)" && swift Showcase/generate.swift "$APP"
```

The script runs the app with `--english`, `--fixture` and `--render`. The GIF loops through four app views for 3.2 seconds each. The script replaces the generated sample images in this folder and removes its temporary files. It leaves the field report and live capture in `macbook-air/` untouched.
