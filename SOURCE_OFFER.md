# Corresponding Source / 对应源码说明

本仓库中的 Windows 发行包含受 GNU Affero General Public License v3.0 覆盖的组件。为便于获取与二进制发行版对应的源码，项目采用以下方式：

1. 每个二进制 Release 都对应一个同名 Git 标签，例如 `v1.0.0-preview`。
2. 该标签包含本项目的完整 Python 源码、PyInstaller spec、构建脚本和依赖版本文件。
3. Release 附件中提供精确版本的 PyMuPDF 源码归档，文件名形如 `pymupdf-1.27.2.3-source.tar.gz`。
4. 其他第三方组件的精确版本、上游源码地址和许可证记录在 `THIRD_PARTY_DEPENDENCIES.md`。
5. 二进制和源码可以放在不同的下载位置，但本项目会在继续提供对应二进制的同时维持源码获取方式。

GitHub Release 中自动生成的 `Source code (zip)` 和 `Source code (tar.gz)` 对应该 Release 标签下的项目源码。

如果你无法获取某个仍在提供的二进制版本所对应的源码，请在 GitHub 中提交 Issue，标题中注明 `Corresponding Source Request`。

