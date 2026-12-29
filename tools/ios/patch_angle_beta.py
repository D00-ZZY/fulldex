#!/usr/bin/env python3
"""Experimental FullDex 1.9.3 EGL/ANGLE packaging diagnostic; no ROMs or saves."""
import argparse
import copy
import hashlib
import plistlib
import struct
import zipfile
from pathlib import Path

STOCK_SHA = '281c3ba81dd62e3da9f3da6f2d35198940c6c3fbbe8a83913b905ff3a3feba62'
ANGLE_SHA = 'e39604e018fa3f9dc8d1982d460014e4ff65b075b615cbcc6bbd78a5d162c2bd'
ANGLE_REV = 'b96aa213020821979fe859d8ac7f5e76e4ab674d'
APP = 'Payload/Pokemon Fulldex.app/'
REQUIRED = {'libEGL': {'_eglGetDisplay', '_eglInitialize', '_eglGetProcAddress', '_eglCreateContext', '_eglMakeCurrent'},
            'libGLESv2': {'_glGetString', '_glGetIntegerv', '_glReadPixels', '_glBindFramebuffer'}}


def check_macho(data, required):
    magic, cpu, _, kind, count, _, _, _ = struct.unpack_from('<8I', data)
    if (magic, cpu, kind) != (0xfeedfacf, 0x0100000c, 6):
        raise ValueError('expected an arm64 Mach-O dylib')
    off, symbols, platform = 32, set(), None
    for _ in range(count):
        cmd, size = struct.unpack_from('<II', data, off)
        if size < 8 or off + size > len(data):
            raise ValueError('bad Mach-O command')
        if cmd == 0x32:
            platform = struct.unpack_from('<I', data, off+8)[0]
        if cmd == 2:
            symoff, nsyms, stroff, strsize = struct.unpack_from('<4I', data, off+8)
            for j in range(nsyms):
                index, typ, _, _, _ = struct.unpack_from('<IBBHQ', data, symoff + 16*j)
                if typ & 1 and typ & 0xe == 0xe:
                    symbols.add(data[stroff+index:stroff+strsize].split(b'\0', 1)[0].decode('utf-8', 'replace'))
        off += size
    if platform != 2 or not required <= symbols:
        raise ValueError('not iPhoneOS or missing required EGL/GLES symbols')


def info(path, executable=False):
    entry = zipfile.ZipInfo(path)
    entry.create_system = 3
    entry.external_attr = (0o100755 if executable else 0o100644) << 16
    entry.compress_type = zipfile.ZIP_DEFLATED
    return entry


def patch(stock, angle, license_file, output):
    if output.exists() or output.resolve() in (stock.resolve(), angle.resolve()):
        raise ValueError('output must be a new file')
    for file, digest in ((stock, STOCK_SHA), (angle, ANGLE_SHA)):
        if hashlib.sha256(file.read_bytes()).hexdigest() != digest:
            raise ValueError(f'input checksum mismatch: {file.name}')
    with zipfile.ZipFile(stock) as src, zipfile.ZipFile(angle) as kit:
        assert src.testzip() is None and kit.testzip() is None
        entries = src.infolist()
        names = {n.filename for n in entries}
        if len(names) != len(entries) or APP+'Frameworks/MoltenVK.framework/MoltenVK' not in names:
            raise ValueError('not the expected stock beta')
        if any(n.lower().endswith(('.3ds','.cia','.sav','.nds','.gba')) for n in names):
            raise ValueError('unexpected game data in stock archive')
        added = {}
        for name, required in REQUIRED.items():
            prefix = f'{name}.xcframework/ios-arm64/{name}.framework/'
            binary = kit.read(prefix+name)
            check_macho(binary, required)
            plist = kit.read(prefix+'Info.plist')
            bundle = plistlib.loads(plist)
            assert bundle['CFBundleExecutable'] == name and bundle['CFBundleSupportedPlatforms'] == ['iPhoneOS']
            # Standard embedded frameworks for ANGLE's own loader, plus the exact
            # loose-dylib path reported missing by the beta's engine. Resign the
            # entire sideloaded app normally; do not modify or bypass code signing.
            added[APP+f'Frameworks/{name}.framework/{name}'] = (binary, True)
            added[APP+f'Frameworks/{name}.framework/Info.plist'] = (plist, False)
            added[APP+name+'.dylib'] = (binary, True)
        added[APP+'ANGLE-LICENSE.txt'] = (license_file.read_bytes(), False)
        added[APP+'ANGLE-TEST-NOTICE.txt'] = (f'Experimental graphics dependency test. Original FullDex executable unchanged.\nANGLE {ANGLE_REV}\nSource https://github.com/google/angle/tree/{ANGLE_REV}\nBuild https://github.com/jeremyfa/build-angle/releases/tag/angle-b96aa21\nOriginal FullDex https://github.com/mamesj/fulldex/releases/tag/v1.9.3\n'.encode(), False)
        if names & added.keys():
            raise ValueError('refusing to replace existing files')
        tmp = output.with_name(output.name+'.tmp')
        try:
            with zipfile.ZipFile(tmp, 'x') as out:
                for member in entries:
                    out.writestr(copy.copy(member), src.read(member))
                for name, (data, executable) in added.items():
                    out.writestr(info(name, executable), data)
            with zipfile.ZipFile(tmp) as out:
                assert out.testzip() is None and set(out.namelist()) == names | added.keys()
                for member in entries:
                    assert out.read(member.filename) == src.read(member) and out.getinfo(member.filename).external_attr == member.external_attr
                for name, (data, executable) in added.items():
                    assert out.read(name) == data
                    if executable: assert out.getinfo(name).external_attr >> 16 & 0o111
            tmp.rename(output)
        finally:
            if tmp.exists(): tmp.unlink()
    print(f'Verified candidate {output.name}: {output.stat().st_size} bytes, sha256={hashlib.sha256(output.read_bytes()).hexdigest()}')
    print('All original files and permissions unchanged; requires normal sideload re-signing; no device test yet.')


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ('stock','angle','license','output'): p.add_argument(arg, type=Path)
    a=p.parse_args(); patch(a.stock,a.angle,a.license,a.output)
