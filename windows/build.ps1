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
foreach ($f in @("AlbionOverlay.cs", "ocr_json.ps1")) {
  $src = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot $f))
  $dst = [IO.Path]::GetFullPath((Join-Path $WorkDir $f))
  if ($src -ne $dst) { Copy-Item $src $dst -Force }
}

& $csc /nologo /target:winexe "/out:$WorkDir\AlbionOverlay.exe" `
  /r:System.Drawing.dll /r:System.Windows.Forms.dll /r:System.Web.Extensions.dll `
  (Join-Path $WorkDir "AlbionOverlay.cs")
if ($LASTEXITCODE -ne 0) { throw "falha ao compilar AlbionOverlay.cs" }
Write-Host "ok: $WorkDir\AlbionOverlay.exe"

if ($NoTask) { return }
$exe = Join-Path $WorkDir "AlbionOverlay.exe"
$extra = if ($NoPreview) { "" } else { " --preview" }
$action = "`"$exe`" --base $Base --work `"$WorkDir`"$extra"
schtasks.exe /Create /TN AlbionHarnessOverlay /TR $action /SC ONCE /ST 00:00 /IT /RU $env:USERNAME /F 2>$null | Out-Null
schtasks.exe /Run /TN AlbionHarnessOverlay 2>$null | Out-Null
Write-Host "task AlbionHarnessOverlay iniciada (sessao interativa)"
