"""QuizMate: study notes in, a short checked multiple-choice quiz out.

quiz.py      the prompt, the JSON check with one repair request, and the grounding check
limits.py    note length, quizzes per visit and per hour
messages.py  what visitors see when something goes wrong
ratings.py   the anonymous ratings log and the owner's passcode check
settings.py  every limit, read from .env or the host's Secrets

app.py is the web page and make_quiz.py the terminal version; both use make_quiz().
"""
from .quiz import QuizError, QuizResult, make_quiz

__all__ = ['make_quiz', 'QuizResult', 'QuizError']
__version__ = '1.0'
