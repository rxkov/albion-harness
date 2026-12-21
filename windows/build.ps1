# build.ps1 - compila AlbionOverlay.exe (csc .NET Framework 4.x) e (re)agenda no desktop interativo.
# Rodar no Windows (console da sessao interativa ou via ssh; a task usa /IT /RU <usuario>).
param(
  [string]$WorkDir = (Join-Path $env:PUBLIC "albion-overlay"),
  [string]$Base = "http://192.168.15.4:8765",
  [switch]$NoTask,
  [switch]$NoPreview
)
$ErrorActionPreference = "Stop"
$csc = "C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe"
if (!(Test-Path $csc)) { $csc = "C:\Windows\Microsoft.NET\Framework\v4.0.30319\csc.exe" }
if (!(Test-Path $csc)) { throw "csc.exe nao encontrado (instale .NET Framework 4.x)" }

Get-Process AlbionOverlay -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Milliseconds 400
New-Item -ItemType Directory -Force -Path $WorkDir | Out-Null

# Copy source files (all .cs + ocr script)
$srcDir = $PSScriptRoot
Get-ChildItem -Path $srcDir -Filter *.cs | ForEach-Object {
  $dst = [IO.Path]::GetFullPath((Join-Path $WorkDir $_.Name))
  $src = [IO.Path]::GetFullPath($_.FullName)
  if ($src -ne $dst) { Copy-Item $_.FullName $dst -Force }
}
$ocrSrc = [IO.Path]::GetFullPath((Join-Path $srcDir "ocr_json.ps1"))
$ocrDst = [IO.Path]::GetFullPath((Join-Path $WorkDir "ocr_json.ps1"))
if ($ocrSrc -ne $ocrDst) { Copy-Item $ocrSrc $ocrDst -Force }

$sources = Get-ChildItem -Path $WorkDir -Filter *.cs | Where-Object { $_.Name -ne 'AlbionOverlay.cs' -or (Get-Content $_.FullName -Raw).Length -gt 200 } | ForEach-Object { $_.FullName }
# Prefer all real source files except placeholder
$real = Get-ChildItem -Path $WorkDir -Filter *.cs | Where-Object { $_.Name -ne 'AlbionOverlay.cs' } | ForEach-Object { $_.FullName }
if ($real.Count -eq 0) { $real = @(Join-Path $WorkDir "AlbionOverlay.cs") }

& $csc /nologo /target:winexe "/out:$WorkDir\AlbionOverlay.exe" `
  /r:System.Drawing.dll /r:System.Windows.Forms.dll /r:System.Web.Extensions.dll `
  $real
if ($LASTEXITCODE -ne 0) { throw "falha ao compilar AlbionOverlay" }
Write-Host "ok: $WorkDir\AlbionOverlay.exe"

if ($NoTask) { return }
$exe = Join-Path $WorkDir "AlbionOverlay.exe"
$extra = if ($NoPreview) { "" } else { " --preview" }
$action = "`"$exe`" --base $Base --work `"$WorkDir`"$extra"
schtasks.exe /Create /TN AlbionHarnessOverlay /TR $action /SC ONCE /ST 00:00 /IT /RU $env:USERNAME /F 2>$null | Out-Null
schtasks.exe /Run /TN AlbionHarnessOverlay 2>$null | Out-Null
Write-Host "task AlbionHarnessOverlay iniciada (sessao interativa)"
