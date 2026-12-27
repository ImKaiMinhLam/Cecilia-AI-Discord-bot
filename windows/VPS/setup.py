"""Prepare a per-user command-only bot on Linux x86-64. Does not start it."""
from pathlib import Path
import getpass, hashlib, os, platform, re, shutil, subprocess, sys, tempfile, urllib.request

BASE=Path(__file__).resolve().parent
CONFIG=Path.home()/'.config/cecilia'
NODE='node-v24.24.0-linux-x64.tar.xz'
DIGEST='e18f625c59096773a08eabc889e41a9b44a265478ca3ad36441b66f8216dde17'


def run(*args):
    subprocess.run(args,check=True,cwd=BASE/'Discord')


def install():
    if platform.machine()!='x86_64' or BASE!=Path.home()/'cecilia':
        sys.exit('Use ~/cecilia on Linux x86-64')
    node=BASE/'node'
    if not (node/'bin/node').exists():
        with tempfile.TemporaryDirectory(dir=BASE) as temp:
            archive=Path(temp)/NODE
            urllib.request.urlretrieve('https://nodejs.org/dist/v24.24.0/'+NODE,archive)
            with archive.open('rb') as stream:
                if hashlib.file_digest(stream,'sha256').hexdigest()!=DIGEST:
                    sys.exit('Node SHA256 mismatch')
            unpacked=Path(temp)/'node'
            unpacked.mkdir()
            run('tar','-xJf',archive,'--strip-components=1','-C',unpacked)
            unpacked.rename(node)
    os.environ['PATH']=str(node/'bin')+':'+os.environ['PATH']
    os.environ['NODE_OPTIONS']='--max-old-space-size=96'
    run('npm','ci','--ignore-scripts','--omit=dev','--no-fund','--no-audit','--maxsockets=2')
    run(sys.executable,'-m','venv',BASE/'.venv')
    python=BASE/'.venv/bin/python3'
    run(python,'-m','pip','install','--no-cache-dir','--only-binary=:all:',
        'certifi','beautifulsoup4','pillow','av>=14,<20')
    os.environ['APPDATA']=str(Path.home()/'.local/share/cecilia')
    os.environ['CECILIA_COMMANDS_ONLY']='1'
    run('node','bot.js','--test')
    run(python,'-c','import av, PIL, bs4, certifi')
    units=Path.home()/'.config/systemd/user'
    units.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(BASE/'cecilia.service',units/'cecilia.service')
    run('systemctl','--user','daemon-reload')
    print('Installed. Service not started.')


def configure():
    owner=input('Discord owner ID: ').strip()
    token=getpass.getpass('Discord Bot Token: ').strip()
    if not re.fullmatch(r'[0-9]{17,20}',owner) or not re.fullmatch(r'[a-zA-Z0-9_.-]{30,200}',token):
        sys.exit('Invalid input')
    os.umask(0o077)
    CONFIG.mkdir(parents=True,exist_ok=True)
    with (CONFIG/'discord-token').open('x') as f:
        f.write(token)
    (CONFIG/'owner.env').write_text('DISCORD_OWNER_ID='+owner+'\n')
    print('Configured. Stop the Windows bot before starting this service.')


if __name__=='__main__':
    if sys.platform!='linux' or os.geteuid()==0:
        sys.exit('Use an unprivileged Linux account')
    if sys.argv[1:]==['install']:
        install()
    elif sys.argv[1:]==['configure']:
        configure()
    else:
        sys.exit('Use install or configure')
