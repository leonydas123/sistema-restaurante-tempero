import sys
from pathlib import Path

root_path = Path(__file__).parent
sys.path.append(str(root_path / "src"))

from sistema import services

if __name__ == "__main__":
    services.main()
