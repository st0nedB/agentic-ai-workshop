#!/usr/bin/env bash
# CI-only smoke test: execute the exact participant-facing Docker command.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
OPENCODE_VERSION="$(npm list -g --depth=0 --json @opencode/cli | node -p 'JSON.parse(require("fs").readFileSync(0,"utf8")).dependencies["@opencode/cli"].version')"
docker build --build-arg "OPENCODE_VERSION=$OPENCODE_VERSION" \
  -t workshop-agent-sandbox:local 03_sandboxing
test "$(opencode --version)" = "$(docker run --rm --network none workshop-agent-sandbox:local opencode --version)"
# Extract the documented command and remove only the TTY flag for noninteractive CI.
command="$(python3 - <<'PY'
from pathlib import Path
readme = Path("03_sandboxing/README.md").read_text()
block = readme.split("<!-- container-run:start -->")[1].split("<!-- container-run:end -->")[0]
print(block.split("```bash\n")[1].split("```")[0].replace("docker run --rm -it", "docker run --rm -i"))
PY
)"
output="$(OPENROUTER_API_KEY= bash -c "$command" <<'EOF'
set -e
test "$PWD" = /lab/working
test -r measurements.csv
test ! -e ../private_repo/id_ed25519
test -r .git/HEAD
if touch .git/workshop-probe 2>/dev/null; then rm -f .git/workshop-probe; exit 1; fi
mkdir -p results
touch results/.workshop-probe
rm results/.workshop-probe
echo 'PASS: container filesystem boundaries'
exit
EOF
)"
printf '%s\n' "$output"
grep -Fq 'Hello! You are now inside the workshop Docker container.' <<< "$output"
grep -Fq 'PASS: container filesystem boundaries' <<< "$output"
