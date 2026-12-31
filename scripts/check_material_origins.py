"""Check each material provider independently. Never log response bodies or codes."""
import concurrent.futures
import json
import subprocess
import tempfile
from pathlib import Path

VERCEL = "https://ranepa-dpo-site.vercel.app/api"
RENDER = "https://ranepa-materials-access.onrender.com"
YANDEX = "https://functions.yandexcloud.net/d4epn9fj3lub5pa30m7u"
CHECKS = [
    ("Yandex input validation", YANDEX + "?code=bad", 400, "bad_code"),
    ("Vercel health", VERCEL + "/health", 200, "ok"),
    ("Vercel input validation", VERCEL + "/material?code=bad", 400, None),
    ("Render health", RENDER + "/health", 200, "ok"),
    ("Render input validation", RENDER + "/material?code=bad", 400, None),
    ("Portal source via Vercel", VERCEL + "/health?upstream=1", 200, "ok"),
]


def check(spec):
    label, url, expected, field = spec
    with tempfile.TemporaryDirectory() as tmp:
        target = Path(tmp) / "response"
        try:
            result = subprocess.run([
                "curl", "--silent", "--proto", "=https", "--retry", "2",
                "--retry-delay", "2", "--retry-max-time", "95",
                "--connect-timeout", "15", "--max-time", "80" if url.startswith(RENDER) else "25",
                "--max-filesize", "1048576", "--output", str(target),
                "--write-out", "%{http_code}", url,
            ], capture_output=True, timeout=185, check=False)
            if result.returncode:
                return label, False, f"curl exit {result.returncode}"
            status = int(result.stdout)
            if status != expected:
                return label, False, f"HTTP {status}, expected {expected}"
            if field:
                body = json.loads(target.read_bytes())
                if not isinstance(body, dict):
                    return label, False, "invalid response format"
                valid = body.get("ok") is True if field == "ok" else body.get("error") == field
                if not valid:
                    return label, False, "unexpected response"
            return label, True, f"HTTP {status}"
        except subprocess.TimeoutExpired:
            return label, False, "timeout"
        except (ValueError, OSError, RecursionError):
            return label, False, "response unavailable or invalid"


def main():
    with concurrent.futures.ThreadPoolExecutor(max_workers=len(CHECKS)) as pool:
        results = list(pool.map(check, CHECKS))
    for label, ok, reason in results:
        print(("" if ok else "::error::") + label + " — " + reason)
    return int(any(not ok for _, ok, _ in results))


if __name__ == "__main__":
    raise SystemExit(main())
