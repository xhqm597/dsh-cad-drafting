param(
  [string]$Python = "",
  [string]$PackageDir = $PSScriptRoot,
  [string]$ProfileDir = (Join-Path $HOME ".dsh\profiles\desktop"),
  [switch]$Install
)
$ErrorActionPreference = "Stop"

function Resolve-Python {
  param([string]$Given)
  if ($Given) {
    if (Get-Command $Given -ErrorAction SilentlyContinue) { return (Get-Command $Given).Source }
    if (Test-Path $Given) { return $Given }
    throw "Python not found: $Given"
  }
  $cands = @()
  $cmd = Get-Command python -ErrorAction SilentlyContinue
  if ($cmd) { $cands += $cmd.Source }
  $py = Get-Command py -ErrorAction SilentlyContinue
  if ($py) { $cands += $py.Source }
  $cands += (Join-Path $HOME ".dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe")
  $cands += "C:\Python312\python.exe"
  $cands += "C:\Python311\python.exe"
  foreach ($c in $cands) {
    if ($c -and ($c -notmatch "WindowsApps") -and (Test-Path $c)) {
      & $c -c "import sys" 2>$null
      if ($LASTEXITCODE -eq 0) { return $c }
    }
  }
  throw "No usable Python found. Pass -Python <path to python.exe>."
}

$py = Resolve-Python $Python
Write-Host "Python: $py"
& $py -c "import win32com.client, ezdxf" 2>$null
if ($LASTEXITCODE -ne 0) {
  Write-Host "Missing dependencies. Run: $py -m pip install -r (Join-Path $PackageDir requirements.txt)"
  exit 2
}

$server = Join-Path $PackageDir "server\mcp_server.py"
$skills = Join-Path $PackageDir "skills"
$patchPath = Join-Path $PackageDir "cordis.patch.yml"
$text = [IO.File]::ReadAllText($patchPath)
$text = $text.Replace("__PYTHON__", $py).Replace("__SERVER__", $server).Replace("__SKILLS__", $skills)
[IO.File]::WriteAllText($patchPath, $text, (New-Object Text.UTF8Encoding($false)))
Write-Host "Patched cordis.patch.yml:"
Write-Host "  python  = $py"
Write-Host "  server  = $server"
Write-Host "  skills  = $skills"

if ($Install) {
  Write-Host "Open DSH -> Plugins -> Add plugin and choose: $PackageDir"
  Write-Host "(or run: dsh plugin --profile desktop add $PackageDir)"
} else {
  Write-Host "Next: DSH -> Plugins -> Add plugin -> select $PackageDir"
}