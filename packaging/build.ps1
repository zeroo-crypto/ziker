# Makes the application and its installer in the folder dist:
#   powershell -ExecutionPolicy Bypass -File packaging\build.ps1
# Needs Python 3.12 with requirements.txt installed, and Inno Setup 6.
# Everything is installed in build\venv, so the Python of this computer does not change.
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot
$python = "$root\build\venv\Scripts\python.exe"

function Assert-Success($step) { if ($LASTEXITCODE -ne 0) { throw "$step gagal (kode $LASTEXITCODE)." } }
function Get-Size($files) { '{0:N0} MB' -f (($files | Measure-Object Length -Sum).Sum / 1MB) }

$iscc = "$env:LOCALAPPDATA\Programs\Inno Setup 6", "${env:ProgramFiles(x86)}\Inno Setup 6", "$env:ProgramFiles\Inno Setup 6" |
    ForEach-Object { "$_\ISCC.exe" } | Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $iscc) { throw 'Inno Setup 6 belum terpasang.' }

# An environment of its own keeps unrelated packages of this computer out of the application.
# The constraints give it the same versions that the tests on this computer use.
if (-not (Test-Path $python)) {
    python -m venv "$root\build\venv"
    Assert-Success 'Membuat build\venv'
}
python -m pip freeze --disable-pip-version-check | Where-Object { $_ -match '^[\w.-]+==' } | Set-Content "$root\build\versions.txt" -Encoding ascii
& $python -m pip install --quiet --disable-pip-version-check 'pyinstaller>=6.11,<7' -r "$root\requirements.txt" -c "$root\build\versions.txt"
Assert-Success 'Memasang pustaka'

Push-Location $root
try {
    $version = & $python -c 'from backend.app.core.config import settings; print(settings.VERSION)'
    Assert-Success 'Membaca versi'
    & $python -m PyInstaller --noconfirm --log-level WARN --distpath dist --workpath build\pyinstaller packaging\pdf-agent.spec
    Assert-Success 'PyInstaller'
    & $iscc /Qp "/DVersion=$version" packaging\installer.iss
    Assert-Success 'Inno Setup'
} finally {
    Pop-Location
}

$setup = "ZEROo-PDF-Agent-$version-setup.exe"
"Aplikasi: dist\ZEROo PDF Agent ($(Get-Size (Get-ChildItem "$root\dist\ZEROo PDF Agent" -Recurse -File)))"
"Pemasang: dist\$setup ($(Get-Size (Get-Item "$root\dist\$setup")))"
