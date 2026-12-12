#!/bin/sh
set -eu
SOURCE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
OUTPUT=$(mktemp -d "${TMPDIR:-/tmp}/disk-space-desktop.XXXXXX")
mkdir -p "$OUTPUT/DiskSpace.app/Contents/MacOS"
mkdir -p "$OUTPUT/DiskSpace.app/Contents/Resources"
swift "$SOURCE/Icon.swift" "$OUTPUT/DiskSpace.iconset" >/dev/null
/usr/bin/iconutil -c icns "$OUTPUT/DiskSpace.iconset" -o "$OUTPUT/DiskSpace.app/Contents/Resources/DiskSpace.icns"
cp "$SOURCE/example.json" "$OUTPUT/DiskSpace.app/Contents/Resources/example.json"
for MODULE in report.py disk_audit.py policy.py duplicates.py developer_audit.py archive_review.py preview.py; do
    cp "$SOURCE/../$MODULE" "$OUTPUT/DiskSpace.app/Contents/Resources/$MODULE"
done
(cd "$SOURCE" && swiftc -target "$(uname -m)-apple-macosx14.0" -swift-version 5 -file-prefix-map "$SOURCE"=Desktop -framework SwiftUI -framework AppKit "Report.swift" "DashboardModel.swift" "Guidance.swift" "Inspector.swift" "BuildCopy.swift" "BuildReview.swift" "DuplicateReview.swift" "Dashboard.swift" "main.swift" -o "$OUTPUT/DiskSpace.app/Contents/MacOS/DiskSpace")
cat > "$OUTPUT/DiskSpace.app/Contents/Info.plist" <<'PLIST'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>CFBundleExecutable</key><string>DiskSpace</string>
<key>CFBundleIdentifier</key><string>local.diskspace.preview</string>
<key>CFBundleIconFile</key><string>DiskSpace.icns</string>
<key>CFBundleVersion</key><string>2</string>
<key>CFBundleShortVersionString</key><string>0.1.0</string>
<key>CFBundleName</key><string>Disk Space Preview</string>
<key>LSMinimumSystemVersion</key><string>14.0</string>
<key>CFBundlePackageType</key><string>APPL</string>
<key>NSHighResolutionCapable</key><true/>
</dict></plist>
PLIST
/usr/bin/codesign --force --sign - --timestamp=none "$OUTPUT/DiskSpace.app"
/usr/bin/codesign --verify --strict "$OUTPUT/DiskSpace.app"
printf '%s\n' "$OUTPUT/DiskSpace.app"
