#!/usr/bin/env bash
# This is a game-free Mac cross-build gate, never a release or a ROM compiler.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
work="${1:?usage: bash tools/ios/build_zakuro_probe.sh NEW_WORK_DIRECTORY}"
mkdir -p "$work"
work="$(cd "$work" && pwd)"
[ "$(uname -s)" = Darwin ] || { echo 'Requires a Mac with Xcode for the iPhoneOS cross-build' >&2; exit 2; }
command -v cargo >/dev/null || { echo 'Rust 1.95+ and aarch64-apple-ios target required' >&2; exit 2; }
xcrun --sdk iphoneos --show-sdk-version
python3 "$here/prepare_zakuro_probe.py" "$work/zakuro"
cd "$work/zakuro"
# Resolve the one added member, retaining upstream's pinned Cargo.lock entries.
# Check the graph before any compilation so shader JIT cannot sneak in through feature unification.
cargo tree -p fulldex-zakuro-probe --target aarch64-apple-ios -e features > "$work/features.txt"
if grep -Eq 'zakuro-gpu feature "(default|jit)"|cranelift-jit' "$work/features.txt"; then
    echo 'Unexpected GPU JIT dependency in iOS feature graph' >&2; exit 1
fi
if ! grep -Fq 'git+https://github.com/fearkov/3dsrecomp#1bcac425865b4a9a868e7540357a924fb0f37b7a' Cargo.lock; then
    echo 'Recompiler ABI lock changed' >&2; exit 1
fi
cargo test --locked -p fulldex-zakuro-probe --lib
IPHONEOS_DEPLOYMENT_TARGET=14.0 cargo build --locked -p fulldex-zakuro-probe --release --target aarch64-apple-ios
archive=target/aarch64-apple-ios/release/libfulldex_zakuro_probe.a
xcrun lipo "$archive" -verify_arch arm64
xcrun nm -gU "$archive" > "$work/symbols.txt"
grep -Eq '[[:space:]]_fd_zakuro_probe$' "$work/symbols.txt"
shasum -a 256 "$archive"
echo 'Static arm64 iPhoneOS archive verified; no device or GPU presentation tested.'
