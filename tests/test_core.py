import tempfile
import unittest
import zipfile
from pathlib import Path

from batchmd.core import (
    AssetRecord,
    PreflightLevel,
    collect_files,
    create_share_package,
    extract_office_assets,
    inspect_file,
    rewrite_image_links,
    unique_markdown_name,
)


class PreflightTests(unittest.TestCase):
    def test_rejects_empty_file_with_actionable_message(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "空文件.txt"
            source.touch()

            result = inspect_file(source)

            self.assertEqual(result.level, PreflightLevel.ERROR)
            self.assertEqual(result.code, "E_EMPTY")
            self.assertIn("0 KB", result.message)

    def test_rejects_unsupported_extension(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "旧版文档.wps"
            source.write_text("content", encoding="utf-8")

            result = inspect_file(source)

            self.assertEqual(result.level, PreflightLevel.ERROR)
            self.assertEqual(result.code, "E_UNSUPPORTED")
            self.assertIn("DOCX", result.suggestion)

    def test_rejects_pdf_with_invalid_signature(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "伪装文件.pdf"
            source.write_text("not a pdf", encoding="utf-8")

            result = inspect_file(source)

            self.assertEqual(result.level, PreflightLevel.ERROR)
            self.assertEqual(result.code, "E_SIGNATURE")

    def test_accepts_non_empty_text_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "记录.txt"
            source.write_text("有效内容", encoding="utf-8")

            result = inspect_file(source)

            self.assertEqual(result.level, PreflightLevel.OK)
            self.assertEqual(result.code, "OK")


class OutputNamingTests(unittest.TestCase):
    def test_generates_safe_unique_markdown_name(self):
        existing = {"报告.md", "报告_2.md"}

        name = unique_markdown_name("报<告>?", existing)

        self.assertEqual(name, "报告_3.md")


class AttachmentTests(unittest.TestCase):
    def test_extracts_office_images_and_embedded_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "样例.docx"
            destination = root / "附件"
            with zipfile.ZipFile(source, "w") as package:
                package.writestr("[Content_Types].xml", "<Types />")
                package.writestr("word/document.xml", "<document />")
                package.writestr("word/media/image1.png", b"PNGDATA")
                package.writestr("word/embeddings/补充数据.xlsx", b"XLSXDATA")

            assets = extract_office_assets(source, destination)

            self.assertEqual(len(assets), 2)
            self.assertTrue((destination / "images" / "image1.png").exists())
            self.assertTrue((destination / "embedded" / "补充数据.xlsx").exists())

    def test_share_package_contains_selected_markdown_and_its_assets(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            md_dir = root / "01_MD文档"
            asset_dir = root / "02_附件" / "论文A"
            md_dir.mkdir(parents=True)
            asset_dir.mkdir(parents=True)
            (md_dir / "论文A.md").write_text("# 论文A", encoding="utf-8")
            (asset_dir / "图1.png").write_bytes(b"PNG")
            target = root / "论文A_分享包.zip"

            create_share_package(root, ["论文A.md"], target)

            with zipfile.ZipFile(target) as package:
                names = set(package.namelist())
            self.assertIn("MD文档/论文A.md", names)
            self.assertIn("附件/论文A/图1.png", names)

    def test_rewrites_placeholder_images_to_extracted_assets(self):
        markdown = "# 第一页\n\n![Picture 1](Picture1.jpg)\n\n![Picture 2](Picture2.jpg)"
        assets = [
            AssetRecord("images", "image1.png", "images/image1.png", 10),
            AssetRecord("images", "image2.jpeg", "images/image2.jpeg", 20),
        ]

        rewritten, used = rewrite_image_links(markdown, "演示稿", assets)

        self.assertEqual(used, {"images/image1.png", "images/image2.jpeg"})
        self.assertIn("../02_附件/演示稿/images/image1.png", rewritten)
        self.assertIn("../02_附件/演示稿/images/image2.jpeg", rewritten)


class CollectionTests(unittest.TestCase):
    def test_collects_selected_types_recursively_and_deduplicates(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            nested = root / "子目录"
            nested.mkdir()
            (root / "A.docx").write_bytes(b"not inspected here")
            (nested / "B.pdf").write_bytes(b"%PDF-1.7")
            (nested / "C.xlsx").write_bytes(b"zip")
            (root / "~$A.docx").write_bytes(b"temp")

            files = collect_files([root, root / "A.docx"], {".docx", ".pdf"}, recursive=True)

            self.assertEqual([path.name for path in files], ["A.docx", "B.pdf"])


if __name__ == "__main__":
    unittest.main()
