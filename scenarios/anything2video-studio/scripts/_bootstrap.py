"""Expose the production Skill's modules to local controller entry points."""
from pathlib import Path
import sys

SKILL_SCRIPTS = Path(__file__).resolve().parents[1] / "skills/film-production/scripts"
if str(SKILL_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SKILL_SCRIPTS))
