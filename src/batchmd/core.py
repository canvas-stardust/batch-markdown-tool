from __future__ import annotations

import csv
import hashlib
import os
import re
import shutil
import tempfile
import zipfile
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Iterable, Sequence


APP_VERSION = "1.0.0-preview"

SUPPORTED_EXTENSIONS = {
    ".docx": "Word",
    ".pdf": "PDF",
    ".pptx": "PowerPoint",
    ".xlsx": "Excel",
    ".xls": "Excel",
    ".html": "网页/文本",
    ".htm": "网页/文本",
    ".csv": "网页/文本",
    ".json": "网页/文本",
    ".xml": "网页/文本",
    ".txt": "网页/文本",
    ".epub": "其他",
    ".msg": "其他",
    ".ipynb": "其他",
}

OFFICE_EXPECTED_PATHS = {
    ".docx": "word/document.xml",
    ".pptx": "ppt/presentation.xml",
    ".xlsx": "xl/workbook.xml",
}

INVALID_FILENAME_CHARS = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
WINDOWS_RESERVED_NAMES = {
    "CON",
    "PRN",
    "AUX",
    "NUL",
    *(f"COM{i}" for i in range(1, 10)),
    *(f"LPT{i}" for i in range(1, 10)),
}


class PreflightLevel(str, Enum):
    OK = "ok"
    WARNING = "warning"
    ERROR = "error"


@dataclass(frozen=True)
class PreflightResult:
    path: Path
    level: PreflightLevel
    code: str
    message: str
    suggestion: str = ""

    @property
    def can_convert(self) -> bool:
        return self.level != PreflightLevel.ERROR


@dataclass(frozen=True)
class AssetRecord:
    kind: str
    original_name: str
    relative_path: str
    size: int


@dataclass
class ConversionResult:
    source: Path
    status: str
    code: str
    message: str
    markdown_path: Path | None = None
    attachment_count: int = 0


def sanitize_filename(value: str, fallback: str = "未命名") -> str:
    cleaned = INVALID_FILENAME_CHARS.sub("", value).strip(" .")
    cleaned = re.sub(r"\s+", " ", cleaned)
    if not cleaned:
        cleaned = fallback
    if cleaned.upper() in WINDOWS_RESERVED_NAMES:
        cleaned = f"{cleaned}_文件"
    return cleaned[:120].rstrip(" .") or fallback


def unique_markdown_name(stem: str, existing_names: Iterable[str]) -> str:
    safe_stem = sanitize_filename(stem)
    existing = {name.casefold() for name in existing_names}
    candidate = f"{safe_stem}.md"
    if candidate.casefold() not in existing:
        return candidate
    index = 2
    while True:
        candidate = f"{safe_stem}_{index}.md"
        if candidate.casefold() not in existing:
            return candidate
        index += 1


def collect_files(inputs: Iterable[Path], extensions: set[str], recursive: bool = False) -> list[Path]:
    normalized_extensions = {extension.lower() for extension in extensions}
    found: dict[str, Path] = {}
    for item in inputs:
        path = Path(item)
        if path.is_file():
            candidates = [path]
        elif path.is_dir():
            candidates = path.rglob("*") if recursive else path.glob("*")
        else:
            continue
        for candidate in candidates:
            if not candidate.is_file() or candidate.name.startswith("~$"):
                continue
            if candidate.suffix.lower() not in normalized_extensions:
                continue
            key = str(candidate.resolve()).casefold()
            found.setdefault(key, candidate.resolve())
    return sorted(found.values(), key=lambda value: (value.name.casefold(), str(value).casefold()))


def _read_prefix(path: Path, length: int = 16) -> bytes:
    with path.open("rb") as handle:
        return handle.read(length)


def inspect_file(path: Path) -> PreflightResult:
    path = Path(path)
    if not path.exists():
        return PreflightResult(path, PreflightLevel.ERROR, "E_MISSING", "文件不存在或已被移动。", "请重新选择文件。")
    if not path.is_file():
        return PreflightResult(path, PreflightLevel.ERROR, "E_NOT_FILE", "所选项目不是文件。", "请选择具体文件。")
    if path.name.startswith("~$"):
        return PreflightResult(path, PreflightLevel.ERROR, "E_TEMP", "这是 Office 临时文件，已自动跳过。", "请关闭对应的 Office 文档后选择正式文件。")
    try:
        size = path.stat().st_size
    except OSError:
        return PreflightResult(path, PreflightLevel.ERROR, "E_ACCESS", "无法读取文件属性。", "请检查文件权限或关闭占用该文件的程序。")
    if size == 0:
        return PreflightResult(path, PreflightLevel.ERROR, "E_EMPTY", "文件大小为 0 KB，没有可转换内容。", "请确认文件是否完整。")

    extension = path.suffix.lower()
    if extension not in SUPPORTED_EXTENSIONS:
        suggestion = "请将文件另存为 DOCX、PDF、PPTX、XLSX 或受支持的文本格式后重试。"
        return PreflightResult(path, PreflightLevel.ERROR, "E_UNSUPPORTED", f"暂不支持 {extension or '无扩展名'} 文件。", suggestion)

    try:
        prefix = _read_prefix(path)
        if extension == ".pdf" and not prefix.startswith(b"%PDF-"):
            return PreflightResult(path, PreflightLevel.ERROR, "E_SIGNATURE", "文件扩展名是 PDF，但内容不是有效 PDF。", "请重新导出 PDF，或确认文件没有被错误改名。")
        if extension in OFFICE_EXPECTED_PATHS:
            if not zipfile.is_zipfile(path):
                return PreflightResult(path, PreflightLevel.ERROR, "E_SIGNATURE", "Office 文件结构无效，文件可能损坏或已加密。", "请用 Office 打开后另存为新的文件。")
            with zipfile.ZipFile(path) as package:
                if OFFICE_EXPECTED_PATHS[extension] not in package.namelist():
                    return PreflightResult(path, PreflightLevel.ERROR, "E_STRUCTURE", "Office 文件内部结构不完整。", "请用 Office 打开并另存后重试。")
        if extension == ".xls" and not prefix.startswith(b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"):
            return PreflightResult(path, PreflightLevel.ERROR, "E_SIGNATURE", "文件扩展名是 XLS，但内容不是有效的旧版 Excel 文件。", "请另存为 XLSX 后重试。")
    except PermissionError:
        return PreflightResult(path, PreflightLevel.ERROR, "E_ACCESS", "文件无法读取，可能正在被占用。", "请关闭正在使用该文件的程序后重试。")
    except (OSError, zipfile.BadZipFile):
        return PreflightResult(path, PreflightLevel.ERROR, "E_DAMAGED", "文件读取失败或结构损坏。", "请确认文件能在原程序中正常打开。")

    if len(str(path.resolve())) >= 240:
        return PreflightResult(path, PreflightLevel.WARNING, "W_PATH", "文件路径较长，转换时可能受 Windows 限制。", "建议将文件移动到较短的目录。")
    if size >= 500 * 1024 * 1024:
        return PreflightResult(path, PreflightLevel.WARNING, "W_LARGE", "文件超过 500 MB，转换可能耗时较长。", "转换时请保持软件运行。")
    return PreflightResult(path, PreflightLevel.OK, "OK", "可以转换。")


def _unique_asset_path(directory: Path, filename: str) -> Path:
    safe_name = sanitize_filename(Path(filename).stem) + Path(filename).suffix.lower()
    candidate = directory / safe_name
    index = 2
    while candidate.exists():
        candidate = directory / f"{Path(safe_name).stem}_{index}{Path(safe_name).suffix}"
        index += 1
    return candidate


def extract_office_assets(source: Path, destination: Path) -> list[AssetRecord]:
    source = Path(source)
    destination = Path(destination)
    prefix = {".docx": "word", ".pptx": "ppt", ".xlsx": "xl"}.get(source.suffix.lower())
    if prefix is None or not zipfile.is_zipfile(source):
        return []

    records: list[AssetRecord] = []
    seen_hashes: set[str] = set()
    with zipfile.ZipFile(source) as package:
        for member in package.infolist():
            normalized = member.filename.replace("\\", "/")
            if normalized.startswith(f"{prefix}/media/"):
                kind = "images"
            elif normalized.startswith(f"{prefix}/embeddings/"):
                kind = "embedded"
            else:
                continue
            if member.is_dir():
                continue
            data = package.read(member)
            digest = hashlib.sha256(data).hexdigest()
            if digest in seen_hashes:
                continue
            seen_hashes.add(digest)
            target_dir = destination / kind
            target_dir.mkdir(parents=True, exist_ok=True)
            target = _unique_asset_path(target_dir, Path(normalized).name)
            target.write_bytes(data)
            relative = target.relative_to(destination).as_posix()
            records.append(AssetRecord(kind, Path(normalized).name, relative, len(data)))
    return records


def extract_pdf_attachments(source: Path, destination: Path) -> list[AssetRecord]:
    try:
        import pymupdf
    except ImportError:
        return []

    records: list[AssetRecord] = []
    document = pymupdf.open(source)
    try:
        names = document.embfile_names() or []
        for name in names:
            data = document.embfile_get(name)
            target_dir = destination / "embedded"
            target_dir.mkdir(parents=True, exist_ok=True)
            target = _unique_asset_path(target_dir, name)
            target.write_bytes(data)
            records.append(AssetRecord("embedded", name, target.relative_to(destination).as_posix(), len(data)))
    finally:
        document.close()
    return records


def extract_assets(source: Path, destination: Path) -> list[AssetRecord]:
    extension = source.suffix.lower()
    if extension in {".docx", ".pptx", ".xlsx"}:
        return extract_office_assets(source, destination)
    if extension == ".pdf":
        return extract_pdf_attachments(source, destination)
    return []


def rewrite_image_links(markdown: str, asset_folder: str, assets: Sequence[AssetRecord]) -> tuple[str, set[str]]:
    images = [asset for asset in assets if asset.kind == "images"]
    used: set[str] = set()
    iterator = iter(images)

    def replace(match: re.Match[str]) -> str:
        original_target = match.group(2).strip()
        if original_target.startswith(("data:", "http://", "https://")):
            return match.group(0)
        try:
            asset = next(iterator)
        except StopIteration:
            return match.group(0)
        used.add(asset.relative_path)
        target = f"../02_附件/{asset_folder}/{asset.relative_path}"
        return f"![{match.group(1)}]({target})"

    pattern = re.compile(r"!\[([^\]]*)\]\(([^)]+)\)")
    return pattern.sub(replace, markdown), used


def _append_asset_index(
    markdown: str,
    asset_folder: str,
    assets: Sequence[AssetRecord],
    already_linked: set[str] | None = None,
) -> str:
    remaining = [asset for asset in assets if asset.relative_path not in (already_linked or set())]
    if not remaining:
        return markdown.strip() + "\n"
    lines = [markdown.strip(), "", "---", "", "## 提取的附件与图片", ""]
    for asset in remaining:
        link = f"../02_附件/{asset_folder}/{asset.relative_path}"
        label = sanitize_filename(asset.original_name)
        if asset.kind == "images":
            lines.append(f"![{label}]({link})")
        else:
            lines.append(f"- [{label}]({link})")
    return "\n".join(lines).strip() + "\n"


class BatchConverter:
    def __init__(self) -> None:
        from markitdown import MarkItDown

        self.converter = MarkItDown()

    @staticmethod
    def prepare_layout(result_root: Path) -> tuple[Path, Path, Path]:
        md_dir = result_root / "01_MD文档"
        attachment_dir = result_root / "02_附件"
        report_dir = result_root / "03_转换报告"
        for directory in (md_dir, attachment_dir, report_dir):
            directory.mkdir(parents=True, exist_ok=True)
        return md_dir, attachment_dir, report_dir

    def convert_one(self, source: Path, result_root: Path, existing_names: set[str]) -> ConversionResult:
        source = Path(source)
        check = inspect_file(source)
        if not check.can_convert:
            return ConversionResult(source, "失败", check.code, check.message)

        md_dir, attachment_root, _ = self.prepare_layout(result_root)
        md_name = unique_markdown_name(source.stem, existing_names)
        existing_names.add(md_name)
        asset_folder = Path(md_name).stem
        final_md = md_dir / md_name
        asset_dir = attachment_root / asset_folder

        try:
            converted = self.converter.convert(str(source))
            assets = extract_assets(source, asset_dir)
            rewritten, linked_assets = rewrite_image_links(converted.text_content, asset_folder, assets)
            content = _append_asset_index(rewritten, asset_folder, assets, linked_assets)
            header = f"<!-- 来源文件：{source.name} -->\n\n"
            with tempfile.NamedTemporaryFile("w", encoding="utf-8", delete=False, dir=md_dir, suffix=".tmp") as handle:
                handle.write(header + content)
                temporary = Path(handle.name)
            os.replace(temporary, final_md)
            if asset_dir.exists() and not any(asset_dir.rglob("*")):
                shutil.rmtree(asset_dir)
            status = "成功但有警告" if check.level == PreflightLevel.WARNING else "成功"
            message = check.message if check.level == PreflightLevel.WARNING else "转换完成。"
            if assets:
                message += f" 已提取 {len(assets)} 个附件或图片。"
            return ConversionResult(source, status, check.code, message, final_md, len(assets))
        except Exception as exc:
            if final_md.exists():
                final_md.unlink()
            return ConversionResult(source, "失败", "E_CONVERT", f"转换失败：{exc}")


def write_conversion_report(result_root: Path, results: Sequence[ConversionResult]) -> Path:
    _, _, report_dir = BatchConverter.prepare_layout(result_root)
    report = report_dir / "转换结果.csv"
    with report.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["源文件", "状态", "代码", "说明", "Markdown", "附件数量"])
        for result in results:
            writer.writerow([
                str(result.source),
                result.status,
                result.code,
                result.message,
                str(result.markdown_path or ""),
                result.attachment_count,
            ])
    return report


def create_share_package(result_root: Path, markdown_names: Sequence[str], target_zip: Path) -> Path:
    result_root = Path(result_root)
    target_zip = Path(target_zip)
    selected = [Path(name).name for name in markdown_names]
    target_zip.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(target_zip, "w", compression=zipfile.ZIP_DEFLATED) as package:
        for name in selected:
            md_path = result_root / "01_MD文档" / name
            if not md_path.is_file():
                continue
            package.write(md_path, f"MD文档/{md_path.name}")
            asset_dir = result_root / "02_附件" / md_path.stem
            if asset_dir.is_dir():
                for asset in asset_dir.rglob("*"):
                    if asset.is_file():
                        relative = asset.relative_to(asset_dir).as_posix()
                        package.write(asset, f"附件/{md_path.stem}/{relative}")
    return target_zip


def merge_markdown_files(result_root: Path, markdown_names: Sequence[str], target: Path) -> Path:
    result_root = Path(result_root)
    sections: list[str] = []
    for name in markdown_names:
        source = result_root / "01_MD文档" / Path(name).name
        if source.is_file():
            sections.append(f"<!-- 合并来源：{source.name} -->\n\n{source.read_text(encoding='utf-8').strip()}")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("\n\n---\n\n".join(sections) + "\n", encoding="utf-8")
    return target


def timestamped_result_folder(output_parent: Path) -> Path:
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    return Path(output_parent) / f"Markdown转换结果_{stamp}"
