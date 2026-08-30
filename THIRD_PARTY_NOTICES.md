# Third-Party Notices / 第三方软件声明

本项目和 Windows 绿色发行包包含或依赖第三方开源软件。本文件用于清楚说明主要技术来源；它不变更任何第三方组件的原有许可条款。

## Microsoft MarkItDown

- Project: https://github.com/microsoft/markitdown
- Version used by the preview build: 0.1.6
- License: MIT
- Copyright: Microsoft Corporation and contributors
- Use in this project: 文档内容转换的主要引擎。

本项目是独立的社区工具，不是 Microsoft 官方产品。“Microsoft”和“MarkItDown”等名称只用于说明技术依赖和来源。

## PyMuPDF / MuPDF

- Project: https://github.com/pymupdf/PyMuPDF
- Version used by the preview build: 1.27.2.3
- License offered upstream: GNU Affero General Public License 3.0 or Artifex commercial license
- Copyright: Artifex Software, Inc. and contributors
- Use in this project: 提取 PDF 文件中的内嵌附件。

本项目未声称获得 Artifex 商业许可，而是在 AGPL-3.0 路径下公开组合程序及其对应源码。PyMuPDF、MuPDF、Artifex 及相关标识的商标权利归其各自权利人所有。

## PyInstaller

- Project: https://pyinstaller.org/
- Version used by the preview build: 6.20.0
- License: GPL-2.0-or-later with the PyInstaller bootloader exception; some files under Apache-2.0
- Use in this project: 生成无需本机 Python 环境的 Windows 绿色发行版。

PyInstaller 的 bootloader 例外允许使用其构建并分发应用程序，但最终发行包仍必须遵守所有被打包依赖的许可条款。

## Python and Tcl/Tk

Windows 发行包包含 CPython 运行时与 Tcl/Tk 组件。它们保留各自的许可条款，完整文本收录在 `THIRD_PARTY_LICENSES/`及发行包内。

## Other dependencies

完整的发行包依赖名称、版本、声明的许可和项目链接见 [`THIRD_PARTY_DEPENDENCIES.md`](THIRD_PARTY_DEPENDENCIES.md)。安装环境中可取得的完整许可文本收录在 [`THIRD_PARTY_LICENSES/`](THIRD_PARTY_LICENSES/)。

间接依赖 `cobble 0.1.4` 的包元数据和上游 `setup.py` 声明为 `OSI Approved :: BSD License`，但该版本标签和 wheel 未附单独许可证正文。这个上游打包缺口已在 `THIRD_PARTY_LICENSES/cobble/UPSTREAM_LICENSE_STATUS.md` 如实记录；本项目没有自行推定具体 BSD 变体或伪造许可条款。

如发现归属遗漏或不准确，请通过 GitHub Issue 报告；维护者会优先更正许可和版权信息。
