import io
import os
import sys
import unittest
from contextlib import redirect_stdout, redirect_stderr

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))
import vram_calc as v  # noqa: E402


class VramCalcTests(unittest.TestCase):
    def test_weights_fp16_8b(self):
        # 8e9 params * 16 bits / 8 = 16e9 bytes = 16 GB
        self.assertAlmostEqual(v.weights_gb(8, 16), 16.0)

    def test_weights_fp8_70b(self):
        # 70 * 8 / 8 = 70 GB
        self.assertAlmostEqual(v.weights_gb(70, 8), 70.0)

    def test_weights_q4_k_m_70b(self):
        # 70 * 4.8944 / 8 = 42.826 GB
        self.assertAlmostEqual(v.weights_gb(70, v.QUANT_BITS["q4_k_m"]), 42.826, places=3)

    def test_kv_bytes_per_token(self):
        # 2 * 32 layers * 8 kv heads * 128 dim * 2 B = 131,072 B/token
        # * 8192 tokens = 1,073,741,824 B = 1.073741824 GB = exactly 1 GiB
        gb = v.kv_cache_gb(32, 8, 128, 2, 8192, 1)
        self.assertAlmostEqual(gb, 1.073741824, places=9)
        self.assertAlmostEqual(gb * 1e9 / v.GIB, 1.0, places=9)

    def test_kv_scales_with_batch_and_dtype(self):
        base = v.kv_cache_gb(32, 8, 128, 2, 8192, 1)
        self.assertAlmostEqual(v.kv_cache_gb(32, 8, 128, 2, 8192, 4), 4 * base)
        # fp8 KV (1 byte) is exactly half of f16 (2 bytes)
        self.assertAlmostEqual(v.kv_cache_gb(32, 8, 128, 1, 8192, 1), base / 2)

    def test_estimate_total_and_per_gpu(self):
        # weights 16 GB + KV 1.073741824 GB = 17.073741824; * 1.0 overhead
        r = v.estimate(8, 16, 8192, 32, 8, 128, 2, 1, 1, 1.0)
        self.assertAlmostEqual(r["total_gb"], 17.073741824, places=9)
        # 2 GPUs, overhead 1.1: 17.073741824 * 1.1 / 2 = 9.3905581...
        r2 = v.estimate(8, 16, 8192, 32, 8, 128, 2, 1, 2, 1.1)
        self.assertAlmostEqual(r2["per_gpu_gb"], 17.073741824 * 1.1 / 2, places=9)

    def test_no_context_means_no_kv(self):
        r = v.estimate(7, 4.0, overhead=1.0)  # 7*4/8 = 3.5 GB
        self.assertAlmostEqual(r["total_gb"], 3.5)
        self.assertEqual(r["kv_gb"], 0.0)

    def test_verdict_bands(self):
        self.assertTrue(v.verdict(7.9, 10).startswith("FITS COMFORTABLY"))   # 79%
        self.assertTrue(v.verdict(9.0, 10).startswith("TIGHT"))              # 90%
        self.assertTrue(v.verdict(10.0, 10).startswith("TIGHT"))             # exactly 100%
        self.assertIn("DOES NOT FIT", v.verdict(12.5, 10))                   # short by 2.5
        self.assertIn("short by 2.5 GB", v.verdict(12.5, 10))
        self.assertIn("DOES NOT FIT (100% of VRAM, short by less than 0.1 GB)", v.verdict(10.01, 10))
        self.assertIn("short by 0.1 GB", v.verdict(10.06, 10))

    def test_quant_map_is_ordered(self):
        q = v.QUANT_BITS
        self.assertLess(q["q3_k_m"], q["q4_k_m"])
        self.assertLess(q["q4_k_m"], q["q5_k_m"])
        self.assertLess(q["q5_k_m"], q["q8_0"])
        self.assertLess(q["q8_0"], q["fp16"])

    def test_cli_runs_and_reports(self):
        out = io.StringIO()
        with redirect_stdout(out):
            rc = v.main(["--params", "8", "--bits", "16", "--overhead", "1.0", "--vram", "24"])
        self.assertEqual(rc, 0)
        self.assertIn("16.00 GB", out.getvalue())          # weights
        self.assertIn("FITS COMFORTABLY", out.getvalue())  # 16/24 = 67%

    def test_cli_rejects_context_without_shape(self):
        err = io.StringIO()
        with redirect_stderr(err):
            rc = v.main(["--params", "8", "--bits", "16", "--context", "4096"])
        self.assertEqual(rc, 2)

    def test_cli_unknown_quant(self):
        err = io.StringIO()
        with redirect_stderr(err):
            rc = v.main(["--params", "8", "--quant", "q9_zz"])
        self.assertEqual(rc, 2)


if __name__ == "__main__":
    unittest.main()
