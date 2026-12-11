#!/usr/bin/env bash
# Install the SQLcl build bundled with the qualified Oracle SQL Developer VS Code extension.
set -euo pipefail

[[ $# -eq 1 ]] || { printf 'Usage: %s <tool directory>\n' "$0" >&2; exit 1; }

case "$(uname -s):$(uname -m)" in
  Darwin:arm64)
    platform=darwin-arm64
    checksum=3e56441f4565ea4215edf549dad1d3c1976ea6b48785c750648d846da66690e0
    ;;
  Linux:x86_64)
    platform=linux-x64
    checksum=58565f5e00eb56bfff268c8f9ca6bad92c43ccd77104dc7d7db6120336b251c7
    ;;
  *)
    printf '%s\n' 'Use the qualified VS Code SQLcl bundle for Apple Silicon macOS or Linux x86-64.' >&2
    exit 1
    ;;
esac

mkdir -p "$1"
tools=$(cd "$1" && pwd -P)
install="$tools/sqlcl-25.4.2.37.1654"
if [[ ! -x "$install/bin/sql" ]]; then
  stage=$(mktemp -d "$tools/.sqlcl.XXXXXXXX")
  trap 'rm -rf -- "$stage"' EXIT
  archive="$stage/oracle-sql-developer.vsix"
  curl --fail --location --silent --show-error --retry 3 \
    "https://download.oracle.com/otn_software/java/sqldeveloper/sql-developer-$platform-25.4.1.vsix" \
    -o "$archive"
  printf '%s  %s\n' "$checksum" "$archive" | shasum -a 256 -c - >&2
  unzip -q "$archive" 'extension/dbtools/sqlcl/*' -d "$stage"
  chmod u+x "$stage/extension/dbtools/sqlcl/bin/sql"
  mv -n "$stage/extension/dbtools/sqlcl" "$install"
fi

printf '%s\n' "$install/bin/sql"
