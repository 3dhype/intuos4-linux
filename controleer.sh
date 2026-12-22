#!/bin/sh
# Snelle controle: toont alleen fouten en een slotregel. Raakt het tablet en je instellingen niet aan.
# Gebruik: ./controleer.sh [pakket]   (met "pakket" wordt ook de .deb gebouwd en nagekeken)
cd "$(dirname "$0")" || exit 2
L=$(mktemp -d "${TMPDIR:-/tmp}/intuos4.XXXXXX") || exit 2
export PYTHONDONTWRITEBYTECODE=1
goed=0 mis=0
doe() {
    n=$1; shift
    if "$@" >"$L/$n.log" 2>&1 </dev/null; then goed=$((goed + 1))
    else mis=$((mis + 1)); echo "MISLUKT $n"; grep -E '^(FAIL|ERROR|E:)|Error' "$L/$n.log" | head -5; tail -3 "$L/$n.log" | sed 's/^/  | /'; fi
}
bron() { for f in src/*.py pakket/*.py; do python3 -c "import ast,sys; ast.parse(open(sys.argv[1]).read())" "$f" || return 1; done; }
eigen_paden() { ! grep -rnE "/home/[a-z]+|privaterelay" src pakket README*.md maak-deb.sh; }
doe syntaxis bron
doe tests timeout 60 python3 -m unittest discover -s test
doe geen-eigen-paden eigen_paden
doe starters desktop-file-validate pakket/*.desktop
if command -v udevadm >/dev/null; then doe udev udevadm verify --resolve-names=never pakket/*.rules; fi
if [ "${1:-}" = pakket ]; then
    doe deb timeout 60 ./maak-deb.sh
    lint() { ! lintian uit/*.deb | grep '^E:' | grep -v bogus-mail-host; }
    doe lintian lint
fi
echo "intuos4-linux: $goed goed, $mis mislukt. Logs: $L"
[ "$mis" -eq 0 ]
