"""Build and test the Windows distribution from a clean checkout."""
import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]


def require(condition, message):
    if not condition:
        raise SystemExit(message)


def build(version, preview):
    os.chdir(ROOT)
    require(re.fullmatch(r'(?:0|[1-9]\d*)(?:\.(?:0|[1-9]\d*)){2}', version, re.ASCII),
            'Enter a version such as 1.8.22 without v')
    app = Path('local.py').read_text(encoding='utf8')
    require(re.search(r"""root\.title\(['"]SubForge """ + re.escape(version) + r'\s+\|', app),
            'Version does not match the main window')
    pdf = Path(f'SubForge-{version}-Guide.pdf')
    require(pdf.is_file() and pdf.read_bytes().startswith(b'%PDF-'), 'Missing versioned PDF')
    for file in ['docs/INSTALL.md', 'docs/USER-GUIDE.md']:
        require(version in Path(file).read_text(encoding='utf8')[:200], f'Update {file}')
    history = Path('CHANGELOG.md').read_text(encoding='utf8')
    parts = re.split(r'^## ', history, flags=re.M)
    require(len(parts)>1 and parts[1].startswith(version+' '), 'Update the top changelog entry')
    body = parts[1].partition('\n')[2].strip()
    body = re.sub(r'^\[Download [^\n]+\n+', '', body)
    repo = os.environ.get('GITHUB_REPOSITORY', 'EvelK1203/SubForge')
    ref = os.environ.get('GITHUB_SHA', 'main')
    body = body.replace('](docs/', f'](https://github.com/{repo}/blob/{ref}/docs/')
    require(body.strip(), 'Empty release notes')
    prefix = f'SubForge-{version}' + ('-preview' if preview else '')
    out = Path('dist')
    out.mkdir(exist_ok=False)
    package = out / f'{prefix}-Windows.zip'
    files = subprocess.check_output(['git','ls-files','-z']).decode().strip('\0').split('\0')
    required = {'Start.cmd','local.py','LICENSE','NOTICE','tests/test_preflight.py',
                'THIRD_PARTY_NOTICES.md','docs/USER-GUIDE.md',pdf.name}
    included = set()
    with ZipFile(package, 'w', ZIP_DEFLATED) as z:
        for name in sorted(files):
            path = Path(name)
            if path.parts[0] in ('.github','tools') or name=='.gitignore':
                continue
            if path.suffix.lower()=='.pdf' and path!=pdf:
                continue
            require(path.is_file() and not path.is_symlink(), f'Unexpected file {name}')
            allowed = (name in ('LICENSE','NOTICE','releases.json','README.txt','TESTS.txt')
                       or path.suffix in ('.py','.cmd','.md') or path==pdf
                       or (path.parts[0]=='assets' and path.suffix=='.png')
                       or path.parts[0]=='vendor')
            require(allowed, f'Unexpected distribution file {name}')
            z.write(path, prefix+'/'+name)
            included.add(name)
    require(required <= included, f'Missing files {required-included}')
    with tempfile.TemporaryDirectory() as tmp, ZipFile(package) as z:
        require(z.testzip() is None, 'ZIP verification failed')
        z.extractall(tmp)
        subprocess.run([sys.executable, '-m','unittest','discover','-s','tests'],
                       cwd=Path(tmp)/prefix, check=True)
    shutil.copyfile(pdf, out/pdf.name)
    with (out/'SHA256SUMS.txt').open('w', encoding='ascii', newline='\n') as hashes:
        for path in (package, out/pdf.name):
            print(hashlib.sha256(path.read_bytes()).hexdigest(), path.name, sep='  ', file=hashes)
    notes = f'Download **{package.name}** below. Extract the complete ZIP and open **Start.cmd**. The PDF is included.\n\n'
    Path('release-notes.md').write_text(notes+body+'\n', encoding='utf8')
    print(f'Validated {package} with {len(included)} files')


if __name__ == '__main__':
    build(sys.argv[1], os.environ.get('PREVIEW')=='true')
