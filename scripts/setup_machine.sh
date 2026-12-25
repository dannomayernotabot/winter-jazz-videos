#!/bin/bash
# setup_machine.sh : prepares a fresh Linux machine with Python 3.13 to render the film: Blender as a Python module, then all outside data.
# Safe to run again: finished downloads are kept. Ends with a fingerprint of the data, to compare machines.
set -e; cd "$(dirname "$0")/.."
python3 -m pip install -q bpy==5.2.6 numpy==2.5.3 scipy==1.18.1 scikit-image==0.26.0 pyproj==3.8.0 shapely==2.2.0 pyarrow==27.0.0 rasterio==1.5.2 OpenEXR==3.5.5 pillow matplotlib tifffile duckdb imageio-ffmpeg
python3 scripts/fetch_assets.py & a=$!; [ -s build/steamboat/roads.json ] || python3 scripts/fetch_steamboat.py & b=$!; [ -s build/steamboat/s2.npz ] || python3 scripts/fetch_terrain.py & c=$!
wait $a; wait $b; wait $c
python3 scripts/street_frame.py > build/steamboat/frontages.txt; python3 scripts/data_fingerprint.py
