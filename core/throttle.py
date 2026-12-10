from rest_framework.throttling import ScopedRateThrottle


class FiveMinuteScopedRateThrottle(ScopedRateThrottle):

    def parse_rate(self, rate):
        num_requests, _ = super().parse_rate(rate)

        duration = 300  # 5 minutes in seconds

        return num_requests, duration