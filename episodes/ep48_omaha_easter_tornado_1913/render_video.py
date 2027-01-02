import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / ".agents" / "skills" / "historical-map-animation" / "scripts"))
import render_episode_v2 as r

if __name__ == "__main__":
    r.render_episode(Path(__file__).resolve().parent)
