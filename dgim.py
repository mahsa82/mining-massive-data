from collections import deque
import math


class Bucket:
    """هر باکت در DGIM نشان‌دهنده یک بلوک با سایز توان ۲ و زمان آخرین بیت `1` است."""

    def __init__(self, size: int, timestamp: int):
        self.size = size
        self.timestamp = timestamp

    def __repr__(self) -> str:
        return f"Bucket(size={self.size}, ts={self.timestamp})"


class DGIMErrorCounter:
    """
    الگوریتم DGIM برای شمارش تعداد بیت‌های `1` (مثلاً خطاهای 5xx)
    در یک پنجره لغزان با اندازه N.
    """

    def __init__(self, window_size: int, max_buckets_per_size: int = 2):
        if window_size <= 0:
            raise ValueError("window_size باید بزرگ‌تر از صفر باشد.")
        if max_buckets_per_size < 1:
            raise ValueError("max_buckets_per_size باید حداقل ۱ باشد.")

        self.window_size = window_size
        self.max_buckets_per_size = max_buckets_per_size
        # باکت‌ها از جدیدترین (سمت چپ) به قدیمی‌ترین (سمت راست) مرتب می‌شوند
        self.buckets: deque[Bucket] = deque()
        # برای مقایسه دقیق (Ground Truth) در همین پنجره لغزان
        self.exact_window: deque[tuple[int, int]] = deque()
        self.current_ts = 0

    def _expire_old(self) -> None:
        cutoff = self.current_ts - self.window_size

        while self.exact_window and self.exact_window[0][0] <= cutoff:
            self.exact_window.popleft()

        # باکتی که زمانش خارج از بازه پنجره لغزان قرار بگیرد حذف می‌شود
        while self.buckets and self.buckets[-1].timestamp <= cutoff:
            self.buckets.pop()

    def _merge_buckets(self) -> None:
        """ادغام باکت‌های هم‌سایز وقتی تعدادشان از حد مجاز بیشتر شود."""
        idx = 0
        while idx < len(self.buckets):
            size = self.buckets[idx].size
            same_size_indices = [i for i, b in enumerate(self.buckets) if b.size == size]

            if len(same_size_indices) > self.max_buckets_per_size:
                # قدیمی‌ترین دو باکت هم‌سایز ادغام می‌شوند
                first_old = same_size_indices[-2]
                second_old = same_size_indices[-1]
                new_timestamp = self.buckets[first_old].timestamp
                merged = Bucket(size=size * 2, timestamp=new_timestamp)

                # حذف دو باکت قدیمی و جایگزینی با باکت ادغام‌شده
                del self.buckets[second_old]
                del self.buckets[first_old]
                self.buckets.insert(first_old, merged)
                # بعد از ادغام ممکن است سطح بزرگ‌تر هم سرریز کند؛ از ابتدا چک می‌کنیم
                idx = 0
            else:
                idx += 1

    def update(self, bit: int) -> None:
        if bit not in (0, 1):
            raise ValueError("مقدار bit باید فقط 0 یا 1 باشد.")

        self.current_ts += 1
        self._expire_old()
        self.exact_window.append((self.current_ts, bit))

        if bit == 1:
            self.buckets.appendleft(Bucket(size=1, timestamp=self.current_ts))
            self._merge_buckets()

    def estimate_ones(self) -> float:
        self._expire_old()
        if not self.buckets:
            return 0.0

        total = 0.0
        for i, bucket in enumerate(self.buckets):
            # طبق الگوریتم DGIM، قدیمی‌ترین باکت را نصف در نظر می‌گیریم
            if i == len(self.buckets) - 1:
                total += bucket.size / 2.0
            else:
                total += float(bucket.size)
        return total

    def exact_ones(self) -> int:
        self._expire_old()
        return sum(bit for _, bit in self.exact_window)

    def relative_error(self) -> float:
        exact = self.exact_ones()
        est = self.estimate_ones()
        if exact == 0:
            return 0.0 if est == 0 else 1.0
        return abs(est - exact) / exact

    def theoretical_max_error_bound(self) -> float:
        """کران نظری خطا بر اساس تعداد باکت‌های مجاز در هر سایز."""
        return 1.0 / (2 * self.max_buckets_per_size)

    def bucket_count(self) -> int:
        return len(self.buckets)

    def max_bucket_size(self) -> int:
        return max((b.size for b in self.buckets), default=0)

    def memory_bytes_approx(self) -> int:
        # تخمین ساده حافظه باکت‌ها (هر باکت حدوداً دو عدد صحیح کوچک)
        return len(self.buckets) * 56