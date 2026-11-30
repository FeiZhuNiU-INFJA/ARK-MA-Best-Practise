"""Launch the shared Feishu gateway with one scenario profile per process."""
import importlib
from pathlib import Path
import sys

PROFILES = ("anything2video", "anything2video-studio")


def launch(scenario, entry="__main__"):
    if scenario not in PROFILES:
        raise ValueError(f"Unknown gateway profile: {scenario}")
    scripts = Path(__file__).resolve().parents[2] / "scenarios" / scenario / "scripts"
    gateway = sys.modules.get(f"{__name__}.gateway")
    if gateway is not None and getattr(gateway, "_scenario", scenario) != scenario:
        raise RuntimeError("Run each gateway profile in its own process.")
    sys.path.insert(0, str(scripts))
    gateway = importlib.import_module(".gateway", __name__)
    gateway._scenario = scenario
    if entry == "__main__":
        gateway.main()
    else:
        sys.modules[entry] = gateway
