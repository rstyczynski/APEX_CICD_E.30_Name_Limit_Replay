# Read-only checks used around the native SQLcl commands in E.29.

e29_check_project() {
  local version
  python3 - <<'PYTHON' || return 1
import json
from pathlib import Path

metadata = json.loads(Path(".dbtools/project.config.json").read_text())
version = metadata["sqlcl"]["version"]
if version != "25.4.1.0":
    raise SystemExit(f"Expected SQLcl 25.4.1.0 in project metadata, got {version}")
PYTHON
  version=$(sql -noupdates -version) || return 1
  printf '%s\n' "$version"
  if [[ $version != *'Release 25.4.1.0 '* || $version != *'Build: 25.4.1.022.0618' ]]; then
    printf '%s\n' 'Expected SQLcl 25.4.1.0 build 25.4.1.022.0618.' >&2
    return 1
  fi
}

e29_check_log() {
  cat "$1" &&
    python3 "$E29_PROGRESS/sprint-work/E.29/assert_native.py" "$1" &&
    grep -Fxq E29_NATIVE_COMPLETE "$1"
}
