# Reproducible, isolated install of the verifTOP toolchains (Windows x86_64).
# Everything goes into verifTOP\ignore\tools\ (git-ignored). Delete that folder to uninstall.
# Nothing is written to %USERPROFILE%, the registry or the user PATH.
#   Usage (from anywhere):  powershell -ExecutionPolicy Bypass -File verifTOP\src\install_tools.ps1
$ErrorActionPreference = "Stop"

# ---- pinned versions -------------------------------------------------------
$LeanToolchain = "leanprover/lean4:v4.36.0"
$ElanVersion   = "v4.5.0"
$VerusTag      = "release/0.2026.12.06.d8ac11a"
$VerusAsset    = "verus-0.2026.12.06.d8ac11a-x86-win.zip"
$RustVersion   = "1.100.1"   # the toolchain this Verus release asks for (see version.json)
# ----------------------------------------------------------------------------

$Root  = Split-Path -Parent $PSScriptRoot
$Tools = Join-Path $Root "ignore\tools"
$Dl    = Join-Path $Tools "downloads"
New-Item -ItemType Directory -Force $Tools, $Dl | Out-Null
$ProgressPreference = "SilentlyContinue"

# Isolated homes, only for this process (and its children).
$env:ELAN_HOME   = Join-Path $Tools "elan"
$env:RUSTUP_HOME = Join-Path $Tools "rustup"
$env:CARGO_HOME  = Join-Path $Tools "cargo"
Remove-Item Env:RUSTUP_TOOLCHAIN -ErrorAction SilentlyContinue

# ---- Rust (local rustup, no default toolchain) -----------------------------
if (-not (Test-Path "$env:CARGO_HOME\bin\rustup.exe")) {
    $exe = Join-Path $Dl "rustup-init.exe"
    Invoke-WebRequest "https://static.rust-lang.org/rustup/dist/x86_64-pc-windows-msvc/rustup-init.exe" -OutFile $exe
    & $exe -y --no-modify-path --default-toolchain none --profile minimal
    if ($LASTEXITCODE) { throw "rustup-init failed" }
}
& "$env:CARGO_HOME\bin\rustup.exe" toolchain install "$RustVersion-x86_64-pc-windows-msvc" --profile minimal --no-self-update
if ($LASTEXITCODE) { throw "rustup toolchain install failed" }

# ---- Verus (prebuilt release) ----------------------------------------------
$VerusDir = Join-Path $Tools "verus"
if (-not (Test-Path "$VerusDir\verus-x86-win\verus.exe")) {
    $zip = Join-Path $Dl $VerusAsset
    $url = "https://github.com/verus-lang/verus/releases/download/$($VerusTag -replace '/','%2F')/$VerusAsset"
    Invoke-WebRequest $url -OutFile $zip
    Expand-Archive $zip -DestinationPath $VerusDir -Force
}

# ---- Lean 4 (local elan) ---------------------------------------------------
if (-not (Test-Path "$env:ELAN_HOME\bin\elan.exe")) {
    $zip = Join-Path $Dl "elan-x86_64-pc-windows-msvc.zip"
    Invoke-WebRequest "https://github.com/leanprover/elan/releases/download/$ElanVersion/elan-x86_64-pc-windows-msvc.zip" -OutFile $zip
    $x = Join-Path $Dl "elan"
    Expand-Archive $zip -DestinationPath $x -Force
    & (Join-Path $x "elan-init.exe") -y --no-modify-path --default-toolchain none
    if ($LASTEXITCODE) { throw "elan-init failed" }
}
# Install the pinned toolchain. On Windows the final rename of the freshly extracted folder is
# sometimes denied (antivirus scanning it): retry, and as a last resort rename it by hand.
$elan  = "$env:ELAN_HOME\bin\elan.exe"
$tcDir = Join-Path $env:ELAN_HOME ("toolchains\" + $LeanToolchain.Replace('/', '--').Replace(':', '---'))
for ($i = 0; $i -lt 3 -and -not (Test-Path "$tcDir\bin\lean.exe"); $i++) { & $elan toolchain install $LeanToolchain }
if (-not (Test-Path "$tcDir\bin\lean.exe")) {
    $tmp = Get-ChildItem (Join-Path $env:ELAN_HOME "toolchains") -Filter "*.tmp" | Select-Object -First 1
    if ($tmp) { Start-Sleep 5; Rename-Item $tmp.FullName (Split-Path $tcDir -Leaf) }
}
if (-not (Test-Path "$tcDir\bin\lean.exe")) { throw "Lean toolchain install failed" }
& $elan default $LeanToolchain

Write-Host "Done. Activate with:  . verifTOP\src\env.ps1"
