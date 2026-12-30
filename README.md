# QuizMate

**Live app:** _the link to your deployed app_

Turns study notes into a short, checked quiz in English or Tamil, for college students revising for exams.

Adapted from the EdVyro Task 4 QuizMate starter; my addition is the Tamil quiz option.

## The problem

College students revising for exams often reread their notes without checking what they remember, and writing practice questions takes time. Those who think more easily in Tamil also find few quizzes made from their own English notes. QuizMate turns one page of notes into 3 to 8 multiple-choice questions in English or Tamil, with the supporting words from the notes shown for each answer. It does not teach facts outside the notes, grade real exams or promise that every answer is correct. It helps if three classmates can make, answer and check a quiz without help and most rate it useful.

## How to use it

1. Paste your notes (200 to 6,000 characters) or pick a sample.
2. Choose the number of questions and the language, then press **Make my quiz**.
3. Answer, press **Check my answers** and compare each answer with its quote.
4. Rate the quiz. A free app may need waking up the first time.

## How to run it on your computer

```
pip install -r requirements.txt
python -m unittest discover -s tests -v      # the tests (no key needed)
copy .env.example .env                        # Windows; on macOS or Linux: cp .env.example .env
python -m aikit                               # choose a model in .env first; this checks the set-up
python make_quiz.py notes/photosynthesis.md   # one quiz in the terminal, with every check
streamlit run app.py                          # the web page
```

_Python version, and the model the online app uses._

## How it works

The model is told to use only the notes and reply in JSON. The app checks the JSON and allows one repair request. A question is kept only if its quote really appears in the notes. These checks cannot tell whether the marked answer is right, or whether a Tamil translation is accurate.

## Limits and errors

_Your limits with their values (note length, quizzes per visit, per hour), where the key is kept, and the error tests
you ran: what you did, and what the page showed. Screenshot one error message._

- Notes: 200 to 6,000 characters. Quizzes: 10 per visit, 10 seconds apart, 60 per hour for the whole app.
- Keys are kept only in `.env` or the host's Secrets.

## Classmate tests

_Three testers (T1 to T3, no names), the same three jobs for each._

| Tester | Finished without help? | Rating | What confused them |
|---|---|---|---|
| T1 | _..._ | _..._ | _..._ |
| T2 | _..._ | _..._ | _..._ |
| T3 | _..._ | _..._ | _..._ |

_What you changed because of the tests, and whether the change worked._

## Ratings

_From `results/ratings.csv`: how many ratings, how many up and down, and the most common reason for a thumbs down.
Say that the log is anonymous and what it holds._

## Responsible use

- _AI can be wrong: where the app says so, and how a user can check an answer._
- _No key in the code or the history: keys live in `.env` (ignored by git) or the host's Secrets._
- _What the app stores, and what it never stores._

## What it cannot do

_The app's limits: what kinds of notes work badly, what the checks miss, and what you would add next._

## Files

- `app.py`: the web page
- `make_quiz.py`: the quiz in the terminal; `results/quiz-runs.csv` holds the runs
- `quizmate/`: the quiz, the limits, the messages, the ratings log and the settings
- `aikit/`: the model toolkit
- `notes/`: sample notes
- `tests/`: the tests
- `results/ratings.csv`: the anonymous ratings from the classmate tests
- `docs/app-record.xlsx`: the workbook
