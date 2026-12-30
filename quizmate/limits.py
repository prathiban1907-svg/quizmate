"""limits.py: the checks that protect the app and its free key: how long the notes may be, and how often people can
ask for a quiz.

Why limits matter: every visitor uses YOUR key, and the free tier has limits per minute and per day. Long notes cost
more tokens and take longer. Without limits, one person (or one script) could use up the whole day's quota.
"""
from __future__ import annotations

import threading
import time
from collections import deque


def check_notes(text: str, min_chars: int, max_chars: int) -> str | None:
    """None when the notes can be used; otherwise the message to show the user."""
    text = (text or '').strip()
    if not text:
        return 'Paste your notes first.'
    if len(text) < min_chars:
        return (f'Your notes are too short to make a quiz from ({len(text)} characters). '
                f'Paste at least {min_chars} characters.')
    if len(text) > max_chars:
        return (f'Your notes are too long ({len(text):,} characters). The limit is {max_chars:,}: '
                'paste one topic at a time.')
    return None


class SessionLimit:
    """At most `most` quizzes in one browser session, and at least `gap` seconds between two of them.

    A session ends when the page is reloaded, so this stops accidents and casual overuse, not a determined person.
    AppLimit (below) and the provider's own free limits are the real caps."""

    def __init__(self, most: int, gap: float):
        self.most = most
        self.gap = gap
        self.times: list[float] = []

    @property
    def left(self) -> int:
        return max(0, self.most - len(self.times))

    def refusal(self, now: float | None = None) -> str | None:
        """None when a quiz may be made now; otherwise the message to show."""
        now = time.time() if now is None else now
        if len(self.times) >= self.most:
            return (f'You have made {self.most} quizzes, the most this app allows in one visit. Please come back '
                    'later: the limit keeps the free AI quota available for everyone.')
        if self.times and now - self.times[-1] < self.gap:
            wait = int(self.gap - (now - self.times[-1])) + 1
            return f'Please wait {wait} seconds before the next quiz.'
        return None

    def record(self, now: float | None = None) -> None:
        self.times.append(time.time() if now is None else now)


class AppLimit:
    """At most `most` quizzes in any `window` seconds (one hour by default) for the whole app: every visitor
    together. Kept in memory, so it starts again from zero when the app restarts."""

    def __init__(self, most: int, window: float = 3600):
        self.most = most
        self.window = window
        self.times: deque[float] = deque()
        self._lock = threading.Lock()  # several visitors can ask at the same moment

    def take(self, now: float | None = None) -> bool:
        """Counts one quiz and returns True, or returns False (and counts nothing) when the limit is reached."""
        now = time.time() if now is None else now
        with self._lock:
            while self.times and now - self.times[0] >= self.window:
                self.times.popleft()
            if len(self.times) >= self.most:
                return False
            self.times.append(now)
            return True
