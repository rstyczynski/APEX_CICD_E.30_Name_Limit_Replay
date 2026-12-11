#!/usr/bin/env bash
# Report the required tools and pinned builds for the E.29 walkthrough.

if [[ -z ${E29_DB_CONNECT:-} || -z ${E29_ORDS_URL:-} ]]; then
  printf '%s\n' 'Set E29_DB_CONNECT and E29_ORDS_URL as shown in Select the database.' >&2
  exit 1
fi

item=0
failed=0
report() {
  item=$((item + 1))
  printf '%2d. %-22s %s\n' "$item" "$1" "$2"
  [[ $2 == OK ]] || failed=1
}
check() {
  local name=$1 failure=$2
  shift 2
  if "$@" >/dev/null 2>&1; then
    report "$name" OK
  else
    report "$name" "$failure"
  fi
}

java_build() {
  local version
  version=$(java -version 2>&1) && [[ $version == *'21.0.12.1+1'* ]]
}
sqlcl_build() {
  local version
  version=$(sql -noupdates -version) &&
    [[ $version == *'Release 25.4.1.0 '* && $version == *'Build: 25.4.1.022.0618' ]]
}

if command -v java >/dev/null; then
  check 'Java 21.0.12.1+1' 'WRONG BUILD OR CANNOT RUN' java_build
else
  report 'Java (java)' 'MISSING FROM PATH'
fi
if command -v sql >/dev/null; then
  check 'SQLcl 25.4.1.022.0618' 'WRONG BUILD OR CANNOT RUN' sqlcl_build
else
  report 'SQLcl (sql)' 'MISSING FROM PATH'
fi
if [[ -n ${JAVA_HOME:-} ]]; then
  check 'JAVA_HOME' 'POINTS TO A DIFFERENT JAVA' \
    test "$JAVA_HOME/bin/java" -ef "$(command -v java)"
fi

git_switch() {
  local commands
  commands=$(git --list-cmds=main) &&
    [[ $'\n'"$commands"$'\n' == *$'\nswitch\n'* ]]
}
check 'Git (with git switch)' 'MISSING OR TOO OLD' git_switch
check 'GitHub CLI' MISSING gh --version
check 'GitHub sign-in' 'SIGN-IN REQUIRED' gh api --hostname github.com user --jq .login
check 'Python 3.10 or later' 'MISSING OR TOO OLD' python3 -c 'import sys; sys.exit(sys.version_info < (3, 10))'
for tool in curl openssl; do
  check "$tool" MISSING command -v "$tool"
done

missing=
for tool in bash mktemp dirname basename cat chmod grep mkdir rm touch; do
  command -v "$tool" >/dev/null || missing="$missing $tool"
done
if [[ -n $missing ]]; then
  report 'System utilities' "MISSING:$missing"
else
  report 'System utilities' OK
fi

if [[ $failed != 0 ]]; then
  printf '\n%s\n' 'Before continuing, complete the listed items in Foundation prerequisites and rerun the check.'
  exit 1
fi
printf '%s\n' 'E29_TOOLCHAIN_READY'
