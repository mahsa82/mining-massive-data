# from pathlib import Path
# import random
# from dgim import DGIMErrorCounter
# from decaying_window import DecayingEndpointTracker
# from log_reader import iter_log_events


# def fallback_stream(total_events: int = 10000, seed: int = 42):
#     rng = random.Random(seed)
#     endpoints = [
#         "/api/v1/products",
#         "/api/v1/auth/login",
#         "/api/v1/orders",
#         "/api/v1/search",
#         "/api/v1/profile",
#     ]
#     for step in range(1, total_events + 1):
#         error_prob = 0.25 if 3000 <= step <= 4500 else 0.04
#         is_error = 1 if rng.random() < error_prob else 0
#         weights = (
#             [0.35, 0.25, 0.15, 0.15, 0.10]
#             if step < 5000
#             else [0.10, 0.10, 0.60, 0.12, 0.08]
#         )
#         endpoint = rng.choices(endpoints, weights=weights, k=1)[0]
#         yield is_error, endpoint


# def run_dashboard(dataset_file: str = "access.log", window_size: int = 2000):
#     dgim = DGIMErrorCounter(window_size=window_size, max_buckets_per_size=2)
#     decay_tracker = DecayingEndpointTracker(decay_rate=0.01)

#     if Path(dataset_file).exists():
#         stream = iter_log_events(dataset_file)
#         source_label = f"Dataset: {dataset_file}"
#     else:
#         stream = fallback_stream(total_events=10000)
#         source_label = "Simulated Stream (no local dataset file found)"

#     steps = []
#     exact_errors = []
#     est_errors = []
#     rel_errors = []
#     bucket_counts = []
#     top_decay_scores = []
#     top_decay_labels = []

#     print(f"منبع داده: {source_label}")
#     print(f"{'Step':>6} | {'Exact5xx':>8} | {'DGIM_Est':>8} | {'RelErr%':>8} | {'Buckets':>7} | {'Top1 Decaying (Score)'}")
#     print("-" * 92)

#     step = 0
#     sample_every = 500
#     for is_error, endpoint in stream:
#         step += 1
#         dgim.update(is_error)
#         decay_tracker.update(endpoint)

#         if step % sample_every == 0:
#             exact = dgim.exact_ones()
#             est = dgim.estimate_ones()
#             err_pct = dgim.relative_error() * 100.0
#             b_count = dgim.bucket_count()
#             top1_path, top1_score = decay_tracker.top_k_decaying(1)[0]

#             steps.append(step)
#             exact_errors.append(exact)
#             est_errors.append(est)
#             rel_errors.append(err_pct)
#             bucket_counts.append(b_count)
#             top_decay_scores.append(top1_score)
#             top_decay_labels.append(top1_path)

#             if step % 1000 == 0:
#                 print(
#                     f"{step:>6} | {exact:>8} | {est:>8.1f} | {err_pct:>7.2f}% | "
#                     f"{b_count:>7} | {top1_path} ({top1_score:.1f})"
#                 )

#     if not steps:
#         print("هیچ رکورد معتبری در فایل پیدا نشد.")
#         return

#     try:
#         import matplotlib.pyplot as plt

#         plt.style.use("ggplot")
#         fig, axes = plt.subplots(2, 2, figsize=(13, 8))
#         fig.suptitle(
#             f"Real-Time Stream Analytics Dashboard | {source_label}",
#             fontsize=13,
#             fontweight="bold",
#         )

#         # 1. Exact vs DGIM Estimate
#         ax = axes[0, 0]
#         ax.plot(steps, exact_errors, marker="o", markersize=4, label="Exact 5xx")
#         ax.plot(steps, est_errors, marker="s", markersize=4, linestyle="--", label="DGIM Estimate")
#         ax.set_title("Sliding Window 5xx Count: Exact vs DGIM")
#         ax.set_xlabel("Event Step")
#         ax.set_ylabel("Error Count")
#         ax.legend()

#         # 2. Relative Error vs Theoretical Bound
#         ax = axes[0, 1]
#         ax.plot(steps, rel_errors, marker="^", markersize=4, label="Observed Relative Error (%)")
#         ax.axhline(
#             dgim.theoretical_max_error_bound() * 100,
#             color="crimson",
#             linestyle=":",
#             linewidth=2,
#             label="Theoretical Max Bound (25%)",
#         )
#         ax.set_title("DGIM Relative Error vs Theoretical Bound")
#         ax.set_xlabel("Event Step")
#         ax.set_ylabel("Error (%)")
#         ax.legend()

#         # 3. Bucket Count (Space Efficiency)
#         ax = axes[1, 0]
#         ax.bar(
#             [str(s) for s in steps[-10:]],
#             bucket_counts[-10:],
#             width=0.55,
#         )
#         ax.set_title(f"Active DGIM Buckets (Window = {window_size})")
#         ax.set_xlabel("Recent Sample Steps")
#         ax.set_ylabel("Bucket Count")
#         ax.tick_params(axis="x", rotation=35)

#         # 4. Decaying Window Top Score Over Time
#         ax = axes[1, 1]
#         ax.plot(steps, top_decay_scores, marker="d", markersize=4, label="Top-1 Decaying Score")
#         ax.set_title("Decaying Window Top Endpoint Score")
#         ax.set_xlabel("Event Step")
#         ax.set_ylabel("Decayed Score")
#         ax.legend()

#         plt.tight_layout(rect=[0, 0, 1, 0.95])
#         output_img = "stream_dashboard.png"
#         plt.savefig(output_img, dpi=160)
#         print(f"\nداشبورد گرافیکی در '{output_img}' ذخیره شد.")
#     except ImportError:
#         print("\nmatplotlib نصب نیست؛ فقط خروجی متنی نمایش داده شد.")


# if __name__ == "__main__":
#     run_dashboard(dataset_file="access.log", window_size=2000)

from pathlib import Path
from dgim import DGIMErrorCounter
from decaying_window import DecayingEndpointTracker
from log_generator import generate_random_access_log
from log_reader import iter_log_events


def run_dashboard(dataset_file: str | None = None, window_size: int = 2000, total_events: int = 10000):
    dgim = DGIMErrorCounter(window_size=window_size, max_buckets_per_size=2)
    decay_tracker = DecayingEndpointTracker(decay_rate=0.01)

    if dataset_file and Path(dataset_file).exists():
        log_path = Path(dataset_file)
    else:
        log_path = generate_random_access_log(
            output_dir="logs",
            total_events=total_events,
            seed=None,  # هر بار اجرا یک فایل رندوم جدید می‌سازد
        )

    stream = iter_log_events(str(log_path))
    source_label = f"Generated Log: {log_path}"

    steps = []
    exact_errors = []
    est_errors = []
    rel_errors = []
    bucket_counts = []
    top_decay_scores = []

    print(f"منبع داده: {source_label}")
    print(f"{'Step':>6} | {'Exact5xx':>8} | {'DGIM_Est':>8} | {'RelErr%':>8} | {'Buckets':>7} | {'Top1 Decaying (Score)'}")
    print("-" * 92)

    step = 0
    sample_every = 500
    for is_error, endpoint in stream:
        step += 1
        dgim.update(is_error)
        decay_tracker.update(endpoint)

        if step % sample_every == 0:
            exact = dgim.exact_ones()
            est = dgim.estimate_ones()
            err_pct = dgim.relative_error() * 100.0
            b_count = dgim.bucket_count()
            top1_path, top1_score = decay_tracker.top_k_decaying(1)[0]

            steps.append(step)
            exact_errors.append(exact)
            est_errors.append(est)
            rel_errors.append(err_pct)
            bucket_counts.append(b_count)
            top_decay_scores.append(top1_score)

            if step % 1000 == 0:
                print(
                    f"{step:>6} | {exact:>8} | {est:>8.1f} | {err_pct:>7.2f}% | "
                    f"{b_count:>7} | {top1_path} ({top1_score:.1f})"
                )

    if not steps:
        print("هیچ رکورد معتبری در فایل پیدا نشد.")
        return

    try:
        import matplotlib.pyplot as plt

        plt.style.use("ggplot")
        fig, axes = plt.subplots(2, 2, figsize=(13, 8))
        fig.suptitle(
            f"Real-Time Stream Analytics Dashboard | {log_path.name}",
            fontsize=13,
            fontweight="bold",
        )

        ax = axes[0, 0]
        ax.plot(steps, exact_errors, marker="o", markersize=4, label="Exact 5xx")
        ax.plot(steps, est_errors, marker="s", markersize=4, linestyle="--", label="DGIM Estimate")
        ax.set_title("Sliding Window 5xx Count: Exact vs DGIM")
        ax.set_xlabel("Event Step")
        ax.set_ylabel("Error Count")
        ax.legend()

        ax = axes[0, 1]
        ax.plot(steps, rel_errors, marker="^", markersize=4, label="Observed Relative Error (%)")
        ax.axhline(
            dgim.theoretical_max_error_bound() * 100,
            color="crimson",
            linestyle=":",
            linewidth=2,
            label="Theoretical Max Bound (25%)",
        )
        ax.set_title("DGIM Relative Error vs Theoretical Bound")
        ax.set_xlabel("Event Step")
        ax.set_ylabel("Error (%)")
        ax.legend()

        ax = axes[1, 0]
        ax.bar([str(s) for s in steps[-10:]], bucket_counts[-10:], width=0.55)
        ax.set_title(f"Active DGIM Buckets (Window = {window_size})")
        ax.set_xlabel("Recent Sample Steps")
        ax.set_ylabel("Bucket Count")
        ax.tick_params(axis="x", rotation=35)

        ax = axes[1, 1]
        ax.plot(steps, top_decay_scores, marker="d", markersize=4, label="Top-1 Decaying Score")
        ax.set_title("Decaying Window Top Endpoint Score")
        ax.set_xlabel("Event Step")
        ax.set_ylabel("Decayed Score")
        ax.legend()

        plt.tight_layout(rect=[0, 0, 1, 0.95])
        output_img = "stream_dashboard.png"
        plt.savefig(output_img, dpi=160)
        print(f"\nداشبورد گرافیکی در '{output_img}' ذخیره شد.")
    except ImportError:
        print("\nmatplotlib نصب نیست؛ فقط خروجی متنی نمایش داده شد.")


if __name__ == "__main__":
    run_dashboard(window_size=2000, total_events=10000)