import tempfile
import unittest
from pathlib import Path

from batchmd.cli import run_batch


class BatchCliTests(unittest.TestCase):
    def test_batch_mode_converts_valid_files_and_reports_invalid_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            valid = root / "有效.txt"
            invalid = root / "空文件.txt"
            valid.write_text("第一版命令行验收", encoding="utf-8")
            invalid.touch()

            exit_code, result_root, results = run_batch([valid, invalid], root / "输出")

            self.assertEqual(exit_code, 1)
            self.assertTrue((result_root / "01_MD文档" / "有效.md").exists())
            self.assertEqual([result.status for result in results], ["成功", "失败"])
            self.assertTrue((result_root / "03_转换报告" / "转换结果.csv").exists())


if __name__ == "__main__":
    unittest.main()
