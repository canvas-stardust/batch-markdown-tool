# Build and Release Guide

## Requirements

- Windows 10/11 x64
- Python 3.12 x64
- PowerShell 5.1 or newer

## Create the environment

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements-build.txt
```

## Test

```powershell
$env:PYTHONPATH = "src"
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

## Build

```powershell
.\构建绿色版.ps1
```

输出目录为 `发布包/批量转Markdown工具V1/`。构建脚本会将 README、AGPL 文本、第三方声明和许可目录复制到发行目录。

## Release checklist

1. 确认工作树只含预期变更。
2. 运行全部测试。
3. 从空的 `发布包/` 目录重新构建。
4. 确认发行包不包含 `输出/`、验收文件、论文或个人数据。
5. 确认发行包含 `LICENSE`、`THIRD_PARTY_NOTICES.md`、`THIRD_PARTY_DEPENDENCIES.md`和 `THIRD_PARTY_LICENSES/`。
6. 生成 SHA-256 校验值。
7. 标记与二进制一致的 Git 标签。
8. 在 Release 中附上 Windows ZIP、SHA-256 文件和 PyMuPDF 对应源码归档。

