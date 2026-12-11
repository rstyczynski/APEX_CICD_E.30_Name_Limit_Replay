"""Provision the E.30 learner app with the selected lab administrator."""

import os
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'E.29'))
from training_target import administrator, main, selected_endpoints

LOCAL_ENDPOINTS = {
    'service': '//127.0.0.1:1521/FREEPDB1',
    'ords': 'http://127.0.0.1:8080/ords/',
}
PODMAN = ['podman', '--connection', 'apex-cicd']


def local_podman(*arguments):
    try:
        return subprocess.run(
            [*PODMAN, *arguments], capture_output=True, text=True, check=True, timeout=15,
        ).stdout
    except (OSError, subprocess.SubprocessError):
        raise SystemExit(
            'Cannot read the build credential from the local Foundation lab. '
            'Start apex-db using the Foundation prerequisites and retry.'
        ) from None


def lab_administrator():
    route = os.environ.get('E30_DB_ROUTE', 'local-podman')
    if route == 'operator':
        return administrator()
    if route != 'local-podman' or selected_endpoints() != LOCAL_ENDPOINTS:
        raise SystemExit('Select E30_DB_ROUTE=operator for a separate training PDB.')
    if local_podman('port', 'apex-db', '1521/tcp').strip() != '127.0.0.1:1521':
        raise SystemExit('The Foundation database container must publish 127.0.0.1:1521.')

    # The Foundation installer mounts the same Podman secret used to build the DB.
    password = local_podman('exec', 'apex-db', 'cat', '/run/secrets/apex-db-password').rstrip('\r\n')
    if not password or '\r' in password or '\n' in password:
        raise SystemExit('The local Foundation database build credential is unavailable.')
    return {'user': 'SYS', 'password': password}


if __name__ == '__main__':
    main(schema='E30_LEARNER', app=830016, get_admin=lab_administrator)
