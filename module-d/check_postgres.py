"""Запуск веб-тестов в одноразовом локальном кластере PostgreSQL 18."""
import os
from pathlib import Path
import secrets
import socket
import shutil
import subprocess
import sys
import tempfile


def check():
    # The test must never connect to the user's database, profile or service.
    env = {k: v for k, v in os.environ.items() if not k.startswith('PG')}
    env.update(PGCLIENTENCODING='UTF8', LC_MESSAGES='C')
    for exe in ('initdb', 'pg_ctl', 'psql'):
        if not shutil.which(exe):
            raise SystemExit(f'Add the PostgreSQL 18 bin directory to PATH ({exe}).')
        label = subprocess.check_output([exe, '--version'], env=env).decode('ascii', 'replace').strip()
        if ' 18.' not in label:
            raise SystemExit(f'Expected version 18, found {label}')
        print(label)
    with socket.socket() as s:
        s.bind(('127.0.0.1', 0))
        port = str(s.getsockname()[1])
    with tempfile.TemporaryDirectory(prefix='epc-test-') as name:
        tmp = Path(name)
        data = str(tmp / 'cluster')
        auth = tmp / 'pass'
        secret = secrets.token_hex(24)
        auth.write_text(secret + '\n', encoding='ascii')
        if os.name != 'nt':
            auth.chmod(0o600)

        def run(*cmd):
            res = subprocess.run(cmd, env=env, cwd=tmp, stdout=subprocess.PIPE,
                                 stderr=subprocess.STDOUT, timeout=100)
            log = res.stdout.decode('utf-8', 'replace')
            if res.returncode:
                raise RuntimeError(log[-1800:])
            return log

        run('initdb', '-D', data, '-U', 'pilot_check', '-A', 'scram-sha-256',
            '--pwfile', str(auth), '-E', 'UTF8', '--locale=C')
        auth.unlink()
        try:
            # A server on Windows may retain a pipe opened by pg_ctl.
            # Do not let the parent wait for EOF until PostgreSQL exits.
            subprocess.run(['pg_ctl', '-D', data, '-l', str(tmp / 'server.log'), '-o',
                            f'-p {port} -h 127.0.0.1', '-w', 'start'], cwd=tmp, env=env,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                           stdin=subprocess.DEVNULL, check=True, timeout=90)
            env.update(PGPASSWORD=secret)

            env.update(DATABASE_URL=f"postgresql://pilot_check:{secret}@127.0.0.1:{port}/postgres",
                       APP_DATA=str(tmp / "api"), PYTHONUTF8="1")
            for key in ("REGISTRY_CSV","S3_BUCKET","S3_ENDPOINT"):
                env.pop(key,None)
            subprocess.run([sys.executable,"-m","unittest","-q"],cwd=Path(__file__).parent,env=env,check=True)
            print("PostgreSQL 18 API OK")
        finally:
            env.pop('PGPASSWORD', None)
            if (Path(data) / 'postmaster.pid').exists():
                run('pg_ctl', '-D', data, '-m', 'fast', '-w', 'stop')


if __name__ == '__main__':
    check()
