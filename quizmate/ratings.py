"""ratings.py: the anonymous ratings log, one CSV row per rating.

What a row holds: the time (UTC, to the minute), a random session code, the app version, the model, how many questions
were asked for and shown, whether the repair request was used, the quiz score (if the visitor checked the answers),
the rating (up or down) and a reason picked from a fixed list.

What it never holds: names, emails, IP addresses, the notes, or anything else a visitor typed. The session code is
made at random when the page opens; it only shows which ratings came from the same visit.
"""
from __future__ import annotations

import csv
import hmac
import re
import tempfile
import threading
import time
from collections import Counter
from pathlib import Path

FIELDS = ['time_utc', 'session', 'app_version', 'model', 'questions_asked', 'questions_shown', 'repaired',
          'quiz_score', 'rating', 'reason']
RATINGS = ('up', 'down')
REASONS = ('', 'a wrong answer', 'a question not from my notes', 'confusing wording', 'too easy', 'too hard',
           'too slow', 'other')
FILE_NAME = 'ratings.csv'
_LOCK = threading.Lock()


def log_folder(preferred) -> Path:
    """The folder for the log: the preferred one if the app may write there, otherwise a folder in the system's
    temporary space. (Some hosts, such as a Hugging Face Docker Space, do not let the app write next to its code.)"""
    for folder in (Path(preferred), Path(tempfile.gettempdir()) / 'quizmate-ratings'):
        try:
            folder.mkdir(parents=True, exist_ok=True)
            probe = folder / '.write-test'
            probe.write_text('ok', encoding='utf-8')
            probe.unlink()
            return folder
        except OSError:
            continue
    raise OSError('There is no folder where the ratings can be saved.')


def make_row(*, session: str, app_version: str, model: str, questions_asked: int, questions_shown: int,
             repaired: bool, quiz_score: str, rating: str, reason: str = '', now: float | None = None) -> dict:
    """One log row. Refuses anything outside the fixed fields and lists, so no free text can slip in."""
    if not re.fullmatch(r'[0-9a-f]{8}', str(session)):
        raise ValueError('session must be the random 8-character code')
    if rating not in RATINGS:
        raise ValueError(f'rating must be one of {RATINGS}')
    if reason not in REASONS:
        raise ValueError('reason must be one of the listed reasons')
    if quiz_score and not re.fullmatch(r'\d{1,2}/\d{1,2}', str(quiz_score)):
        raise ValueError('quiz_score must look like 4/5, or be empty')
    stamp = time.strftime('%Y-%m-%d %H:%M', time.gmtime(time.time() if now is None else now))
    return {'time_utc': stamp, 'session': session, 'app_version': str(app_version)[:12], 'model': str(model)[:80],
            'questions_asked': int(questions_asked), 'questions_shown': int(questions_shown),
            'repaired': 'yes' if repaired else 'no', 'quiz_score': quiz_score or '', 'rating': rating, 'reason': reason}


def save_rating(row: dict, folder) -> Path:
    """Adds the row to folder/ratings.csv (with the header line the first time) and returns the file's path."""
    path = Path(folder) / FILE_NAME
    with _LOCK:
        new = not path.exists() or path.stat().st_size == 0
        with path.open('a', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=FIELDS, extrasaction='raise')
            if new:
                writer.writeheader()
            writer.writerow(row)
    return path


def summary(path) -> dict:
    """Counts for the owner: total, up, down, and the reasons given with a thumbs down."""
    path = Path(path)
    if not path.exists():
        return {'total': 0, 'up': 0, 'down': 0, 'reasons': {}}
    with path.open(newline='', encoding='utf-8') as f:
        rows = list(csv.DictReader(f))
    ratings = Counter(r.get('rating', '') for r in rows)
    reasons = Counter(r.get('reason', '') for r in rows if r.get('rating') == 'down' and r.get('reason'))
    return {'total': len(rows), 'up': ratings['up'], 'down': ratings['down'], 'reasons': dict(reasons.most_common())}


def passcode_ok(given: str, expected: str) -> bool:
    """True only when a passcode is set and the one given matches it (compared in constant time)."""
    if not expected or not given:
        return False
    return hmac.compare_digest(given.encode('utf-8'), expected.encode('utf-8'))
