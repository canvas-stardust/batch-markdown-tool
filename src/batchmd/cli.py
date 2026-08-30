from __future__ import annotations

from pathlib import Path
from typing import Sequence

from .core import (
    BatchConverter,
    ConversionResult,
    timestamped_result_folder,
    write_conversion_report,
)


def run_batch(
    sources: Sequence[Path],
    output_parent: Path,
) -> tuple[int, Path, list[ConversionResult]]:
    result_root = timestamped_result_folder(Path(output_parent))
    converter = BatchConverter()
    existing_names: set[str] = set()
    results = [
        converter.convert_one(Path(source), result_root, existing_names)
        for source in sources
    ]
    write_conversion_report(result_root, results)
    exit_code = 1 if any(result.status == "失败" for result in results) else 0
    return exit_code, result_root, results
