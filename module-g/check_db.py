"""Run the module V SQL fixture in a disposable local-only PostgreSQL 18 cluster."""
from hashlib import sha256
from pathlib import Path
import os
import secrets
import shutil
import socket
import subprocess
import tempfile

BASE = Path(__file__).resolve().parents[1] / 'module-v'


def check():
    files = [BASE / name for name in ('schema.sql', 'check.sql')]
    files.extend(Path(__file__).with_name(s) for s in ('boundaries.sql', 'maxim.sql'))
    if not all(p.is_file() for p in files):
        raise SystemExit('Run from the full main checkout with module-v/*.sql.')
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
    for path in files:
        print(path.name, sha256(path.read_bytes().replace(b'\r\n', b'\n')).hexdigest())
    with socket.socket() as s:
        s.bind(('127.0.0.1', 0))
        port = str(s.getsockname()[1])
    with tempfile.TemporaryDirectory(prefix='projectim-g-') as name:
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
            cli = ('psql', '-X', '-w', '-p', port, '-h', '127.0.0.1', '-U',
                   'pilot_check', '-d', 'postgres', '-v', 'ON_ERROR_STOP=1', '-A', '-t')
            run(*cli, '-f', str(files[0]))
            log = run(*cli, '-f', str(files[1]))
            for expected in ('OK', 'ROLLBACK', '2|accepted|6', '2|retry|1',
                             '4|2026-2|У00 · Учебный проект|Тестировщик|5',
                             '4|2027-1|П01 · Сервис импорта|Разработчик|1'):
                if expected not in log.splitlines():
                    raise RuntimeError(f'Missing {expected}\n{log[-1800:]}')
            if '1|27|2027-05-25 15:10:00+06|2027-05-25 15:25:00+06' not in log:
                raise RuntimeError('Check release and receipt time\n' + log[-1600:])
            if run(*cli, '-c', 'SELECT count(*) FROM pilot.participation').strip() != '0':
                raise RuntimeError('Fixture rows persisted.')
            # Keep the original run intact. Repeat the fixture in a new transaction
            # with edge cases just before its final rollback.
            base = files[1].read_text(encoding='utf-8-sig').rstrip()
            if not base.endswith('ROLLBACK;'):
                raise RuntimeError('Unexpected fixture ending.')
            ext = tmp / 'boundary_run.sql'
            ext.write_text(base[:-9] + files[2].read_text(encoding='utf-8-sig') +
                           '\nROLLBACK;\n', encoding='utf-8')
            extra = run(*cli, '-f', str(ext))
            if 'G OK |' not in extra or 'ROLLBACK' not in extra.splitlines():
                raise RuntimeError('Edge tests did not finish.')
            if run(*cli, '-c', 'SELECT count(*) FROM pilot.participation').strip() != '0':
                raise RuntimeError('Edge test rows persisted.')
            # The independent fixture uses its own small roster. Never combine
            # its rows with the 39-entry scenario or reuse a non-empty database.
            separate = run(*cli, '-f', str(files[3])).splitlines()
            for marker in ('M01 OK', 'M02 OK', 'M03 OK', 'M04 OK', 'ROLLBACK'):
                if separate.count(marker) != 1:
                    raise RuntimeError(f'Additional test missing: {marker}')
            if separate[-1] != '0' or run(*cli, '-c', 'SELECT count(*) FROM pilot.participation').strip() != '0':
                raise RuntimeError('Additional test rows persisted.')
            print(' | '.join(s for s in separate if s.startswith('M') and s.endswith(' OK')))
            print(next(x for x in extra.splitlines() if x.startswith('G OK |')))
            print('\n'.join(x for x in log.splitlines() if '|' in x or x == 'OK'))
            print('ROLLBACK verified: pilot.participation = 0')
        finally:
            env.pop('PGPASSWORD', None)
            if (Path(data) / 'postmaster.pid').exists():
                run('pg_ctl', '-D', data, '-m', 'fast', '-w', 'stop')


if __name__ == '__main__':
    check()
