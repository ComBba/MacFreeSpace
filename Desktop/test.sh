#!/bin/sh
set -eu
cd "$(dirname "$0")"
OUT=$(mktemp -d "${TMPDIR:-/tmp}/disk-space-checks.XXXXXX")
TARGET="$(uname -m)-apple-macosx14.0"
swiftc -target "$TARGET" -swift-version 5 -warnings-as-errors -typecheck Report.swift DashboardModel.swift Guidance.swift Inspector.swift BuildCopy.swift BuildReview.swift DuplicateReview.swift Dashboard.swift main.swift
swiftc -target "$TARGET" -swift-version 5 -warnings-as-errors -parse-as-library Report.swift ContractTests.swift -o "$OUT/contract"
"$OUT/contract" fixture.json
"$OUT/contract" fixture-archive.json
swiftc -target "$TARGET" -swift-version 5 -warnings-as-errors -parse-as-library Report.swift Guidance.swift GuidanceTests.swift -o "$OUT/guidance"
"$OUT/guidance"
swiftc -target "$TARGET" -swift-version 5 -warnings-as-errors -parse-as-library Report.swift DashboardModel.swift Inspector.swift DashboardTests.swift -o "$OUT/dashboard"
"$OUT/dashboard" --snapshot "$PWD/fixture.json" --english --developer
swiftc -target "$TARGET" -swift-version 5 -warnings-as-errors -parse-as-library BuildCopy.swift BuildCopyTests.swift -o "$OUT/build-copies"
"$OUT/build-copies"
swiftc -target "$TARGET" -swift-version 5 -warnings-as-errors -parse-as-library DuplicateReview.swift DuplicateReviewTests.swift -o "$OUT/download-copies"
"$OUT/download-copies"
APP=$(TMPDIR="$OUT" sh build.sh)
BIN="$APP/Contents/MacOS/DiskSpace"
if LC_ALL=C grep -aFq -e "$PWD/" -e "$HOME/" "$BIN"; then
    printf '%s\n' '실행 파일에 로컬 빌드 경로가 남았습니다.' >&2
    exit 1
fi
"$BIN" --render "$OUT/start.png"
"$BIN" --tools --width 940 --height 600 --render "$OUT/tools.png"
"$BIN" --fixture "$PWD/fixture.json" --render "$OUT/categories.png"
"$BIN" --fixture "$PWD/fixture-archive.json" --width 940 --height 600 --dark --english --developer --render "$OUT/compact.png"
"$BIN" --inspect "$PWD" --developer --render "$OUT/engine.png"
if "$BIN" --inspect "$PWD" --cancel-after 0 --render "$OUT/cancelled.png"; then
    printf '%s\n' '취소한 검사가 결과를 반환했습니다.' >&2
    exit 1
else
    test "$?" -eq 2
    test ! -e "$OUT/cancelled.png"
fi
printf '%s\n' "PASS: $OUT"
