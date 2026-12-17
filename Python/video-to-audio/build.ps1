$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
$python = ".\.venv\Scripts\python.exe"
$ffmpeg = (Get-Command ffmpeg.exe).Source
$ffprobe = (Get-Command ffprobe.exe).Source
& $python icon.py
if ($LASTEXITCODE) { throw "Icon creation failed" }
# Build separately so existing user files in the release folder survive updates.
& $python -m PyInstaller --noconfirm --onedir --windowed --name "Videos to Music" --distpath build/release --specpath . --icon app.ico --add-data "zh.json;." --add-data "styles.qss;." --add-data "app.ico;." --add-binary "$ffmpeg;." --add-binary "$ffprobe;." main.py
if ($LASTEXITCODE) { throw "Packaging failed" }
$destination = "dist\Videos to Music"
New-Item -ItemType Directory -Force "$destination\input","$destination\output" | Out-Null
Copy-Item "build\release\Videos to Music\*" $destination -Recurse -Force
