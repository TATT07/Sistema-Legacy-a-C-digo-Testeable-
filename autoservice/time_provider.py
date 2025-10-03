from datetime import datetime

class TimeProvider:
    def now(self) -> datetime:
        raise NotImplementedError

class RealTimeProvider(TimeProvider):
    def now(self) -> datetime:
        return datetime.now()

class FakeTimeProvider(TimeProvider):
    def __init__(self, fixed_datetime):
        self._dt = fixed_datetime
    def now(self) -> datetime:
        return self._dt
