import random
from dgim import DGIMErrorCounter
from decaying_window import DecayingEndpointTracker


def generate_api_stream(total_events: int = 10000, seed: int = 42):
    """
    تولید جریان مصنوعی درخواست‌های API:
    - در بازه‌های مختلف نرخ خطای 5xx تغییر می‌کند.
    - در نیمه دوم استریم، یک endpoint خاص ناگهان پرترافیک می‌شود.
    """
    rng = random.Random(seed)
    endpoints = [
        "/api/v1/products",
        "/api/v1/auth/login",
        "/api/v1/orders",
        "/api/v1/search",
        "/api/v1/profile",
    ]

    for step in range(1, total_events + 1):
        # تغییر نرخ خطای سرور در بخش‌های مختلف جریان
        if 3000 <= step <= 4500:
            error_prob = 0.25  # جهش موقت خطا
        else:
            error_prob = 0.04  # نرخ خطای عادی

        is_error = 1 if rng.random() < error_prob else 0

        # تغییر الگوی محبوبیت endpointها در میانه استریم
        if step < 5000:
            weights = [0.35, 0.25, 0.15, 0.15, 0.10]
        else:
            weights = [0.10, 0.10, 0.60, 0.12, 0.08]  # هجوم به /api/v1/orders

        endpoint = rng.choices(endpoints, weights=weights, k=1)[0]
        yield step, is_error, endpoint


def run_experiment():
    window_size = 2000
    dgim = DGIMErrorCounter(window_size=window_size, max_buckets_per_size=2)
    decay_tracker = DecayingEndpointTracker(decay_rate=0.01)

    steps = []
    exact_errors = []
    est_errors = []
    rel_errors = []
    active_buckets = []

    print(f"{'Step':>6} | {'Exact5xx':>8} | {'DGIM_Est':>8} | {'RelErr%':>8} | {'Buckets':>7} | {'Top1 Decaying (Score)':<34} | {'Top1 Exact'}")
    print("-" * 115)

    for step, is_error, endpoint in generate_api_stream(total_events=10000):
        dgim.update(is_error)
        decay_tracker.update(endpoint)

        if step % 1000 == 0:
            exact = dgim.exact_ones()
            est = dgim.estimate_ones()
            err_pct = dgim.relative_error() * 100.0
            b_count = dgim.bucket_count()

            top_decay = decay_tracker.top_k_decaying(1)[0]
            top_exact = decay_tracker.top_k_exact(1)[0]

            steps.append(step)
            exact_errors.append(exact)
            est_errors.append(est)
            rel_errors.append(err_pct)
            active_buckets.append(b_count)

            decay_str = f"{top_decay[0]} ({top_decay[1]:.1f})"
            exact_str = f"{top_exact[0]} ({top_exact[1]})"
            print(f"{step:>6} | {exact:>8} | {est:>8.1f} | {err_pct:>7.2f}% | {b_count:>7} | {decay_str:<34} | {exact_str}")

    print("\nخلاصه نتیجه:")
    print(f"- اندازه پنجره DGIM: {window_size} درخواست")
    print(f"- کران نظری حداکثر خطا با 2 باکت هم‌سایز: {dgim.theoretical_max_error_bound() * 100:.1f}%")
    print(f"- میانگین خطای نسبی مشاهده‌شده: {sum(rel_errors) / len(rel_errors):.2f}%")
    print(f"- تعداد باکت‌های نگهداری‌شده در انتها: {dgim.bucket_count()} باکت (به‌جای نگهداری تمام {window_size} رکورد)")

    # تلاش برای رسم نمودار فقط در صورت وجود matplotlib
    try:
        import matplotlib.pyplot as plt

        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(9, 6), sharex=True)

        ax1.plot(steps, exact_errors, marker="o", label="Exact 5xx Count")
        ax1.plot(steps, est_errors, marker="s", linestyle="--", label="DGIM Estimate")
        ax1.set_ylabel("Errors in Window")
        ax1.set_title("DGIM vs Exact Error Count Over Sliding Window")
        ax1.legend()
        ax1.grid(True, alpha=0.3)

        ax2.plot(steps, rel_errors, marker="^", color="tab:red", label="Relative Error (%)")
        ax2.set_xlabel("Stream Step")
        ax2.set_ylabel("Relative Error (%)")
        ax2.legend()
        ax2.grid(True, alpha=0.3)

        plt.tight_layout()
        plt.savefig("stream_analytics_result.png", dpi=150)
        print("- نمودار در فایل 'stream_analytics_result.png' ذخیره شد.")
    except ImportError:
        print("- matplotlib نصب نیست؛ خروجی جدولی آماده است و نیازی به تغییر نیست.")


if __name__ == "__main__":
    run_experiment()
    