# === PLAIN ENGLISH OVERVIEW (added for readability) ===
# SHARED DATA LOADER. Finds a training dataset on disk, and if it is missing,
# downloads it once from the internet. Reused by every model trainer.
# === END OVERVIEW ===

"""
ml.common.data_loader
=====================
Reusable dataset fetcher. Tries in order:
    1. local file at the expected path
    2. direct HTTP download from a known mirror URL (UCI etc.)
    3. Kaggle API (requires kaggle.json in %USERPROFILE%\\.kaggle\\)
    4. raises with a clear message
"""
from __future__ import annotations

import logging
import shutil
from pathlib import Path
from typing import Iterable

import requests

log = logging.getLogger(__name__)

DATA_ROOT = Path("data/raw")


def ensure_local(
    name: str,
    filename: str,
    *,
    url: str | None = None,
    kaggle_dataset: str | None = None,
    kaggle_file: str | None = None,
) -> Path:
    """Ensure data/raw/<name>/<filename> exists, downloading if needed.
    Returns the absolute path."""
    target_dir  = DATA_ROOT / name
    target_dir.mkdir(parents=True, exist_ok=True)
    target_file = target_dir / filename

    if target_file.exists() and target_file.stat().st_size > 1024:
        log.info("[%s] already present: %s (%.1f MB)", name, target_file,
                 target_file.stat().st_size / 1e6)
        return target_file

    # 2. direct HTTP
    if url:
        log.info("[%s] downloading from %s", name, url)
        try:
            r = requests.get(url, stream=True, timeout=60)
            r.raise_for_status()
            with target_file.open("wb") as fh:
                for chunk in r.iter_content(chunk_size=1 << 16):
                    fh.write(chunk)
            if target_file.stat().st_size > 1024:
                log.info("[%s] downloaded %.1f MB", name,
                         target_file.stat().st_size / 1e6)
                return target_file
            target_file.unlink(missing_ok=True)
        except Exception as exc:
            log.warning("[%s] direct download failed: %s", name, exc)

    # 3. Kaggle API
    if kaggle_dataset:
        try:
            from kaggle.api.kaggle_api_extended import KaggleApi  # noqa: PLC0415
            api = KaggleApi()
            api.authenticate()
            log.info("[%s] downloading via Kaggle API: %s", name, kaggle_dataset)
            if kaggle_file:
                api.dataset_download_file(
                    kaggle_dataset, kaggle_file,
                    path=str(target_dir), force=True,
                )
            else:
                api.dataset_download_files(
                    kaggle_dataset, path=str(target_dir),
                    unzip=True, force=True,
                )
            if target_file.exists():
                return target_file
            # Some Kaggle files arrive in a zip — try unzipping the first .zip we see
            for z in target_dir.glob("*.zip"):
                shutil.unpack_archive(z, target_dir)
                z.unlink()
            if target_file.exists():
                return target_file
        except Exception as exc:
            log.warning("[%s] kaggle API path failed: %s", name, exc)

    raise FileNotFoundError(
        f"Could not obtain {name}/{filename}. "
        f"Place the file at {target_file} manually, or "
        f"set up Kaggle API credentials (~/.kaggle/kaggle.json)."
    )
