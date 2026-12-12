from datetime import datetime
from pathlib import Path
import random
import uuid


def generate_random_access_log(
    output_dir: str = "logs",
    total_events: int = 10000,
    seed: int | None = None,
) -> Path:
    """
    هر بار یک فایل access_log با نام یکتا تولید می‌کند و مسیر آن را برمی‌گرداند.
    اگر seed داده نشود، هر اجرا کاملاً تصادفی خواهد بود.
    """
    log_dir = Path(output_dir)
    log_dir.mkdir(parents=True, exist_ok=True)

    timestamp_str = datetime.now().strftime("%Y%m%d_%H%M%S")
    unique_suffix = uuid.uuid4().hex[:6]
    file_path = log_dir / f"access_log_{timestamp_str}_{unique_suffix}.log"

    rng = random.Random(seed)
    endpoints = [
        "/api/v1/products",
        "/api/v1/auth/login",
        "/api/v1/orders",
        "/api/v1/search",
        "/api/v1/profile",
    ]
    ok_statuses = [200, 200, 200, 201, 204]
    error_statuses = [500, 502, 503, 504]

    # نقطه شروع و پایان جهش خطا و تغییر ترند را کمی تصادفی می‌گیریم تا هر فایل متفاوت باشد
    spike_start = rng.randint(2000, max(2500, total_events // 3))
    spike_end = min(total_events, spike_start + rng.randint(1000, 2000))
    trend_shift = rng.randint(total_events // 3, (total_events * 2) // 3)

    lines: list[str] = []
    for step in range(1, total_events + 1):
        ip = f"192.168.{rng.randint(1, 20)}.{rng.randint(1, 254)}"
        error_prob = rng.uniform(0.20, 0.32) if spike_start <= step <= spike_end else rng.uniform(0.02, 0.06)

        if rng.random() < error_prob:
            status = rng.choice(error_statuses)
        else:
            status = rng.choice(ok_statuses)

        if step < trend_shift:
            weights = [0.35, 0.25, 0.15, 0.15, 0.10]
        else:
            weights = [0.10, 0.10, 0.60, 0.12, 0.08]

        endpoint = rng.choices(endpoints, weights=weights, k=1)[0]
        size = rng.randint(180, 4800)
        lines.append(
            f'{ip} - - [12/Dec/2026:13:35:00 +0100] "GET {endpoint} HTTP/1.1" {status} {size}\n'
        )

    file_path.write_text("".join(lines), encoding="utf-8")
    return file_path