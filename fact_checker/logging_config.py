from __future__ import annotations

import logging
import sys
from pathlib import Path


def setup_logging(debug: bool = True, log_file: str | Path = "debug.log") -> None:
    level = logging.DEBUG if debug else logging.INFO
    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
        datefmt="%H:%M:%S",
    )

    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(level)
    console_handler.setFormatter(formatter)

    file_handler = logging.FileHandler(log_file, encoding="utf-8")
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(formatter)

    logging.basicConfig(
        level=level,
        handlers=[console_handler, file_handler],
        force=True,
    )
    logging.getLogger("urllib3").setLevel(logging.INFO)
    logging.getLogger(__name__).info(
        "Debug logging enabled. Console output is mirrored to %s",
        Path(log_file).resolve(),
    )
