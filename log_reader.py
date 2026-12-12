import csv
import re
from pathlib import Path
from typing import Iterator

LOG_PATTERN = re.compile(
    r'"(?:GET|POST|PUT|DELETE|PATCH|HEAD)\s+([^\s"]+)\s+HTTP/[^"]+"\s+(\d{3})'
)


def iter_log_events(file_path: str) -> Iterator[tuple[int, str]]:
    """
    هر خط از فایل لاگ (.log/.txt) یا فایل CSV را به صورت (is_error, path) برمی‌گرداند.
    is_error = 1 اگر کد وضعیت >= 500 باشد، در غیر این صورت 0.
    """
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"فایل '{file_path}' پیدا نشد.")

    if path.suffix.lower() == ".csv":
        with path.open("r", encoding="utf-8", errors="ignore", newline="") as f:
            reader = csv.DictReader(f)
            for row in reader:
                status_raw = (
                    row.get("status")
                    or row.get("status_code")
                    or row.get("code")
                    or "200"
                )
                endpoint = (
                    row.get("path")
                    or row.get("endpoint")
                    or row.get("url")
                    or "/"
                ).split("?")[0]

                try:
                    status_code = int(str(status_raw).strip())
                except ValueError:
                    status_code = 200

                is_error = 1 if status_code >= 500 else 0
                yield is_error, endpoint
    else:
        with path.open("r", encoding="utf-8", errors="ignore") as f:
            for line in f:
                match = LOG_PATTERN.search(line)
                if match:
                    endpoint = match.group(1).split("?")[0]
                    status_code = int(match.group(2))
                    is_error = 1 if status_code >= 500 else 0
                    yield is_error, endpoint