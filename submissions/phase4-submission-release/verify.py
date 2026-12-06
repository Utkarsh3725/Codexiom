#!/usr/bin/env python3
import sys
sys.dont_write_bytecode = True
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent / 'tools'))
from codexiom.exporter import verify_export
import json
print(json.dumps(verify_export(Path(__file__).resolve().parent), indent=2))
