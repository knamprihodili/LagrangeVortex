$ErrorActionPreference = 'Stop'
$python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
$spec = Join-Path $PSScriptRoot 'LagrangeVortex.spec'
$output = Join-Path $PSScriptRoot 'dist'
$work = Join-Path $PSScriptRoot 'build'
$bundle = Join-Path $output 'LagrangeVortex'
$archive = Join-Path $output 'LagrangeVortex-Windows-x64.zip'
$env:PYINSTALLER_CONFIG_DIR = Join-Path $PSScriptRoot '.build-cache\pyinstaller'

$savedPath = $env:PATH
try {
    $env:PATH = "$env:SystemRoot\System32;$env:SystemRoot"
    & $python -m PyInstaller --noconfirm --clean --distpath $output --workpath $work $spec
    if ($LASTEXITCODE -ne 0) {
        throw 'PyInstaller build failed.'
    }
} finally {
    $env:PATH = $savedPath
}

Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'packaging\START.txt') -Destination $bundle
Compress-Archive -LiteralPath $bundle -DestinationPath $archive -Force

$artifacts = @($archive, (Join-Path $output 'LagrangeVortex-Windows-x64.exe'))
$checksums = foreach ($artifact in $artifacts) {
    $hash = Get-FileHash -LiteralPath $artifact -Algorithm SHA256
    '{0}  {1}' -f $hash.Hash.ToLowerInvariant(), (Split-Path $artifact -Leaf)
}
$checksums | Set-Content -LiteralPath (Join-Path $output 'SHA256SUMS.txt') -Encoding ascii
Get-Item -LiteralPath $artifacts | Select-Object Name, Length, FullName
