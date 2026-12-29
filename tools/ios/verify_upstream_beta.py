#!/usr/bin/env python3
"""Classify an existing FullDex IPA without launching or modifying it."""
import argparse
import hashlib
import json
import plistlib
import re
import zipfile
from pathlib import Path

TITLE_ID = '00040000001B5000'
KNOWN_SHA = '281c3ba81dd62e3da9f3da6f2d35198940c6c3fbbe8a83913b905ff3a3feba62'


def inspect(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    with zipfile.ZipFile(path) as z:
        if z.testzip() is not None:
            raise ValueError('IPA contains a corrupt member')
        names = z.namelist()
        if len(names) != len(set(names)):
            raise ValueError('IPA contains duplicate member names')
        apps = [n for n in names if re.fullmatch(r'Payload/[^/]+\.app/Info\.plist', n)]
        if len(apps) != 1:
            raise ValueError('Expected exactly one main app')
        prefix = apps[0][:-len('Info.plist')]
        info = plistlib.loads(z.read(apps[0]))
        versions = prefix + '3ds/VERSIONS.txt'
        profile = prefix + f'3ds/titles/{TITLE_ID}/profile.toml'
        metal = prefix + 'Frameworks/MoltenVK.framework/MoltenVK'
        game = prefix + f'Frameworks/omega_{TITLE_ID}.framework/omega_{TITLE_ID}'
        engine_metadata = z.read(versions).decode('utf-8', 'replace').strip() if versions in names else None
        return {'version': info.get('CFBundleShortVersionString'), 'bundle_id': info.get('CFBundleIdentifier'),
                'sha256': digest.hexdigest(), 'known_official_193': digest.hexdigest() == KNOWN_SHA,
                '3ds_engine_metadata': engine_metadata, 'moltenvk': metal in names,
                'ultra_sun_profile': profile in names, 'ultra_sun_aot_framework': game in names,
                '3ds_beta_packaged': bool(engine_metadata and metal in names and profile in names)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('ipa', type=Path)
    args = parser.parse_args()
    print(json.dumps(inspect(args.ipa), indent=2))


if __name__ == '__main__':
    main()
