"""Extraction/MotW integration checks with harmless text files only.

Run after building zgx/zg.csproj; ZG_TEST_APP can select another build.
On non-Windows, check normal extraction and absence of colon-named ADS files.
"""
import bz2
import gzip
import io
import lzma
import os
import pathlib
import subprocess
import tarfile
import tempfile
import zipfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
APP = pathlib.Path(os.environ.get('ZG_TEST_APP', ROOT / 'bin/Debug/net10.0/zg.dll')).resolve()
LAUNCH = ['dotnet', str(APP)] if APP.suffix.lower() == '.dll' else [str(APP)]
checks = 0


def run(*args, code=0):
    global checks
    result = subprocess.run([*LAUNCH, *map(str, args), '--silent'], capture_output=True, timeout=90)
    assert result.returncode == code, (args, result.returncode, result.stdout, result.stderr)
    checks += 1
    return result


def zone(path, value):
    pathlib.Path(str(path) + ':Zone.Identifier').write_text(value, encoding='utf-8')


def read_zone(path):
    ads = pathlib.Path(str(path) + ':Zone.Identifier')
    return ads.read_text(encoding='utf-8') if ads.exists() else None


def ar_member(name, content):
    return (f'{name + "/":<16}{0:<12}{0:<6}{0:<6}{"100644":<8}{len(content):<10}`\n'.encode()
            + content + (b'\n' if len(content) % 2 else b''))


with tempfile.TemporaryDirectory(prefix='zg-motw-integration-') as folder:
    work = pathlib.Path(folder)
    content = b'harmless extraction regression\n'
    source = work / 'source.txt'
    source.write_bytes(content)
    archives = []
    archive = work / 'sample.zip'
    with zipfile.ZipFile(archive, 'w') as z:
        z.writestr('folder/source.txt', content)
    archives.append((archive, 'folder/source.txt'))
    for suffix, mode in [('tar', 'w'), ('tar.gz', 'w:gz'), ('tar.bz2', 'w:bz2'), ('tar.xz', 'w:xz')]:
        archive = work / ('sample.' + suffix)
        with tarfile.open(archive, mode) as t:
            entry = tarfile.TarInfo('folder/source.txt')
            entry.size = len(content)
            t.addfile(entry, io.BytesIO(content))
        archives.append((archive, 'folder/source.txt'))
    for suffix, compress in [('gz', gzip.compress), ('bz2', bz2.compress), ('xz', lzma.compress)]:
        archive = work / ('stream.' + suffix)
        if suffix == 'gz':
            packed = io.BytesIO()
            with gzip.GzipFile(filename='stream', fileobj=packed, mode='wb') as g:
                g.write(content)
            archive.write_bytes(packed.getvalue())
        else:
            archive.write_bytes(compress(content))
        archives.append((archive, 'stream'))
    archive = work / 'sample.deb'
    archive.write_bytes(b'!<arch>\n' + ar_member('source.txt', content))
    archives.append((archive, 'source.txt'))
    if os.name == 'nt':
        for suffix in ['7z', 'cab', 'sqx']:
            archive = work / ('native.' + suffix)
            run('-add', archive, '+' + str(source))
            archives.append((archive, 'source.txt'))
        # WIM exercises the native 7-Zip extraction route on Windows.
        archive = work / 'native.wim'
        engine = ROOT / 'Libs/64bit/7z.exe'
        result = subprocess.run([str(engine), 'a', str(archive), str(source)], capture_output=True, timeout=90)
        assert result.returncode == 0, (result.stdout, result.stderr)
        archives.append((archive, 'source.txt'))

    for index, (archive, member) in enumerate(archives):
        local = work / f'local-{index}'
        run('-extract', archive, local, 'O0')
        assert (local / member).read_bytes() == content
        assert read_zone(local / member) is None
        if os.name != 'nt':
            zone(archive, '[ZoneTransfer]\nZoneId=3\n')
        for id in [3, 4]:
            tag = f'[ZoneTransfer]\nZoneId={id}\nHostUrl=https://example.test/a.zip\nReferrerUrl=https://example.test/\n'
            if os.name == 'nt':
                zone(archive, tag)
            out = work / f'zone-{index}-{id}'
            run('-extract', archive, out, 'O0')
            extracted = out / member
            assert extracted.read_bytes() == content
            assert read_zone(extracted) == (tag if os.name == 'nt' else None), (archive, read_zone(extracted))
            disabled = work / f'disabled-{index}-{id}'
            result = run('-extract', archive, disabled, 'O0', 'M0')
            assert b'M0' in result.stderr, result.stderr
            assert (disabled / member).read_bytes() == content
            assert read_zone(disabled / member) is None
            run('-extract', archive, disabled, 'O0', 'M1')
            assert read_zone(disabled / member) == (tag if os.name == 'nt' else None)
            # Skipped files, including their existing tags, must be untouched.
            extracted.write_bytes(b'keep existing')
            if os.name == 'nt':
                zone(extracted, tag)
            run('-extract', archive, out, 'O1', 'M0')
            assert extracted.read_bytes() == b'keep existing'
            assert read_zone(extracted) == (tag if os.name == 'nt' else None)
            assert not list(out.rglob('.zgx-*.tmp'))
        print('Passed:', archive.name)

    nested = work / 'outer.zip'
    inner_bytes = io.BytesIO()
    with zipfile.ZipFile(inner_bytes, 'w') as z:
        z.writestr('inner.txt', content)
    with zipfile.ZipFile(nested, 'w') as z:
        z.writestr('inner.zip', inner_bytes.getvalue())
    tag = '[ZoneTransfer]\nZoneId=3\n'
    if os.name == 'nt':
        zone(nested, tag)
    run('-extract', nested, work / 'nested', 'O0')
    run('-extract', work / 'nested/inner.zip', work / 'nested-final', 'O0')
    assert (work / 'nested-final/inner.txt').read_bytes() == content
    assert read_zone(work / 'nested-final/inner.txt') == (tag if os.name == 'nt' else None)
    run('-extract', nested, work / 'invalid', 'M2', code=2)
    options = work / 'options.txt'
    options.write_text('M0\n', encoding='utf-8')
    run('-extract', nested, work / 'from-list', '@' + str(options))
    assert read_zone(work / 'from-list/inner.zip') is None
    run('-x', nested, work / 'alias', 'M1')
    assert read_zone(work / 'alias/inner.zip') == (tag if os.name == 'nt' else None)
    if os.name == 'nt':
        import ctypes
        from ctypes import wintypes
        kernel = ctypes.WinDLL('kernel32', use_last_error=True)
        kernel.CreateFileW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD,
                                      ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]
        kernel.CreateFileW.restype = wintypes.HANDLE
        kernel.CloseHandle.argtypes = [wintypes.HANDLE]
        handle = kernel.CreateFileW(str(nested) + ':Zone.Identifier', 0x80000000, 0, None, 3, 0, None)
        assert handle != ctypes.c_void_p(-1).value, ctypes.get_last_error()
        try:
            run('-extract', nested, work / 'locked-origin', 'O0', code=30)
            assert not (work / 'locked-origin').exists()
            # An explicit opt-out must bypass inheritance, even with an unreadable origin.
            run('-extract', nested, work / 'locked-optout', 'O0', 'M0')
            assert read_zone(work / 'locked-optout/inner.zip') is None
        finally:
            kernel.CloseHandle(handle)

print(f'MotW integration: {checks} commands passed across {len(archives)} formats.')
