# 批量转 Markdown 工具 V1

一个面向 Windows 普通用户的离线批量文档转换工具。下载绿色版后解压即可使用，无需安装 Python。

> 本项目是独立的个人开源项目，不隶属于 Microsoft、Artifex 或其他第三方项目，也不代表获得了这些组织的认可或担保。

## 下载和使用

1. 在 GitHub 项目页的 **Releases** 中下载 `BatchMarkdownToolV1_v1.0.0-preview_windows-x64.zip`。
2. 对照 Release 页面公布的 SHA-256 校验值。
3. 解压后运行 `批量转Markdown工具V1.exe`。

Windows 可能会对未签名的个人开发软件显示 SmartScreen 提示。本项目当前没有商业代码签名证书；请仅从本仓库的 Release 页面下载，并核对校验值。

## 主要功能

- 批量添加文件或文件夹，可选择是否扫描子文件夹；
- 支持 Word、PDF、PowerPoint、Excel、HTML、CSV、JSON、XML、TXT、EPUB、MSG 和 Jupyter Notebook；
- 转换前检查空文件、伪装格式、损坏的 Office 文件和临时文件；
- Markdown 集中保存到 `01_MD文档`；
- Office 图片、嵌入对象以及 PDF 内嵌附件保存到 `02_附件`；
- 单个文件失败不会中断整个批次，并生成 CSV 转换报告；
- 可复制所选 Markdown、合并 Markdown，或生成包含附件的 ZIP 分享包。

## 隐私与数据

默认转换流程在本地执行，不要求上传文件，也不需要 API Key。软件不会代替用户判断源文档是否可以复制、转换或再分发；请仅处理你有权使用的文件。

## 已知边界

- 图片仅做资源提取，不做 OCR；
- PDF 仅提取真正的内嵌附件，不批量拆出页面中的全部图片；
- Office 中无法识别的特殊 OLE 对象可能以原始二进制文件输出；
- DOCX/PPTX 图片会集中保存；无法可靠判断正文位置时，会在 Markdown 末尾生成资源索引；
- 对损坏或恶意构造的文档，第三方解析库可能耗费较多时间或内存。

## 从源码运行

需要 Python 3.12。

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe run_app.py
```

命令行批量入口：

```powershell
.\.venv\Scripts\python.exe run_app.py --batch "D:\input\a.docx" "D:\input\b.pdf" -o "D:\output"
```

## 测试和构建

```powershell
$env:PYTHONPATH = "src"
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\构建绿色版.ps1
```

完整构建和发布说明见 [`docs/BUILD.md`](docs/BUILD.md)。

## 开源许可与第三方技术

本项目以 **GNU Affero General Public License v3.0 only (`AGPL-3.0-only`)** 发布，详见 [`LICENSE`](LICENSE)。发布的 Windows 组合程序包含同样采用 AGPL/商业双许可的 PyMuPDF；本项目在未获得 Artifex 商业许可的情况下，选择 AGPL 路径发布对应源码。

转换能力主要建立在 Microsoft 的 [MarkItDown](https://github.com/microsoft/markitdown) 之上，PDF 内嵌附件提取使用 [PyMuPDF](https://github.com/pymupdf/PyMuPDF)，Windows 绿色版由 [PyInstaller](https://pyinstaller.org/) 构建。这些第三方组件的版权归各自权利人所有，并继续适用各自许可证。

详细归属和许可说明见：

- [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md)
- [`THIRD_PARTY_DEPENDENCIES.md`](THIRD_PARTY_DEPENDENCIES.md)
- [`THIRD_PARTY_LICENSES/`](THIRD_PARTY_LICENSES/)
- [`SOURCE_OFFER.md`](SOURCE_OFFER.md)

## 免责声明

本软件按“现状”提供，不提供任何明示或默示担保。请在批量处理前备份重要文件，并检查转换结果。
