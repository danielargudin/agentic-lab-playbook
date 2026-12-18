import os
import re
import subprocess
import sys
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
RECIPES = os.path.join(ROOT, "guides", "RECIPES.md")


def kv_line(context):
    out = subprocess.check_output(
        [sys.executable, os.path.join(ROOT, "tools", "vram_calc.py"), "--params", "8", "--quant", "q4_k_m",
         "--context", str(context), "--layers", "32", "--kv-heads", "8", "--head-dim", "128"]).decode("utf-8")
    return next(l for l in out.splitlines() if l.startswith("KV cache"))


class RecipesNumbersAreCurrent(unittest.TestCase):
    """The KV-cache lines printed in guides/RECIPES.md must be what the calculator prints today."""

    def setUp(self):
        with open(RECIPES, encoding="utf-8") as f:
            self.text = f.read()

    def test_printed_kv_cache_lines_match_the_tool(self):
        for ctx in (4096, 16384, 65536):
            self.assertIn(kv_line(ctx).rstrip(), self.text, "RECIPES.md is stale for context %d" % ctx)

    def test_every_posix_loop_has_a_powershell_twin(self):
        self.assertIn("foreach ($c in 4096, 16384, 65536)", self.text)
        self.assertIn("Select-String", self.text)
        self.assertIn("Get-Content -Raw myfile.txt | python tools/token_estimate.py -", self.text)

    def test_powershell_blocks_do_not_use_posix_only_syntax(self):
        for block in re.findall(r"```powershell\n(.*?)```", self.text, re.S):
            self.assertNotRegex(block, r"(?m)\\\s*$", "line continuation with a backslash")
            self.assertNotRegex(block, r"\bgrep\b|\bdone\b|<\s*\S+\.txt")


if __name__ == "__main__":
    unittest.main()
