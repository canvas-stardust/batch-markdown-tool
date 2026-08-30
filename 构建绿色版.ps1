param(
    [string]$PythonExe = (Join-Path $PSScriptRoot ".venv\Scripts\python.exe")
)

$ErrorActionPreference = "Stop"
$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path

if (-not (Test-Path -LiteralPath $PythonExe -PathType Leaf)) {
    throw "Python 环境不存在：$PythonExe。请先按 docs/BUILD.md 创建 .venv，或通过 -PythonExe 指定 Python 3.12。"
}

Set-Location -LiteralPath $projectRoot
& $PythonExe -m PyInstaller `
    --noconfirm `
    --clean `
    --distpath "发布包" `
    --workpath ".build" `
    "批量转Markdown工具V1.spec"

if ($LASTEXITCODE -ne 0) {
    throw "PyInstaller 构建失败，退出码：$LASTEXITCODE"
}

Copy-Item -LiteralPath "README.md" -Destination "发布包\批量转Markdown工具V1\使用说明.md" -Force
Copy-Item -LiteralPath "LICENSE" -Destination "发布包\批量转Markdown工具V1\LICENSE" -Force
Copy-Item -LiteralPath "THIRD_PARTY_NOTICES.md" -Destination "发布包\批量转Markdown工具V1\THIRD_PARTY_NOTICES.md" -Force
Copy-Item -LiteralPath "THIRD_PARTY_DEPENDENCIES.md" -Destination "发布包\批量转Markdown工具V1\THIRD_PARTY_DEPENDENCIES.md" -Force
Copy-Item -LiteralPath "SOURCE_OFFER.md" -Destination "发布包\批量转Markdown工具V1\SOURCE_OFFER.md" -Force
Copy-Item -LiteralPath "THIRD_PARTY_LICENSES" -Destination "发布包\批量转Markdown工具V1\THIRD_PARTY_LICENSES" -Recurse -Force
Write-Host "绿色版已生成：发布包\批量转Markdown工具V1"
