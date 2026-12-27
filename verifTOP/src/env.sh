# Activate the isolated verifTOP toolchains for THIS Git Bash session only (like a venv).
#   Usage:  source verifTOP/src/env.sh
_vt_tools="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/ignore/tools"
export ELAN_HOME="$_vt_tools/elan"
export RUSTUP_HOME="$_vt_tools/rustup"
export CARGO_HOME="$_vt_tools/cargo"
export RUSTUP_TOOLCHAIN="1.100.1-x86_64-pc-windows-msvc"   # keep in sync with install_tools.ps1
export PATH="$ELAN_HOME/bin:$CARGO_HOME/bin:$_vt_tools/verus/verus-x86-win:$PATH"
unset _vt_tools
echo "verifTOP tools active: lake, lean, rustc, cargo, verus"
