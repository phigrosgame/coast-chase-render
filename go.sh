#!/bin/bash
# bash go.sh SHOT FIRST LAST     renders frames FIRST..LAST-1 of one shot into out/SHOT_FIRST_LAST.mkv
cd "$(dirname "$0")" || exit 1
# parts that another computer has taken over are listed in skip.txt; MINE=1 renders them anyway
if [ -z "$MINE" ]; then git fetch -q --depth 1 origin main 2>/dev/null; if git show origin/main:skip.txt 2>/dev/null | grep -qx "$1 $2 $3"; then echo "$1 $2 $3 is done on another computer now, skipping"; exit 0; fi; fi
 export PYTHONUNBUFFERED=1; PY=python3; [ -x .venv/bin/python ] && PY=.venv/bin/python
ok() { $PY -c "import numpy, cv2" 2>/dev/null && { command -v ffmpeg >/dev/null || $PY -c "import imageio_ffmpeg" 2>/dev/null; }; }
NEED="numpy>=2 opencv-python-headless==5.0.0.93 imageio-ffmpeg"
ok || pip3 install -q --break-system-packages $NEED || { python3 -m venv .venv && .venv/bin/pip install -q $NEED && PY=.venv/bin/python; }
[ -x .venv/bin/python ] && PY=.venv/bin/python
ok || { echo "need: $NEED"; exit 1; }
case "$(uname -m)" in
  aarch64|arm64) chmod +x bin-arm64/ct2; [ -f lib-arm64/libOpenImageDenoise.so.2 ] || bash tools/oidn_arm64.sh || exit 1;;      # 64-bit ARM: the denoiser is built once from source
  *) chmod +x bin/ct2; grep -q avx512f /proc/cpuinfo || { echo "this processor has no AVX-512, stopping"; exit 1; };;
esac
echo "machine: $(nproc) threads, $(free -g | awk 'NR==2{print $2" GB, "$7" GB free"}')"; exec $PY src/run.py "$@"
