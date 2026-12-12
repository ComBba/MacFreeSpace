# Self-contained archives for testing

This module uses only the Python 3.14 standard library. It processes explicitly named regular files in a test directory owned by the current user with mode 0700. Do not run it on real user data. It has no API for deleting or replacing source files, and reclaimed space is always 0. Both the total logical source size and the archive are limited to 1,000,000,000 bytes, with at most 1,000 files.

It uses ZIP_ZSTANDARD at compression level 3. Before creation, it budgets twice the logical source size plus 32 MiB for the archive limit, verification restore and reserve. It stops if that budget exceeds 1 GB. It also requires available space of three times the logical source size plus 32 MiB.

```sh
python3 -B bundle.py create --fixture-only /private/test/source /private/test/output.bundle a.txt nested/b.txt
python3 -B bundle.py verify /private/test/output.bundle
python3 -B bundle.py restore /private/test/output.bundle /private/test/new-restored
```

The source root, output parent and restore parent must be directories owned by the current user with mode 0700. Links in ancestors and internal paths are not followed. Existing archive and restore destinations are rejected. After closing the temporary ZIP, `create` runs verification and an isolated restore in a separate Python process. Only an archive that passes these checks receives its final name. Duplicate content is stored once using SHA-256 content addresses. Verification checks the JSON manifest's own SHA-256, all content, paths and sizes. These checks detect accidental corruption. They do not authenticate an archive against an attacker who can rebuild both its manifest and hashes.

Immediately after restoration, file modes, nanosecond modification times, and extended attribute names and values are compared with the actual restored files. Extended attributes are stored as base64 in the manifest and restored, including macOS's automatic `com.apple.provenance` attribute. An individual attribute over 64 KiB, a per-file attribute manifest over 100 KB, or a preservation or lookup failure blocks the operation. Nonempty ACLs are rejected because their preservation is unsupported. On macOS, ACLs are queried through system APIs using `ctypes`. On Linux, the relevant extended attributes are checked. Hard links, file flags, special permission bits and source files on another volume are excluded. Directories serve as path containers. Source directory metadata is not preserved. Ownership, access time and birth time are outside the restoration contract.

The available-space check conservatively requires three times the logical source size plus a 32 MiB reserve. ENOSPC, other failures and interruption leave the sources untouched. Temporary outputs from `create` are cleaned up. An interrupted `restore` leaves a partial restore directory for inspection. Automatic recovery of temporary files after SIGKILL or power loss, malicious concurrent changes by the same account, cloud synchronization detection, and eligibility decisions for real data are unsupported. An archive on the same volume is not an independent backup.

Reported measurements are logical source bytes, logical and allocated archive bytes (`st_blocks × 512`), and allocated bytes of the test restore files. They do not measure free space reclaimed across the filesystem or APFS private blocks released. Tests use synthetic data only.
