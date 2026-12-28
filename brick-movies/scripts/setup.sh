#!/bin/bash
# one-time install (about 2 minutes). Needs Python 3.13 for current bpy wheels, else pip picks an older bpy that fits.
set -e
python3 -c "import bpy" 2>/dev/null || pip install -q --break-system-packages bpy || pip install -q --break-system-packages bpy --extra-index-url https://download.blender.org/pypi/
python3 -c "import kokoro_onnx, soundfile" 2>/dev/null || pip install -q --break-system-packages kokoro-onnx soundfile
python3 -c "import PIL, numpy"; command -v ffmpeg >/dev/null || { echo "ffmpeg is missing"; exit 1; }
python3 -c "import bpy; print('Blender', bpy.app.version_string, 'ready')"
