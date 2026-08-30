# Contributing

感谢你愿意改进本项目。

## 提交问题

- 错误报告请写明 Windows 版本、软件版本、文件类型和可复现步骤。
- 不要上传含个人信息、医疗信息、商业机密或无权公开的论文/文档。
- 如问题与某个文件有关，请尽量制作不包含真实内容的最小测试样例。

## 开发

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-build.txt
$env:PYTHONPATH = "src"
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

## 许可

向本项目提交贡献，即表示你有权提交该内容，并同意在 `AGPL-3.0-only` 下提供该贡献。如代码来自第三方，必须保留原始版权和许可说明，并在 Pull Request 中明确指出来源。

