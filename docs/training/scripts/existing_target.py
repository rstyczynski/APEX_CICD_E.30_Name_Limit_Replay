"""Use a trainee's disposable Oracle PDB through explicit loopback endpoints."""

import json
from getpass import getpass
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory


ROOT = Path(__file__).resolve().parents[3]
TARGET_ENV = 'APEX_TRAINING_TARGET'
SQLCL_BUILD = '25.4.1.022.0618'
SQLCL_RELEASE = '25.4.1.0'
IDENTIFIER = r'[A-Z][A-Z0-9_]{0,29}'
DB_ERRORS = r'(?im)^\s*(?:ORA-|PLS-|SP2-|Error(?:\s|:)|Not connected|Warning:.*compilation)'
ENDPOINTS = {
    'service': r'//127\.0\.0\.1:([1-9][0-9]{0,4})/[A-Za-z0-9][A-Za-z0-9._-]*',
    'ords': r'http://127\.0\.0\.1:([1-9][0-9]{0,4})/ords/',
}


def validate_endpoints(target):
    for key, pattern in ENDPOINTS.items():
        value = target.get(key)
        match = re.fullmatch(pattern, value) if isinstance(value, str) else None
        if not match or int(match[1]) > 65535:
            raise SystemExit('Use loopback Oracle and ORDS endpoints with valid local ports')


def configured_target():
    if TARGET_ENV not in os.environ:
        return None
    try:
        target = json.loads(Path(os.environ[TARGET_ENV]).read_text())
    except (OSError, ValueError):
        raise SystemExit(f'Cannot read {TARGET_ENV}; select the existing database configuration') from None
    if not isinstance(target, dict) or target.keys() != {'service', 'ords', 'database', 'pdb'} or any(
        not isinstance(target[key], str) or not re.fullmatch(IDENTIFIER, target[key])
        for key in ('database', 'pdb')
    ):
        raise SystemExit('Supply Oracle and ORDS endpoints and uppercase database and PDB names')
    validate_endpoints(target)
    if target['pdb'] in {'CDB_ROOT', 'PDB_SEED'}:
        raise SystemExit('Select a disposable PDB')
    return target


def identity_sql(target, user):
    return f"""begin
  if nvl(upper(sys_context('USERENV','DB_UNIQUE_NAME')), '-') <> '{target['database']}'
    or nvl(upper(sys_context('USERENV','CON_NAME')), '-') <> '{target['pdb']}'
    or nvl(sys_context('USERENV','SESSION_USER'), '-') <> '{user}'
  then raise_application_error(-20440, 'Unexpected training database, PDB or user'); end if;
end;
/
"""


def connection_sql(target, account, sysdba=False, *, save_as=None, verify_identity=True):
    user, password = account['user'], account['password']
    if not re.fullmatch(IDENTIFIER, user) or not re.fullmatch(r'[^"\r\n\x00]+', password):
        raise SystemExit('Invalid SQLcl training account')
    privilege = ' as sysdba' if sysdba else ''
    if save_as is not None and (sysdba or not re.fullmatch(r'[a-z][a-z0-9_]*', save_as)):
        raise SystemExit('Use a valid saved exercise connection name')
    save = f'-save {save_as} -savepwd ' if save_as is not None else ''
    connect = f'connect {save}{user}/"{password}"@{target["service"]}{privilege}\n'
    return connect + (identity_sql(target, user) if verify_identity else '')


def verify_binding(target, private):
    if target != private.get('existing_target'):
        raise SystemExit('The role input belongs to a different training database route')


def administrator():
    if not sys.stdin.isatty():
        raise SystemExit('Use a private interactive terminal for the PDB administrator prompt')
    return {'user': 'SYS', 'password': getpass('Training PDB SYS password: ')}


def qualified_sqlcl(project=None, *, from_path=False):
    if project is not None:
        try:
            version = json.loads((project / '.dbtools/project.config.json').read_text())['sqlcl']['version']
        except (OSError, ValueError, TypeError, KeyError):
            raise SystemExit('Cannot read the selected SQLcl project version') from None
        if version != SQLCL_RELEASE:
            raise SystemExit(f'Selected project must require SQLcl {SQLCL_RELEASE}')
    tools = Path(os.environ.get('E29_PREPARED_TOOLS', ROOT / '.local-apex/tools')).resolve()
    tool = shutil.which('sql') if from_path else tools / f'sqlcl-{SQLCL_BUILD}/sqlcl/bin/sql'
    if not tool:
        raise SystemExit('Put the pinned SQLcl on PATH before selecting a training database')
    env = os.environ.copy()
    env['JAVA_HOME'] = os.environ.get('JAVA_HOME') or str(tools / 'jdk-21.0.12.1+1/Contents/Home')
    for key in ('JAVA_TOOL_OPTIONS', 'JDK_JAVA_OPTIONS', '_JAVA_OPTIONS', 'SQLPATH'):
        env.pop(key, None)
    result = subprocess.run([str(tool), '-version'], env=env, text=True, capture_output=True, timeout=30)
    if result.returncode or not all(value in result.stdout for value in (SQLCL_RELEASE, SQLCL_BUILD)):
        raise SystemExit(f'Expected SQLcl {SQLCL_RELEASE} build {SQLCL_BUILD}')
    return tool, env


def run_sql(toolchain, target, account, sql, marker, *, sysdba=False, cwd=None, redact=(),
            sqlcl_home=None, save_as=None, verify_identity=True):
    tool, env = toolchain
    with TemporaryDirectory(prefix='foundation-target-') as home:
        script = Path(home) / 'invoke.sql'
        script.touch(mode=0o600)
        script.write_text(
            'set echo off verify off define off\n'
            'whenever sqlerror exit failure rollback\nwhenever oserror exit failure rollback\n'
            + connection_sql(target, account, sysdba, save_as=save_as, verify_identity=verify_identity) + sql
            + f'\nprompt {marker}\nexit success\n'
        )
        try:
            result = subprocess.run(
                [str(tool), '-nohistory', '-noupdates', '-home', str(sqlcl_home or home),
                 '-S', '-L', '/nolog', '@' + str(script)],
                env=env, cwd=cwd or home, text=True, capture_output=True, timeout=90,
            )
        except subprocess.TimeoutExpired:
            raise SystemExit('Training SQLcl operation timed out; inspect the selected PDB before retrying') from None
    output = result.stdout + result.stderr
    for secret in (account['password'], *redact):
        output = output.replace(secret, '[REDACTED]')
    if result.returncode or marker not in output.split() or re.search(DB_ERRORS, output):
        raise SystemExit(output.strip() or 'Oracle refused the training operation')
    return output


def check_apex(toolchain, target, admin):
    sql = """declare
  matches number;
begin
  select count(*) into matches from apex_release where version_no like '24.2.%';
  if matches <> 1 then raise_application_error(-20441, 'Expected APEX 24.2'); end if;
  select count(*) into matches from apex_workspace_apex_users
    where workspace_name = 'E1_DEV_C' and user_name = 'LAB_USER'
    and is_admin = 'No' and is_application_developer = 'No' and account_locked = 'No';
  if matches <> 1 then raise_application_error(-20442, 'Expected an unlocked ordinary LAB_USER'); end if;
end;
/
"""
    run_sql(toolchain, target, admin, sql, 'APEX_TRAINING_WORKSPACE_READY', sysdba=True)

    check_ords(target)


def check_ords(target):
    subprocess.run(
        ['curl', '-fsS', '--noproxy', '127.0.0.1', '--max-time', '10', '-o', os.devnull, target['ords']],
        check=True,
    )


if __name__ == '__main__':
    target = configured_target()
    if target is None:
        raise SystemExit(f'Set {TARGET_ENV} to the existing database configuration')
    check_apex(qualified_sqlcl(), target, administrator())
    print(f'SQLcl {SQLCL_RELEASE} build {SQLCL_BUILD}\nAPEX_TRAINING_LAB_READY')
