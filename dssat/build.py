"""Build the original DSSAT crop model for Windows from its official source.

    python dssat/build.py                              downloads the pinned compiler
    python dssat/build.py --compiler C:\\Strawberry\\c   uses a compiler you already have

Every download is fixed to one commit or checksum, listed in pins.json. The
program must reproduce expected.csv before it is packed into dist/.
"""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import urllib.request
import zipfile

HERE = Path(__file__).resolve().parent
PINS = json.loads((HERE / 'pins.json').read_text(encoding='utf-8'))
VERSION = PINS['version']
NAME = f'dssat-{VERSION}-windows-x64'
EXPERIMENT = 'UFGA8201.MZX'


def run(*command, **options):
    print('>', *command, flush=True)
    subprocess.run([str(part) for part in command], check=True, **options)


def output(*command):
    return subprocess.run([str(part) for part in command], check=True, capture_output=True, text=True).stdout


def digest(path):
    with open(path, 'rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def checkout(name, work):
    """Fetch one commit, and only the folders listed for it. Git verifies the content."""
    pin, folder = PINS['git'][name], work / name
    if not folder.exists():
        run('git', 'init', '-q', folder)
        git = 'git', '-C', folder
        run(*git, 'config', 'core.autocrlf', 'false')
        run(*git, 'remote', 'add', 'origin', pin['url'])
        if pin.get('only'):
            run(*git, 'sparse-checkout', 'set', '--no-cone', *pin['only'])
        run(*git, 'fetch', '-q', '--depth', '1', '--filter=blob:none', 'origin', pin['commit'])
        run(*git, 'checkout', '-q', 'FETCH_HEAD')
    found = output('git', '-C', folder, 'rev-parse', 'HEAD').strip()
    if found != pin['commit']:
        raise SystemExit(f'{name} is at {found}, expected {pin["commit"]}. Delete {folder} and try again.')
    return folder


def download_compiler(work):
    pin, folder = PINS['compiler'], work / 'compiler'
    if not (folder / 'c/bin/gfortran.exe').is_file():
        archive = work / 'compiler.zip'
        print('Downloading', pin['url'], flush=True)
        urllib.request.urlretrieve(pin['url'], archive)
        if digest(archive) != pin['sha256']:
            raise SystemExit('The compiler download does not match its checksum.')
        with zipfile.ZipFile(archive) as z:
            z.extractall(folder, [name for name in z.namelist() if name.startswith('c/')])
    return folder / 'c'


def compile_model(source, compiler, work):
    tools = compiler / 'bin'
    banner = output(tools / 'gfortran.exe', '--version').splitlines()[0]
    if PINS['compiler']['gfortran'] not in banner.split():
        raise SystemExit(f'Expected GNU Fortran {PINS["compiler"]["gfortran"]}, found: {banner}')
    env = dict(os.environ, PATH=f'{tools}{os.pathsep}{os.environ["PATH"]}')
    build = work / 'build'
    run(tools / 'cmake.exe', '-S', source, '-B', build, '-G', 'Ninja', '-DCMAKE_BUILD_TYPE=RELEASE',
        f'-DCMAKE_Fortran_COMPILER={(tools / "gfortran.exe").as_posix()}',
        f'-DCMAKE_MAKE_PROGRAM={(tools / "ninja.exe").as_posix()}', env=env)
    run(tools / 'cmake.exe', '--build', build, '-j', min(6, os.cpu_count() or 2), env=env)
    program = build / 'bin/dscsm048.exe'
    libraries = [line.split()[-1] for line in output(tools / 'objdump.exe', '-p', program).splitlines()
                 if 'DLL Name' in line]
    extra = [name for name in libraries if name != 'KERNEL32.dll' and not name.startswith('api-ms-win-crt-')]
    if extra:
        raise SystemExit(f'The program needs libraries that Windows does not have: {", ".join(extra)}')
    return program, banner


def collect(source, program, banner, licenses, folder):
    """The program, the model tables it reads, and every license that applies."""
    shutil.copytree(source / 'Data/Genotype', folder / 'Genotype')
    shutil.copytree(source / 'Data/StandardData', folder / 'StandardData')
    for pattern in ('*.CDE', 'MODEL.ERR', 'DSCSM048.CTR'):
        for path in (source / 'Data').glob(pattern):
            shutil.copy2(path, folder)
    shutil.copy2(program, folder)
    notices = folder / 'licenses'
    notices.mkdir()
    shutil.copy2(source / 'license.txt', notices / 'DSSAT.txt')
    for name in ('COPYING3', 'COPYING.RUNTIME', 'libquadmath/COPYING.LIB'):
        shutil.copy2(licenses['gcc'] / name, notices / ('GCC-' + Path(name).name + '.txt'))
    shutil.copy2(next(licenses['mingw'].rglob('COPYING.MinGW-w64-runtime.txt')), notices / 'MinGW-w64-runtime.txt')
    shutil.copy2(licenses['mingw'] / 'mingw-w64-libraries/winpthreads/COPYING', notices / 'MinGW-w64-winpthreads.txt')
    shutil.copy2(HERE / 'NOTICE.txt', folder)
    files = {p.relative_to(folder).as_posix(): digest(p) for p in sorted(folder.rglob('*')) if p.is_file()}
    record = dict(version=VERSION, source=PINS['git']['dssat'], compiler=banner, files=files)
    (folder / 'manifest.json').write_text(json.dumps(record, indent=2) + '\n', encoding='utf-8', newline='\n')


def summary(path):
    """Seasonal values by treatment. Treatment names hold spaces, so count columns from the right."""
    lines = path.read_text(encoding='latin1').splitlines()
    header = next(line for line in lines if line.startswith('@')).split()
    columns = header[header.index('SOIL_ID...') + 1:]
    return {row.split()[1]: dict(zip(columns, row.split()[-len(columns):], strict=True))
            for row in lines if row[:9].strip().isdigit()}


def check(package, source, examples, folder):
    """Run one maize experiment with the packed files and compare it with expected.csv."""
    folder.mkdir()
    for path in [*(package / 'Genotype').glob('MZCER048.*'), *(package / 'StandardData').iterdir(),
                 *package.glob('*.CDE'), package / 'DSCSM048.CTR', examples / 'Maize' / EXPERIMENT,
                 examples / 'Weather/UFGA8201.WTH', examples / 'Soil/SOIL.SOL']:
        shutil.copy2(path, folder)
    # Every folder in this profile becomes the current one, so nothing is read from C:\DSSAT48.
    lines = (source / 'Data/DSSATPRO.v48').read_text(encoding='ascii').splitlines()
    lines = [line[:4] + '  . ' + ' '.join(line.split()[3:]) if ' C: ' in line else line for line in lines]
    (folder / 'DSSATPRO.v48').write_text('\n'.join(lines) + '\n', encoding='ascii')
    result = subprocess.run([package / 'dscsm048.exe', 'A', EXPERIMENT], cwd=folder, stdin=subprocess.DEVNULL,
                            capture_output=True, timeout=300)
    if result.returncode or not (folder / 'Summary.OUT').is_file():
        error = folder / 'ERROR.OUT'
        raise SystemExit(error.read_text(encoding='latin1') if error.is_file() else result.stdout.decode('latin1'))
    label = 'Ver. ' + '.'.join(VERSION.split('.')[:3]) + f'.{int(VERSION.split(".")[3]):03d}'
    if label not in (folder / 'Summary.OUT').read_text(encoding='latin1'):
        raise SystemExit(f'The program does not report {label}.')
    found = summary(folder / 'Summary.OUT')
    with open(HERE / 'expected.csv', encoding='utf-8', newline='') as stream:
        expected = list(csv.DictReader(stream))
    wrong = [f'treatment {row["TRNO"]} {name}: expected {value}, found {found[row["TRNO"]][name]}'
             for row in expected for name, value in row.items()
             if name != 'TRNO' and float(found[row['TRNO']][name]) != float(value)]
    if wrong or len(found) != len(expected):
        raise SystemExit('Results changed.\n' + '\n'.join(wrong))
    print(f'{EXPERIMENT}: {len(found)} treatments match expected.csv')


def pack(folder, target):
    """Same files, same bytes: names are sorted and times are fixed."""
    with zipfile.ZipFile(target, 'w', zipfile.ZIP_DEFLATED) as z:
        for path in sorted(p for p in folder.rglob('*') if p.is_file()):
            info = zipfile.ZipInfo(path.relative_to(folder.parent).as_posix(), (2026, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, path.read_bytes())


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--compiler', type=Path, help='folder that contains bin/gfortran.exe')
    parser.add_argument('--work', type=Path, default=HERE.parent / 'build/dssat', help='folder for temporary files')
    parser.add_argument('--out', type=Path, default=HERE.parent / 'dist', help='folder for the finished files')
    args = parser.parse_args()
    work, out = args.work.resolve(), args.out.resolve()
    stage = work / 'package'
    if stage.exists():
        raise SystemExit(f'Delete {work} first, or choose another folder with --work.')
    work.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)

    source, examples, gcc, mingw = (checkout(name, work) for name in ('dssat', 'examples', 'gcc', 'mingw'))
    compiler = args.compiler.resolve() if args.compiler else download_compiler(work)
    program, banner = compile_model(source, compiler, work)
    package = stage / NAME
    package.mkdir(parents=True)
    collect(source, program, banner, dict(gcc=gcc, mingw=mingw), package)
    check(package, source, examples, work / 'check')

    pack(package, out / (NAME + '.zip'))
    # The license of libquadmath asks for its source, and for a way to rebuild the program with it.
    sources = stage / f'dssat-{VERSION}-sources'
    ignore = shutil.ignore_patterns('.git')
    shutil.copytree(source, sources / 'dssat-csm-os', ignore=ignore)
    shutil.copytree(gcc / 'libquadmath', sources / 'libquadmath', ignore=ignore)
    shutil.copytree(HERE, sources / 'build', ignore=shutil.ignore_patterns('__pycache__'))
    pack(sources, out / (sources.name + '.zip'))
    archives = [NAME + '.zip', sources.name + '.zip']
    (out / 'SHA256SUMS.txt').write_text(''.join(f'{digest(out / name)}  {name}\n' for name in archives),
                                        encoding='ascii', newline='\n')
    print((out / 'SHA256SUMS.txt').read_text())


if __name__ == '__main__':
    main()
