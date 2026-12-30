"""settings.py: the app's limits and settings, read from the environment: .env on your computer, the host's Secrets
online. Every setting is optional; the defaults suit a small classroom test on a free tier.

    MAX_NOTES_CHARS=6000          longer notes are refused (500 to 20000)
    MIN_NOTES_CHARS=200           shorter notes are refused (0 to 5000)
    QUIZ_QUESTIONS=5              the starting number of questions on the page (3 to 8)
    QUIZZES_PER_SESSION=10        quizzes one visitor can make before reloading the page (1 to 100)
    SECONDS_BETWEEN_QUIZZES=10    the shortest wait between two quizzes in one visit (0 to 600)
    QUIZZES_PER_HOUR=60           for the whole app, every visitor together (1 to 10000)
    RATINGS_DIR=logs              the folder for ratings.csv (next to app.py unless you give a full path)
    RATINGS_PASSCODE=             needed to download the ratings from the page; read only by app.py, never shown

The model settings (LLM_PROVIDER, LLM_MODEL, the key) are aikit's: see .env.example.
"""
from __future__ import annotations

import os
from dataclasses import dataclass

from aikit import load_env


@dataclass(frozen=True)
class Settings:
    max_notes_chars: int = 6000
    min_notes_chars: int = 200
    questions: int = 5
    quizzes_per_session: int = 10
    seconds_between: int = 10
    quizzes_per_hour: int = 60
    ratings_dir: str = 'logs'

    def describe(self) -> str:
        return (f'notes {self.min_notes_chars}-{self.max_notes_chars} characters, {self.questions} questions, '
                f'{self.quizzes_per_session} quizzes per visit, {self.seconds_between} s apart, '
                f'{self.quizzes_per_hour} per hour for the app, ratings in {self.ratings_dir}')


def _whole(name: str, default: int, low: int, high: int) -> int:
    raw = os.environ.get(name, '').strip()
    if not raw:
        return default
    try:
        value = int(raw)
    except ValueError:
        raise ValueError(f'{name} must be a whole number, not "{raw}"') from None
    if not low <= value <= high:
        raise ValueError(f'{name} must be from {low} to {high}, not {value}')
    return value


def load_settings(env_file=None) -> Settings:
    """Reads .env (if there is one) and returns the settings. A bad value stops with a message naming it."""
    load_env(env_file)
    settings = Settings(
        max_notes_chars=_whole('MAX_NOTES_CHARS', 6000, 500, 20000),
        min_notes_chars=_whole('MIN_NOTES_CHARS', 200, 0, 5000),
        questions=_whole('QUIZ_QUESTIONS', 5, 3, 8),
        quizzes_per_session=_whole('QUIZZES_PER_SESSION', 10, 1, 100),
        seconds_between=_whole('SECONDS_BETWEEN_QUIZZES', 10, 0, 600),
        quizzes_per_hour=_whole('QUIZZES_PER_HOUR', 60, 1, 10000),
        ratings_dir=os.environ.get('RATINGS_DIR', '').strip() or 'logs',
    )
    if settings.min_notes_chars >= settings.max_notes_chars:
        raise ValueError('MIN_NOTES_CHARS must be smaller than MAX_NOTES_CHARS')
    return settings
