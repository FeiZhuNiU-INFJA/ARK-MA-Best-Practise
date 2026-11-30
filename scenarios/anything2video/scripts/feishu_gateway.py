#!/usr/bin/env python3
"""Compatibility entry point for the shared Feishu gateway."""
from pathlib import Path
import sys

scenario = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(scenario.parents[1]))

from common.a2v_gateway import launch

launch(scenario.name, __name__)
