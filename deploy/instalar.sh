#!/usr/bin/env bash
# Instala o coletor numa máquina que já recebe as radiossondas (radiosonde_auto_rx). Idempotente.
#   PYTHON=/caminho/do/python-com-boto3 ./deploy/instalar.sh
# Depois: crie /etc/atalaia.env (AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY, ATALAIA_BUCKET) com chmod 600,
# e /etc/atalaia.conf com as variáveis ATALAIA_* que diferirem do padrão (ver coletor/coletor.py).
set -euo pipefail
RAIZ=$(cd "$(dirname "$0")/.." && pwd)
PY=${PYTHON:-$(command -v python3)}
install -d -m 0755 /opt/atalaia/coletor /var/lib/atalaia/saida /var/lib/atalaia/cache
install -m 0644 "$RAIZ"/coletor/*.py /opt/atalaia/coletor/
rm -f /opt/atalaia/venv-python   # link simbólico perde o venv: usa um script que chama o python certo
printf '#!/bin/sh\nexec %s "$@"\n' "$PY" > /opt/atalaia/venv-python && chmod 0755 /opt/atalaia/venv-python
install -m 0644 "$RAIZ"/deploy/atalaia*.service "$RAIZ"/deploy/atalaia*.timer /etc/systemd/system/
systemctl daemon-reload
systemctl enable --now atalaia.timer atalaia-vivo.timer
echo "ok: $(systemctl is-active atalaia.timer) / $(systemctl is-active atalaia-vivo.timer)"
