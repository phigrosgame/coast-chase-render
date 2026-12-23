#!/bin/bash
# bash go.sh SHOT FIRST LAST     renders frames FIRST..LAST-1 of one shot into out/SHOT_FIRST_LAST.mkv
cd "$(dirname "$0")" || exit 1; export PYTHONUNBUFFERED=1; PY=python3; [ -x .venv/bin/python ] && PY=.venv/bin/python
ok() { $PY -c "import numpy, cv2" 2>/dev/null && { command -v ffmpeg >/dev/null || $PY -c "import imageio_ffmpeg" 2>/dev/null; }; }
NEED="numpy>=2 opencv-python-headless==5.0.0.93 imageio-ffmpeg"
ok || pip3 install -q --break-system-packages $NEED || { python3 -m venv .venv && .venv/bin/pip install -q $NEED && PY=.venv/bin/python; }
[ -x .venv/bin/python ] && PY=.venv/bin/python
ok || { echo "need: $NEED"; exit 1; }
chmod +x bin/ct2; grep -q avx512f /proc/cpuinfo || { echo "this processor has no AVX-512, stopping"; exit 1; }
echo "machine: $(nproc) threads, $(free -g | awk 'NR==2{print $2" GB, "$7" GB free"}')"; exec $PY src/run.py "$@"
