import hashlib
import json
import os
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from scripts import verify_signed_windows_artifact as signing  # noqa: E402


class SignedArtifactDownloadTests(unittest.TestCase):
    def test_id_based_downloads_extract_directly_into_verified_paths(self):
        downloads = (
            (".github/workflows/windows-signing.yml", "Download the exact signed artifact",
             "needs.sign.outputs.signed-artifact-id", "signed-artifact"),
            (".github/workflows/build.yml", "Download central signed Windows artifact",
             "needs.sign-windows.outputs.signed-artifact-id", "artifacts/windows-signed"),
        )
        for workflow, name, artifact_id, path in downloads:
            with self.subTest(workflow=workflow):
                contents = (REPO_ROOT / workflow).read_text(encoding="utf-8")
                step = re.search(
                    rf"(?m)^      - name: {re.escape(name)}\n"
                    r"((?:        .*\n|\n)*)",
                    contents,
                )
                self.assertIsNotNone(step, f"Missing download step in {workflow}")
                self.assertIn(f"artifact-ids: ${{{{ {artifact_id} }}}}", step.group(1))
                self.assertIn(f"path: {path}\n", step.group(1))
                self.assertIn("merge-multiple: true\n", step.group(1))


def make_pe(marker):
    data = bytearray(128)
    data[:2] = b"MZ"
    data[60:64] = (64).to_bytes(4, "little")
    data[64:68] = b"PE\0\0"
    data[68:70] = (0x8664).to_bytes(2, "little")
    data[88:90] = (0x20B).to_bytes(2, "little")
    data[90:90 + len(marker)] = marker
    return bytes(data)


class VerifySignedWindowsArtifactTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name) / "artifact"
        (self.root / "original").mkdir(parents=True)
        (self.root / "signed").mkdir()
        self.original = make_pe(b"unsigned")
        self.signed = make_pe(b"signed")
        (self.root / "original/shadow-cli.exe").write_bytes(self.original)
        (self.root / "signed/shadow-cli.exe").write_bytes(self.signed)
        self.run_id = "12345"
        self.attempt = "2"
        self.commit = "a" * 40
        self.unsigned_artifact_id = "67890"
        self.unsigned_digest = "1" * 64
        self.signed_artifact_id = "98765"
        self.signed_digest = "2" * 64
        self.expected = {
            "run_id": self.run_id,
            "run_attempt": self.attempt,
            "head_sha": self.commit,
            "artifact_id": self.signed_artifact_id,
            "artifact_digest": f"sha256:{self.signed_digest}",
            "unsigned_artifact_id": self.unsigned_artifact_id,
            "unsigned_artifact_digest": f"sha256:{self.unsigned_digest}",
        }
        self.evidence = {
            "schema_version": 1,
            "source": {
                "repository": signing.REPOSITORY,
                "repository_id": signing.REPOSITORY_ID,
                "owner_id": signing.OWNER_ID,
                "workflow_ref": signing.CALLER_WORKFLOW,
                "service_workflow_ref": (
                    "miyako/4d-windows-signing/.github/workflows/sign-windows.yml@"
                    "64b109de5473650452815bffe045dc2006abfaf4"
                ),
                "ref": "refs/heads/main",
                "event": "workflow_dispatch",
                "commit": self.commit,
                "run_id": self.run_id,
                "run_attempt": self.attempt,
                "artifact_id": self.unsigned_artifact_id,
                "artifact_sha256": f"sha256:{self.unsigned_digest}",
                "policy_ref": signing.CENTRAL_POLICY,
                "policy_sha": "b" * 40,
            },
            "files": [
                {
                    "path": "shadow-cli.exe",
                    "original_sha256": hashlib.sha256(self.original).hexdigest(),
                    "signed_sha256": hashlib.sha256(self.signed).hexdigest(),
                    "signature": {
                        "valid": True,
                        "timestamped": True,
                        "subject": signing.PUBLISHER_SUBJECT,
                        "profile_eku": signing.PROFILE_EKU,
                        "signer_root_sha256": signing.SIGNER_ROOT_SHA256,
                        "timestamp_root_sha256": signing.TIMESTAMP_ROOT_SHA256,
                    },
                }
            ],
        }
        (self.root / "evidence.json").write_text(json.dumps(self.evidence), encoding="utf-8")

    def tearDown(self):
        self.temp.cleanup()

    def test_accepts_exact_central_evidence_and_file_layout(self):
        result = signing._verify_artifact_files(self.root, self.expected)
        self.assertEqual(result["files"][0]["signed_sha256"], hashlib.sha256(self.signed).hexdigest())

    def test_rejects_unexpected_artifact_files(self):
        (self.root / "unexpected.txt").write_text("unexpected", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "unexpected file layout"):
            signing._verify_artifact_files(self.root, self.expected)

    def test_rejects_malformed_evidence_structure(self):
        malformed = {"schema_version": 1, "source": [], "files": []}
        (self.root / "evidence.json").write_text(json.dumps(malformed), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "source metadata is malformed"):
            signing._verify_artifact_files(self.root, self.expected)

    def test_rejects_unsigned_bytes_disguised_as_signed(self):
        (self.root / "signed/shadow-cli.exe").write_bytes(self.original)
        self.evidence["files"][0]["signed_sha256"] = hashlib.sha256(self.original).hexdigest()
        (self.root / "evidence.json").write_text(json.dumps(self.evidence), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "failed verification"):
            signing._verify_artifact_files(self.root, self.expected)

    def test_rejects_non_x64_pe(self):
        non_x64 = bytearray(self.signed)
        non_x64[68:70] = (0x14C).to_bytes(2, "little")
        (self.root / "signed/shadow-cli.exe").write_bytes(non_x64)
        self.evidence["files"][0]["signed_sha256"] = hashlib.sha256(non_x64).hexdigest()
        (self.root / "evidence.json").write_text(json.dumps(self.evidence), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "failed verification"):
            signing._verify_artifact_files(self.root, self.expected)

    def test_rejects_wrong_publisher_evidence(self):
        self.evidence["files"][0]["signature"]["subject"] = "CN=Unexpected Publisher"
        (self.root / "evidence.json").write_text(json.dumps(self.evidence), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "failed verification"):
            signing._verify_artifact_files(self.root, self.expected)

    def test_rejects_wrong_unsigned_artifact_digest(self):
        self.evidence["source"]["artifact_sha256"] = "f" * 64
        (self.root / "evidence.json").write_text(json.dumps(self.evidence), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "caller, run, policy or unsigned artifact"):
            signing._verify_artifact_files(self.root, self.expected)

    def test_rejects_wrong_reusable_workflow_sha(self):
        self.evidence["source"]["service_workflow_ref"] = (
            "miyako/4d-windows-signing/.github/workflows/sign-windows.yml@"
            "845f6be0e752fafe56e6e869b361bfc028e52ace"
        )
        (self.root / "evidence.json").write_text(json.dumps(self.evidence), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "caller, run, policy or unsigned artifact"):
            signing._verify_artifact_files(self.root, self.expected)

    def test_rejects_wrong_run_metadata(self):
        run = {
            "id": int(self.run_id),
            "run_attempt": int(self.attempt),
            "event": "workflow_dispatch",
            "path": ".github/workflows/build.yml",
            "head_branch": "main",
            "head_sha": self.commit,
            "repository": {"id": int(signing.REPOSITORY_ID)},
        }
        signing._verify_run(run, self.expected)
        run["path"] = ".github/workflows/windows-signing.yml"
        with self.assertRaisesRegex(ValueError, "expected manual main"):
            signing._verify_run(run, self.expected)

    def test_rejects_wrong_signed_artifact_digest(self):
        artifact = {
            "id": int(self.signed_artifact_id),
            "expired": False,
            "name": f"windows-signed-{self.run_id}-{self.attempt}",
            "digest": f"sha256:{self.signed_digest}",
            "workflow_run": {
                "id": int(self.run_id),
                "head_sha": self.commit,
                "repository_id": int(signing.REPOSITORY_ID),
            },
        }
        signing._verify_artifact_metadata(artifact, self.expected)
        artifact["digest"] = "sha256:" + "f" * 64
        with self.assertRaisesRegex(ValueError, "metadata"):
            signing._verify_artifact_metadata(artifact, self.expected)

    def test_main_fails_closed_when_github_api_lookup_fails(self):
        env = {
            "GITHUB_RUN_ID": self.run_id,
            "GITHUB_RUN_ATTEMPT": self.attempt,
            "GITHUB_SHA": self.commit,
            "SIGNED_ARTIFACT_ID": self.signed_artifact_id,
            "SIGNED_ARTIFACT_DIGEST": f"sha256:{self.signed_digest}",
            "UNSIGNED_ARTIFACT_ID": self.unsigned_artifact_id,
            "UNSIGNED_ARTIFACT_DIGEST": f"sha256:{self.unsigned_digest}",
            "GITHUB_REPOSITORY": signing.REPOSITORY,
            "GITHUB_WORKFLOW_REF": signing.CALLER_WORKFLOW,
            "GH_TOKEN": "test-token",
            "GITHUB_API_URL": "https://api.github.com",
        }
        with patch.dict(os.environ, env, clear=False), patch.object(
            signing, "_get_json", side_effect=OSError("API unavailable")
        ), patch.object(sys, "argv", ["verify_signed_windows_artifact.py", str(self.root)]):
            self.assertEqual(signing.main(), 1)

    def test_main_verifies_run_artifact_and_signed_files(self):
        env = {
            "GITHUB_RUN_ID": self.run_id,
            "GITHUB_RUN_ATTEMPT": self.attempt,
            "GITHUB_SHA": self.commit,
            "SIGNED_ARTIFACT_ID": self.signed_artifact_id,
            "SIGNED_ARTIFACT_DIGEST": f"sha256:{self.signed_digest}",
            "UNSIGNED_ARTIFACT_ID": self.unsigned_artifact_id,
            "UNSIGNED_ARTIFACT_DIGEST": f"sha256:{self.unsigned_digest}",
            "GITHUB_REPOSITORY": signing.REPOSITORY,
            "GITHUB_WORKFLOW_REF": signing.CALLER_WORKFLOW,
            "GH_TOKEN": "test-token",
            "GITHUB_API_URL": "https://api.github.com",
        }
        run = {
            "id": int(self.run_id),
            "run_attempt": int(self.attempt),
            "event": "workflow_dispatch",
            "path": ".github/workflows/build.yml",
            "head_branch": "main",
            "head_sha": self.commit,
            "repository": {"id": int(signing.REPOSITORY_ID)},
        }
        artifact = {
            "id": int(self.signed_artifact_id),
            "expired": False,
            "name": f"windows-signed-{self.run_id}-{self.attempt}",
            "digest": f"sha256:{self.signed_digest}",
            "workflow_run": {
                "id": int(self.run_id),
                "head_sha": self.commit,
                "repository_id": int(signing.REPOSITORY_ID),
            },
        }
        with patch.dict(os.environ, env, clear=False), patch.object(
            signing, "_get_json", side_effect=[run, artifact]
        ), patch.object(sys, "argv", ["verify_signed_windows_artifact.py", str(self.root)]):
            self.assertEqual(signing.main(), 0)


if __name__ == "__main__":
    unittest.main()
