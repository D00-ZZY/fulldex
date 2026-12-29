#!/usr/bin/env python3
"""Materialize a pinned, game-free Zakuro probe in a fresh checkout.

Does not modify the FullDex repository or the supplied source checkout. The
only dependency patch disables Zakuro GPU's executable shader JIT feature.
"""
import argparse
import shutil
import subprocess
from pathlib import Path

ZAKURO_REV = "d79ce5e418962afdb381a23203bbca6493cdd8e6"
RECOMP_REV = "1bcac425865b4a9a868e7540357a924fb0f37b7a"
UPSTREAM = "https://github.com/fearkov/zakuro.git"
HERE = Path(__file__).resolve().parent


def git(directory, *args):
    return subprocess.check_output(["git", "-C", str(directory), *args], text=True).strip()


def prepare(destination, source):
    if destination.exists():
        raise ValueError("destination must not exist (use a new scratch directory)")
    destination.mkdir(parents=True)
    git(destination, "init", "-q")
    git(destination, "fetch", "--depth=1", str(source), ZAKURO_REV)
    git(destination, "checkout", "--detach", "FETCH_HEAD")
    if git(destination, "rev-parse", "HEAD") != ZAKURO_REV:
        raise ValueError("unexpected Zakuro revision")
    manifest = destination / "Cargo.toml"
    original = manifest.read_text()
    member = '    "crates/zakuro",'
    gpu = 'zakuro-gpu    = { path = "crates/zakuro-gpu" }'
    if original.count(member) != 1 or original.count(gpu) != 1:
        raise ValueError("upstream workspace layout changed; review the patch")
    lock = (destination / "Cargo.lock").read_text()
    if f'git+https://github.com/fearkov/3dsrecomp#{RECOMP_REV}' not in lock:
        raise ValueError("upstream ABI lock does not match reviewed recompiler")
    manifest.write_text(original.replace(member, member + '\n    "crates/fulldex-zakuro-probe",')
                        .replace(gpu, 'zakuro-gpu    = { path = "crates/zakuro-gpu", default-features = false }'))
    shutil.copytree(HERE / "zakuro_probe", destination / "crates/fulldex-zakuro-probe")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("destination", type=Path)
    p.add_argument("--source", default=UPSTREAM, help="optional existing checkout for reproducible testing")
    args = p.parse_args()
    prepare(args.destination.resolve(), args.source)
    print(f"Prepared Zakuro {ZAKURO_REV}; recomp ABI {RECOMP_REV}; GPU default/JIT features disabled")


if __name__ == "__main__":
    main()
