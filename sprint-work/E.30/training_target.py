"""Provision the E.30 learner app with the selected lab administrator."""

import argparse
from contextlib import contextmanager
import fcntl
import os
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'E.29'))
from training_target import (administrator, identify_pdb, prepare, qualified_sqlcl, remove,
                             run_sql, selected_endpoints)

LOCAL_ENDPOINTS = {
    'service': '//127.0.0.1:1521/FREEPDB1',
    'ords': 'http://127.0.0.1:8080/ords/',
}


def platform_password(config_dir):
    dated_files = [
        path for path in config_dir.glob('apex-cicd-training-*-*/platform.env')
        if re.fullmatch(r'apex-cicd-training-\d{8}-\d{6}', path.parent.name) and path.is_file()
    ]
    state_file = max(dated_files, default=config_dir / 'apex-cicd-training/platform.env')
    try:
        lines = state_file.read_text().splitlines()
    except (OSError, UnicodeError):
        raise SystemExit(f'Cannot read the Foundation lab state file at {state_file}.') from None
    passwords = [line.partition('=')[2] for line in lines if line.startswith('ORACLE_PASSWORD=')]
    if len(passwords) != 1 or not passwords[0]:
        raise SystemExit(f'Expected one ORACLE_PASSWORD in {state_file}.')
    return passwords[0]


def lab_administrator():
    route = os.environ.get('E30_DB_ROUTE', 'local-podman')
    if route == 'operator':
        return administrator()
    if route != 'local-podman' or selected_endpoints() != LOCAL_ENDPOINTS:
        raise SystemExit('Select E30_DB_ROUTE=operator for a separate training PDB.')
    password = platform_password(Path.home() / '.config')
    return {'user': 'SYS', 'password': password}


ROOT = Path(__file__).resolve().parents[2]
SLOT = re.compile(r'E30_RUN_(8301[0-9]{2})')
LEGACY_SCHEMA, LEGACY_APP = 'E30_LEARNER', 830016
COLLISION = re.compile(r'ORA-(?:20401|20402|01920):')


def recorded_target(private):
    targets = []
    for marker in private.glob('E30_*.owned'):
        if marker.is_symlink() or not marker.is_file():
            raise SystemExit('Invalid E.30 target ownership record')
        match = SLOT.fullmatch(marker.stem)
        if match:
            targets.append((marker.stem, int(match[1])))
        elif marker.stem == LEGACY_SCHEMA:
            targets.append((LEGACY_SCHEMA, LEGACY_APP))
    if len(targets) > 1:
        raise SystemExit('Multiple E.30 ownership records found in this exercise folder')
    return targets[0] if targets else None


@contextmanager
def exercise_lock(work):
    if not work.is_dir():
        raise SystemExit('Select an existing exercise folder')
    private = work / 'private'
    private.mkdir(mode=0o700, exist_ok=True)
    if private.is_symlink() or not private.is_dir():
        raise SystemExit('Select an exercise folder with a private directory')
    fd = os.open(private / 'e30-target.lock', os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'r+') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        yield private


def available_slots(toolchain, target, admin):
    sql = """select 'E30_SLOT=' || slots.app_id
  from (select 830099 + level app_id from dual connect by level <= 100) slots
  where not exists (select 1 from dba_users where username = 'E30_RUN_' || slots.app_id)
    and not exists (select 1 from apex_applications where application_id = slots.app_id)
  order by dbms_random.value;
"""
    output = run_sql(toolchain, target, admin, sql, 'E30_SLOTS_CHECKED', sysdba=True)
    return [int(app) for app in re.findall(r'^\s*E30_SLOT=(8301[0-9]{2})\s*$', output, re.M)]


def prepare_exercise(work, private, endpoints, toolchain, admin):
    if recorded_target(private):
        raise SystemExit('This exercise already has an E.30 target. Reopen its saved connection.')
    mapping = private / 'e30-mapping.properties'
    url_file = private / 'e30-app-url'
    if any(path.exists() or path.is_symlink() for path in (mapping, url_file)):
        raise SystemExit('This exercise folder already has an E.30 mapping or app URL')
    target = identify_pdb(toolchain, endpoints, admin)
    for app in available_slots(toolchain, target, admin):
        schema = f'E30_RUN_{app}'
        try:
            prepare(work, endpoints, schema, app, get_admin=lambda: admin)
        except SystemExit as error:
            if recorded_target(private) or not COLLISION.search(str(error)):
                raise
            continue
        with mapping.open('x') as output:
            output.write(f'apex.829001.schema:{schema}\napex.829001.workspace:E1_DEV_C\n'
                         f'apex.829001.appId:{app}\napex.829001.alias:E30-RUN-{app}\n')
        url = f'{endpoints["ords"]}f?p={app}:1'
        with url_file.open('x') as output:
            output.write(url + '\n')
        print(f'APEX app after deployment: {url}')
        return
    raise SystemExit('No free E.30 app slots in this PDB. Clean up a finished exercise and retry.')


def run():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('prepare', 'remove'))
    parser.add_argument('work', type=Path)
    args = parser.parse_args()
    os.umask(0o077)
    endpoints = selected_endpoints()
    toolchain = qualified_sqlcl(ROOT, from_path=True)
    with exercise_lock(args.work) as private:
        if args.action == 'prepare':
            print(f'Oracle service: {endpoints["service"]}')
            prepare_exercise(args.work, private, endpoints, toolchain, lab_administrator())
        else:
            target = recorded_target(private)
            if not target:
                raise SystemExit('No E.30 ownership record found in this exercise folder')
            remove(args.work, endpoints, *target, get_admin=lab_administrator)


if __name__ == '__main__':
    run()
