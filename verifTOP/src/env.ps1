# Activate the isolated verifTOP toolchains for THIS PowerShell session only (like a venv).
#   Usage:  . verifTOP\src\env.ps1        (dot-source it, do not just run it)
$Tools = Join-Path (Split-Path -Parent $PSScriptRoot) "ignore\tools"
$env:ELAN_HOME       = Join-Path $Tools "elan"
$env:RUSTUP_HOME     = Join-Path $Tools "rustup"
$env:CARGO_HOME      = Join-Path $Tools "cargo"
$env:RUSTUP_TOOLCHAIN = "1.100.1-x86_64-pc-windows-msvc"   # keep in sync with install_tools.ps1
$env:PATH = (Join-Path $env:ELAN_HOME "bin") + ";" + (Join-Path $env:CARGO_HOME "bin") + ";" +
            (Join-Path $Tools "verus\verus-x86-win") + ";" + $env:PATH
Write-Host "verifTOP tools active: lake, lean, rustc, cargo, verus"
