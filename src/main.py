import argparse
import subprocess
import sys
from importlib.util import find_spec

import uvicorn

from .api import app
from .services import weather


def main():
    parser = argparse.ArgumentParser(description="Weather & Air — local dashboard.")
    parser.add_argument("--demo", action="store_true", help="Use sample data.")
    parser.add_argument("--self-test", action="store_true", help="Run the automated tests.")
    args = parser.parse_args()

    if args.self_test:
        if find_spec("pytest") is None:
            parser.exit(2, "Install requirements-dev.txt before running the tests.\n")

        return subprocess.run(
            [sys.executable, "-m", "pytest", "-v", str(weather.ROOT / "tests")],
            cwd=weather.ROOT,
            check=False,
        ).returncode

    weather.DEMO = args.demo
    weather.DB_PATH = weather.ROOT / ".runtime" / ("demo.db" if args.demo else "weather.db")
    uvicorn.run(app, host="127.0.0.1", port=8000, access_log=False, log_level="info")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
