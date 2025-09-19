#!/usr/bin/env bash
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
cd "$PROJECT_DIR"

python3 -m venv .venv
source .venv/bin/activate
python -m pip install -U pip setuptools wheel
pip install -r requirements.txt

mkdir -p "$HOME/.local/bin"
cat > "$HOME/.local/bin/bsc-order-v3" <<'EOS'
#!/usr/bin/env bash
exec "$(dirname "$0")/../../bsc-trader/.venv/bin/python" \
  /home/zeroalpha/bsc-trader/scripts/order_v3.py "$@"
EOS
chmod +x "$HOME/.local/bin/bsc-order-v3"

cat > "$HOME/.local/bin/bsc-twap-v3" <<'EOS'
#!/usr/bin/env bash
exec "$(dirname "$0")/../../bsc-trader/.venv/bin/python" \
  /home/zeroalpha/bsc-trader/scripts/twap_v3.py "$@"
EOS
chmod +x "$HOME/.local/bin/bsc-twap-v3"

cat > "$HOME/.local/bin/bsc-run" <<'EOS'
#!/usr/bin/env bash
exec "/home/zeroalpha/bsc-trader/.venv/bin/python" "$@"
EOS
chmod +x "$HOME/.local/bin/bsc-run"

echo "Installed. Ensure \"$HOME/.local/bin\" is in PATH."
