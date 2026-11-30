#!/bin/sh
set -eu
if [ "$#" -ne 1 ]; then echo "usage: $0 PACKAGE" >&2; exit 2; fi
p=$(cd "$1" && pwd); failed=0
for f in README.md instruction.md task.toml environment/Dockerfile solution/solve.sh tests/test.sh; do
  [ -f "$p/$f" ] || { echo "MISSING $f"; failed=1; }
done
for h in 'Summary' 'What the agent sees' 'What the agent must get right' 'What makes it hard' 'How the answers are produced' 'Checks run' 'Running it'; do
  rg -q "^## $h" "$p/README.md" || { echo "README missing: $h"; failed=1; }
done
rg -q 'apt-get install.*tmux|tmux=' "$p/environment/Dockerfile" || { echo 'Dockerfile must install tmux'; failed=1; }
rg -q 'tmux -V' "$p/environment/Dockerfile" || { echo 'Dockerfile must verify tmux'; failed=1; }
if find "$p" -type d -name __pycache__ -print -quit | rg -q .; then echo 'Remove __pycache__'; failed=1; fi
size=$(du -sk "$p" | awk '{print $1}')
[ "$size" -le 2560 ] || { echo "Package too large: ${size}KiB"; failed=1; }
if rg -n 'network_mode|harbor-docker-egress-control-sidecar' "$p"/compose*.y*ml >/dev/null 2>&1; then echo 'Remove managed network/sidecar overrides'; failed=1; fi
echo "Package size: ${size}KiB"
exit "$failed"
