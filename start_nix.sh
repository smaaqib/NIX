#!/bin/bash

cd /home/smaaqib/NIX || exit 1

mkdir -p /home/smaaqib/NIX/data/logs

if pgrep -f "/home/smaaqib/NIX/src/main.py" >/dev/null; then
    exit 0
fi

exec /home/smaaqib/NIX/.venv/bin/python /home/smaaqib/NIX/src/main.py \
    >> /home/smaaqib/NIX/data/logs/nix.log 2>&1
