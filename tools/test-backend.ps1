$ErrorActionPreference = "Stop"
Set-Location -Path "$PSScriptRoot/.."
if ($args.Length -gt 0) {
  pytest -q @args
} else {
  pytest -q tests/backend
}

