from collections import Counter


class DecayingEndpointTracker:
    """
    پنجره کاهشی (Decaying Window) برای ردیابی پرتکرارترین endpointها در جریان داده.
    در هر گام زمانی، امتیاز همه آیتم‌ها در (1 - c) ضرب می‌شود و آیتم فعلی +1 می‌گیرد.
    """

    def __init__(self, decay_rate: float = 0.005):
        if not (0 < decay_rate < 1):
            raise ValueError("ضریب کاهش c باید عددی بین 0 و 1 باشد.")
        self.decay_rate = decay_rate
        self.factor = 1.0 - decay_rate
        self.scores: dict[str, float] = {}
        self.exact_counts: Counter[str] = Counter()

    def update(self, endpoint: str) -> None:
        # کاهش وزن امتیازهای قبلی
        for key in list(self.scores.keys()):
            new_score = self.scores[key] * self.factor
            if new_score < 1e-6:
                del self.scores[key]
            else:
                self.scores[key] = new_score

        self.scores[endpoint] = self.scores.get(endpoint, 0.0) + 1.0
        self.exact_counts[endpoint] += 1

    def top_k_decaying(self, k: int = 3) -> list[tuple[str, float]]:
        return sorted(self.scores.items(), key=lambda x: x[1], reverse=True)[:k]

    def top_k_exact(self, k: int = 3) -> list[tuple[str, int]]:
        return self.exact_counts.most_common(k)