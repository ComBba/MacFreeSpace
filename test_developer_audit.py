import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import developer_audit as audit


class DeveloperAuditTests(unittest.TestCase):
    def test_private_backup_folders_are_protected_for_every_owner(self) -> None:
        for name in (".team-backups", "project-BACKUPS", "Backups"):
            self.assertTrue(audit._protected(Path(name) / "runner"))

    def test_aggregate_privacy_and_protection(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            for name in (".codex", ".android", ".docker", "CloudStorage", "orca", "runner"):
                (root / name).mkdir()
            (root / ".codex" / "secret-conversation").write_text("PRIVATE")
            (root / "runner" / ".runner").write_text("PRIVATE")
            report = audit.inspect_environment(root)
            serialized = json.dumps(report)
            self.assertNotIn(str(root), serialized)
            self.assertNotIn("PRIVATE", serialized)
            self.assertEqual(report["protected_tool_directories"], 4)
            self.assertEqual(report["reclaimable_bytes"], 0)
            self.assertFalse(report["complete"])
            self.assertEqual(report["decision"], "hold")

    def test_external_gitdir_and_commondir_not_read(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            (root / ".git").write_text("gitdir: /outside/private")
            self.assertIn("metadata_outside_scope", json.dumps(audit.inspect_environment(root)))
            (root / ".git").unlink()
            (root / ".git").mkdir()
            os.mkfifo(root / ".git" / "commondir")
            with patch.object(audit, "_read_metadata") as read:
                report = audit.inspect_environment(root)
            read.assert_not_called()
            self.assertIn("metadata_outside_scope", json.dumps(report))

    def test_symlinks_not_followed(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            (root / "loop").symlink_to(root, target_is_directory=True)
            result = audit.inspect_environment(root)
            self.assertEqual(result["directories_observed"], 1)
            self.assertEqual(result["excluded"], 1)

    def test_fifo_head_and_git_marker_are_nonblocking(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            os.mkfifo(root / ".git")
            self.assertIn("metadata_outside_scope", json.dumps(audit.inspect_environment(root)))
            (root / ".git").unlink()
            (root / ".git").mkdir()
            os.mkfifo(root / ".git" / "HEAD")
            os.mkfifo(root / ".git" / "config")
            self.assertIn('"head": "unknown"', json.dumps(audit.inspect_environment(root)))

    def test_untrusted_config_never_executes(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            metadata = root / ".git"
            metadata.mkdir()
            (metadata / "HEAD").write_text("ref: refs/heads/private\n")
            (metadata / "config").write_text('[filter "evil"]\nclean = touch MARKER\n[include]\npath=/private\n')
            (root / ".gitattributes").write_text("* filter=evil\n")
            before = {p.relative_to(root): p.read_bytes() for p in root.rglob("*") if p.is_file()}
            with patch("subprocess.run", side_effect=AssertionError("external command")), patch("subprocess.Popen", side_effect=AssertionError("external command")):
                result = audit.inspect_environment(root)
            after = {p.relative_to(root): p.read_bytes() for p in root.rglob("*") if p.is_file()}
            self.assertEqual(before, after)
            self.assertIn('"head": "attached"', json.dumps(result))
            self.assertIn('"changed_entries": null', json.dumps(result))
            self.assertNotIn("private", json.dumps(result))

    def test_protected_ancestor_cannot_be_selected(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve() / "CloudStorage" / "nested"
            root.mkdir(parents=True)
            with patch.object(audit.os, "scandir", side_effect=AssertionError("protected scan")):
                result = audit.inspect_environment(root)
            self.assertEqual(result["directories_observed"], 0)
            self.assertEqual(result["protected_tool_directories"], 1)

    def test_metadata_parent_symlink_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            (root / "real").mkdir()
            (root / "real" / "HEAD").write_text("ref: refs/heads/main")
            (root / "redirect").symlink_to(root / "real")
            self.assertIsNone(audit._read_metadata(root / "redirect" / "HEAD", root, root.stat().st_dev))

    def test_offline_metadata_not_opened(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            device = root.stat().st_dev
            with patch.object(audit, "_local_path", return_value=False), patch.object(audit.os, "open", side_effect=AssertionError("offline hydration")):
                self.assertIsNone(audit._read_metadata(root / "HEAD", root, device))

    def test_truncation_and_denial_hold(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            (root / "child").mkdir()
            with patch.object(audit, "MAX_DIRECTORIES", 1):
                self.assertTrue(audit.inspect_environment(root)["truncated"])
            with patch.object(audit.os, "scandir", side_effect=PermissionError):
                result = audit.inspect_environment(root)
            self.assertEqual(result["failures"], 1)
            self.assertEqual(result["decision"], "hold")


if __name__ == "__main__":
    unittest.main()
