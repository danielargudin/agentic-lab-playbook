"""The CI workflow stays least-privilege and pinned. Stdlib only: text checks always run, and a
structural check runs as well when PyYAML happens to be installed (it is not required)."""
import glob
import os
import re
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
WORKFLOWS = sorted(glob.glob(os.path.join(ROOT, ".github", "workflows", "*.yml")))


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


class WorkflowHardening(unittest.TestCase):
    def test_there_is_a_workflow(self):
        self.assertTrue(WORKFLOWS)

    def test_every_action_is_pinned_to_a_full_commit_sha(self):
        for path in WORKFLOWS:
            for m in re.finditer(r"(?m)^\s*-?\s*uses:\s*(\S+)", read(path)):
                self.assertRegex(m.group(1), r"^[\w.-]+/[\w./-]+@[0-9a-f]{40}$", "%s: %s" % (path, m.group(1)))

    def test_token_is_read_only_and_no_secrets(self):
        for path in WORKFLOWS:
            body = read(path)
            self.assertRegex(body, r"(?m)^permissions:\s*\n\s+contents: read\s*$", path)
            self.assertNotRegex(body, r"(?m)^\s+(?:contents|actions|packages|id-token|pull-requests): write", path)
            self.assertNotIn("secrets.", body, path)
            self.assertNotRegex(body, r"pull_request_target", path)

    def test_checkout_does_not_keep_credentials_and_jobs_have_timeouts(self):
        for path in WORKFLOWS:
            body = read(path)
            self.assertIn("persist-credentials: false", body, path)
            self.assertIn("timeout-minutes:", body, path)

    def test_parses_as_yaml_when_pyyaml_is_available(self):
        try:
            import yaml
        except ImportError:
            self.skipTest("PyYAML not installed; text checks above still ran")
        for path in WORKFLOWS:
            doc = yaml.safe_load(read(path))
            self.assertIn("jobs", doc, path)
            self.assertTrue(True in doc or "on" in doc, path)  # YAML 1.1 reads the key 'on' as True
            self.assertEqual(doc["permissions"], {"contents": "read"}, path)


if __name__ == "__main__":
    unittest.main()
