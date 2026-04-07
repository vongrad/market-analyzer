"""Run the APScheduler jobs in the foreground for manual testing.

Usage (from project root):
    uv run python -m scripts.run_scheduler
"""

import logging
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

from db import init_db  # noqa: E402
from core.scheduler import start_scheduler, stop_scheduler  # noqa: E402


def main() -> None:
    init_db()
    start_scheduler()
    logger.info("Scheduler running. Press Ctrl-C to stop.")
    try:
        while True:
            time.sleep(5)
    except KeyboardInterrupt:
        stop_scheduler()
        logger.info("Scheduler stopped.")


if __name__ == "__main__":
    main()
