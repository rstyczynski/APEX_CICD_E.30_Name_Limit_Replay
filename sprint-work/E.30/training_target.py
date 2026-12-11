"""Provision the E.30 learner app with the selected lab administrator."""

import os
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'E.29'))
from training_target import (
    administrator, check_ords, main, remove_target, selected_endpoints,
)

SCHEMA = 'E30_LEARNER'
APP = 830016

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


def local_route():
    return os.environ.get('E30_DB_ROUTE', 'local-podman') == 'local-podman'


def lab_administrator():
    route = os.environ.get('E30_DB_ROUTE', 'local-podman')
    if route == 'operator':
        return administrator()
    if route != 'local-podman' or selected_endpoints() != LOCAL_ENDPOINTS:
        raise SystemExit('Select E30_DB_ROUTE=operator for a separate training PDB.')
    password = platform_password(Path.home() / '.config')
    return {'user': 'SYS', 'password': password}


def restart_local_target(toolchain, target, admin):
    endpoints = {key: target[key] for key in LOCAL_ENDPOINTS}
    if (not local_route()
            or endpoints != LOCAL_ENDPOINTS or target['pdb'] != 'FREEPDB1'):
        raise SystemExit('restart-local requires the local Podman training database.')

    check_ords(target)
    guard = Path(__file__).with_name('check-local-restart.sql').read_text()
    remove_target(toolchain, target, admin, SCHEMA, APP, guard)


if __name__ == '__main__':
    try:
        main(schema=SCHEMA, app=APP, get_admin=lab_administrator,
             restart_local=restart_local_target if local_route() else None)
    except SystemExit as error:
        if local_route() and re.search(r'ORA-2040[12]:', str(error)):
            raise SystemExit(
                'The local E.30 target already exists. To start over, use restart-local '
                'in the setup command from a fresh receiver. It deletes the previous '
                'E.30 app and data. To resume, use the saved connection in the original receiver.'
            ) from None
        raise
