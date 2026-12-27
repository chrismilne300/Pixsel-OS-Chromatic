#!/usr/bin/env python3
"""Repeat R03 parser harness against one coherent BlueRetro commit.

Sources supplied offline; no download, driver, radio, or connected hardware.
"""
import importlib.util
from pathlib import Path
import sys

here=Path(__file__).resolve().parent
original=here/"chr_r03_blueretro_parser_repro.py"
if not original.exists(): # local staged checkout layout only
    original=here.parent.parent/"chr-r03/diagnostics/chr_r03_blueretro_parser_repro.py"
spec=importlib.util.spec_from_file_location("r03",original)
r03=importlib.util.module_from_spec(spec)
spec.loader.exec_module(r03)
# Coherent darthcloud/BlueRetro e1a9831a875f5313a923160a1379a7ebbfaa2b11.
# Parser and two headers unchanged; two feedback return types in adapter.h
# differ, outside the parser shim. All four hashes now from the same commit.
r03.PINS["main/adapter/adapter.h"]="55fdff0c9b5ddd0a06fea707bbe6960a0ffe1b48bf71ff259cff9ba72b79234b"
r03.main()
