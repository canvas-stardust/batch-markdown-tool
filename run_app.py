from pathlib import Path
import argparse
import sys


SOURCE_DIR = Path(__file__).resolve().parent / "src"
if str(SOURCE_DIR) not in sys.path:
    sys.path.insert(0, str(SOURCE_DIR))

from batchmd.app import main
from batchmd.cli import run_batch


if __name__ == "__main__":
    if "--batch" in sys.argv:
        parser = argparse.ArgumentParser(description="批量转 Markdown 工具验收入口")
        parser.add_argument("--batch", nargs="+", type=Path, required=True)
        parser.add_argument("-o", "--output", type=Path, required=True)
        arguments = parser.parse_args()
        code, _, _ = run_batch(arguments.batch, arguments.output)
        raise SystemExit(code)
    main()
