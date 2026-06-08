#!/usr/bin/env bash
# Run on the MS-S1 MAX box to answer open verification questions
# from research/fhs-service-filesystem-maps.md
# Usage: bash verify-fhs-paths.sh | tee verify-fhs-output.txt

set -euo pipefail

sep() { echo -e "\n===== $1 =====\n"; }

sep "1. Does /opt/bin/lemonade-router exist?"
ls -la /opt/bin/lemonade-router 2>&1 || echo "(not found)"

sep "2. Does /etc/profile.d/lemonade.sh exist?"
ls -la /etc/profile.d/lemonade.sh 2>&1 || echo "(not found)"
[ -f /etc/profile.d/lemonade.sh ] && cat /etc/profile.d/lemonade.sh

sep "3. Does /etc/lemonade/ exist? Contents?"
ls -laR /etc/lemonade/ 2>&1 || echo "(not found)"

sep "4. Does /var/log/lemonade/ exist?"
ls -laR /var/log/lemonade/ 2>&1 || echo "(not found)"

sep "5. Full tree under /var/lib/lemonade/.cache/"
sudo find /var/lib/lemonade/.cache/ -maxdepth 3 -ls 2>&1 || echo "(not found or permission denied)"

sep "6. Are server_models.json and user_models.json separate files?"
for f in server_models.json user_models.json; do
  path="/var/lib/lemonade/.cache/lemonade/$f"
  if sudo test -f "$path"; then
    echo "$path exists ($(sudo wc -c < "$path") bytes)"
    echo "First 5 lines:"
    sudo head -5 "$path"
  else
    echo "$path — not found"
  fi
  echo
done

sep "7. FastFlowLM default model cache path"
for d in ~/.config/flm ~/.cache/flm ~/.local/share/flm; do
  if [ -d "$d" ]; then
    echo "$d exists:"
    ls -la "$d"
  else
    echo "$d — not found"
  fi
done
echo
echo "FLM_MODEL_PATH env var: ${FLM_MODEL_PATH:-(not set)}"

sep "8. Full contents of /opt/fastflowlm/"
ls -laR /opt/fastflowlm/ 2>&1 || echo "(not found)"

sep "9. What binary does /usr/bin/lemonade actually point to?"
file /usr/bin/lemonade 2>&1
ls -la /usr/bin/lemonade 2>&1
readlink -f /usr/bin/lemonade 2>&1 || true

sep "10. Lemonade package file list (dpkg)"
dpkg -L lemonade-server 2>&1 | head -60 || echo "(package not found)"

echo -e "\n===== Done ====="
