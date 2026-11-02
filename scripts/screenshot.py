#!/usr/bin/env python3
"""Capture viewport PNGs using locally installed Chrome/Edge (Python 3.10+).

Usage:
  python screenshot.py http://localhost:5173 --out shots
  python screenshot.py ./index.html --sizes 1440x900 390x844 --wait 3000

--wait is a virtual-time budget, not a readiness assertion. Uses a fresh
profile with no login state. Narrow desktop viewports do not emulate a phone.
A valid PNG does not establish that the intended page loaded successfully.
"""
import argparse
import math
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import urlsplit

CANDIDATES = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
]
PATH_NAMES = ["chrome", "google-chrome", "chromium", "chromium-browser", "msedge", "microsoft-edge"]


def resolve_browser(value: str) -> str:
    candidate = Path(value).expanduser()
    if candidate.is_file():
        return str(candidate.resolve())
    found = shutil.which(value)
    if found:
        return found
    raise ValueError(f"Browser not found: {value}")


def find_browser(explicit: str | None) -> str:
    if explicit:
        return resolve_browser(explicit)
    env = os.environ.get("CHROME_PATH")
    if env:
        return resolve_browser(env)
    local = os.environ.get("LOCALAPPDATA")
    candidates = list(CANDIDATES)
    if local:
        candidates.extend(str(Path(local) / part) for part in [
            "Google/Chrome/Application/chrome.exe", "Microsoft/Edge/Application/msedge.exe",
        ])
    for candidate in candidates:
        if Path(candidate).is_file():
            return str(Path(candidate).resolve())
    for name in PATH_NAMES:
        found = shutil.which(name)
        if found:
            return found
    raise ValueError("No Chrome/Edge found. Pass --browser PATH or set CHROME_PATH.")


def to_url(target: str) -> str:
    if "://" in target:
        parts = urlsplit(target)
        if parts.scheme not in {"http", "https", "file"}:
            raise ValueError("Target must be an http/https URL or a local HTML file.")
        if parts.scheme in {"http", "https"} and not parts.netloc:
            raise ValueError("URL has no host.")
        return target
    path = Path(target).expanduser().resolve()
    if not path.is_file():
        raise ValueError(f"File not found: {path}")
    return path.as_uri()


def parse_size(value: str) -> tuple[int, int]:
    match = re.fullmatch(r"([1-9][0-9]*)x([1-9][0-9]*)", value.lower())
    if not match:
        raise argparse.ArgumentTypeError("Size must use positive dimensions, e.g. 1440x900")
    return int(match[1]), int(match[2])


def nonnegative_int(value: str) -> int:
    try:
        number = int(value)
        if number < 0:
            raise ValueError()
        return number
    except ValueError as exc:
        raise argparse.ArgumentTypeError("Must be a nonnegative integer") from exc


def positive_float(value: str) -> float:
    try:
        number = float(value)
        if number <= 0 or not math.isfinite(number):
            raise ValueError()
        return number
    except ValueError as exc:
        raise argparse.ArgumentTypeError("Must be a finite positive number") from exc


def safe_name(value: str) -> str:
    if not re.fullmatch(r"[A-Za-z0-9_-]+", value):
        raise argparse.ArgumentTypeError("Name may contain only letters, digits, underscore and hyphen")
    return value


def check_png(path: Path) -> None:
    with path.open("rb") as handle:
        header = handle.read(24)
    if (len(header) != 24 or header[:8] != b"\x89PNG\r\n\x1a\n"
            or header[12:16] != b"IHDR" or min(struct.unpack(">II", header[16:24])) <= 0):
        raise ValueError("Browser did not produce a valid PNG header")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("target", help="URL or local HTML file")
    parser.add_argument("--sizes", nargs="+", type=parse_size, default=[(1440, 900), (390, 844)])
    parser.add_argument("--out", default="ui-shots", help="Output directory (default: ui-shots)")
    parser.add_argument("--name", type=safe_name, default="shot", help="Safe filename prefix (default: shot)")
    parser.add_argument("--wait", type=nonnegative_int, default=2000, help="Virtual time budget in ms (default: 2000)")
    parser.add_argument("--scale", type=positive_float, default=1.0, help="Device scale factor (default: 1)")
    parser.add_argument("--timeout", type=positive_float, default=60.0, help="Process timeout in seconds (default: 60)")
    parser.add_argument("--browser", help="Chrome/Edge executable path or command")
    args = parser.parse_args()
    try:
        browser = find_browser(args.browser)
        url = to_url(args.target)
        out = Path(args.out).expanduser().resolve()
        out.mkdir(parents=True, exist_ok=True)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))

    failed = False
    for width, height in dict.fromkeys(args.sizes):
        output = out / f"{args.name}-{width}x{height}.png"
        try:
            with tempfile.TemporaryDirectory(prefix="ui-shot-", ignore_cleanup_errors=True) as temp:
                root = Path(temp)
                capture = root / "capture.png"
                command = [
                    browser, "--headless=new", "--disable-gpu",
                    "--no-first-run", "--no-default-browser-check", "--disable-extensions",
                    f"--user-data-dir={root / 'profile'}", f"--window-size={width},{height}",
                    f"--force-device-scale-factor={args.scale}",
                    f"--virtual-time-budget={args.wait}", f"--screenshot={capture}", url,
                ]
                with (root / "browser.log").open("w+b") as log:
                    try:
                        result = subprocess.run(command, stdout=subprocess.DEVNULL, stderr=log,
                                                timeout=args.timeout, check=False)
                        if result.returncode:
                            raise RuntimeError(f"Browser exited with code {result.returncode}")
                        check_png(capture)
                    except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired) as exc:
                        log.seek(0, 2)
                        log.seek(max(0, log.tell() - 2000))
                        details = log.read().decode("utf-8", errors="replace").strip()
                        raise RuntimeError(f"{exc}\n{details}".strip()) from exc
                # Keep any previous capture if this run failed; publish only a new PNG.
                staged = None
                try:
                    with tempfile.NamedTemporaryFile(dir=out, prefix=".ui-shot-", suffix=".png", delete=False) as handle:
                        staged = Path(handle.name)
                    shutil.copyfile(capture, staged)
                    os.replace(staged, output)
                finally:
                    if staged is not None:
                        staged.unlink(missing_ok=True)
            print(output)
        except (OSError, RuntimeError) as exc:
            failed = True
            print(f"FAILED {width}x{height}: {exc}", file=sys.stderr)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
