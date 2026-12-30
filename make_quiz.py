"""make_quiz.py: make a quiz from a notes file in the terminal, with the same checks as the web page.

    python make_quiz.py notes/photosynthesis.md                     one quiz, printed with its checks
    python make_quiz.py notes/photosynthesis.md --n 3 --show-json   also print the JSON the model returned
    python make_quiz.py notes/*.md --repeat 2                       every notes file twice

Every run is added to results/quiz-runs.csv (for the Model runs sheet of the workbook), and every quiz is saved in
results/quizzes/ as JSON. Output from the offline stand-in is marked PRACTICE RUN: it is not an AI.
"""
from __future__ import annotations

import argparse
import csv
import glob
import json
import os
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from aikit import LLMError, Model  # noqa: E402
from quizmate import QuizError, make_quiz  # noqa: E402
from quizmate.limits import check_notes  # noqa: E402
from quizmate.settings import load_settings  # noqa: E402

PAUSE = {'gemini': 4.5, 'groq': 2.5}  # seconds between requests, to stay under free per-minute limits
COLUMNS = ['run', 'time_utc', 'notes_file', 'model', 'first_reply_ok', 'repaired', 'asked', 'shown', 'left_out',
           'calls', 'seconds', 'problem']
STOP_KINDS = {'setup', 'auth', 'not_found', 'network'}  # no point trying the next file


def expand(patterns: list[str]) -> list[str]:
    """notes/*.md works on Windows too, where the terminal does not expand * itself."""
    paths = []
    for pattern in patterns:
        paths += sorted(glob.glob(pattern)) if any(c in pattern for c in '*?[') else [pattern]
    return paths


def show(result, path: str) -> None:
    extra = f', repaired after: {"; ".join(result.first_problems[:2])}' if result.repaired else ''
    print(f'\n=== {path}: {len(result.questions)} of {result.asked} questions shown, {result.calls} model call(s), '
          f'{result.seconds:.1f} s{extra}')
    for i, q in enumerate(result.questions, 1):
        print(f'\n{i}. {q["question"]}')
        for k, option in enumerate(q['options']):
            print(f'   {"*" if k == q["answer_index"] else " "} {"ABCD"[k]}) {option}')
        print(f'   Why: {q["explanation"]}')
        print(f'   From the notes: "{q["source_quote"]}"')
    for d in result.dropped:
        print(f'\nLeft out ({d["why"]}): {d["question"]}\n   The quote it gave: "{d["source_quote"]}"')


def save_runs(rows: list[dict], out: Path) -> Path:
    path = out / 'quiz-runs.csv'
    new = not path.exists() or path.stat().st_size == 0
    with path.open('a', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS)
        if new:
            writer.writeheader()
        writer.writerows(rows)
    return path


def next_run_number(out: Path) -> int:
    path = out / 'quiz-runs.csv'
    if not path.exists():
        return 1
    with path.open(newline='', encoding='utf-8') as f:
        return sum(1 for _ in csv.DictReader(f)) + 1


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description='Make quizzes from notes files with the checks the web page uses.')
    parser.add_argument('files', nargs='+', help='notes files (Markdown or plain text); patterns such as notes/*.md work')
    parser.add_argument('--n', type=int, help='questions per quiz, 3 to 8 (default: QUIZ_QUESTIONS, or 5)')
    parser.add_argument('--repeat', type=int, default=1, help='how many times to run every file (default 1)')
    parser.add_argument('--pause', type=float, help='seconds between requests (default: 4.5 Gemini, 2.5 Groq, 0 local)')
    parser.add_argument('--show-json', action='store_true', help='also print the questions as JSON')
    parser.add_argument('--out', default='results', help='folder for quiz-runs.csv and quizzes/ (default: results)')
    args = parser.parse_args(argv)
    if (sys.stdout.encoding or '').lower().replace('-', '') != 'utf8':
        sys.stdout.reconfigure(errors='replace')
    try:
        settings = load_settings()
        model = Model()
    except (LLMError, ValueError) as err:
        print(f'Problem: {err}')
        return 1
    n = args.n or settings.questions
    if not 3 <= n <= 8:
        print('Problem: --n must be from 3 to 8.')
        return 1
    paths = expand(args.files)
    missing = [p for p in paths if not Path(p).is_file()]
    if missing or not paths:
        print(f'Problem: no such file: {", ".join(missing) or " ".join(args.files)}')
        return 1
    out = Path(args.out)
    (out / 'quizzes').mkdir(parents=True, exist_ok=True)
    print(f'Model: {model.describe()}')
    if model.provider == 'offline':
        print('PRACTICE RUN: the offline stand-in is not an AI. Set LLM_PROVIDER in .env for real quizzes.')
    pause = args.pause if args.pause is not None else float(os.environ.get('LLM_PAUSE') or PAUSE.get(model.provider, 0))
    run = next_run_number(out)
    rows: list[dict] = []
    stop = False
    for _ in range(max(1, args.repeat)):
        for path in paths:
            notes = Path(path).read_text(encoding='utf-8-sig')
            row = {'run': run, 'time_utc': time.strftime('%Y-%m-%d %H:%M', time.gmtime()),
                   'notes_file': Path(path).name, 'model': model.name, 'asked': n}
            problem = check_notes(notes, settings.min_notes_chars, settings.max_notes_chars)
            if problem:
                print(f'\n=== {path}: {problem}')
                rows.append(row | {'problem': 'notes refused'})
                run += 1
                continue
            if rows and pause:
                time.sleep(pause)
            try:
                result = make_quiz(model, notes, n)
            except (LLMError, QuizError) as err:
                print(f'\n=== {path}: {err.kind}: {err}')
                rows.append(row | {'problem': err.kind})
                run += 1
                if isinstance(err, LLMError) and err.kind in STOP_KINDS:
                    stop = True
                    break
                continue
            show(result, path)
            if args.show_json:
                print(json.dumps({'questions': result.questions}, ensure_ascii=False, indent=2))
            saved = {'notes_file': Path(path).name, 'model': result.model, 'practice': result.practice,
                     'asked': result.asked, 'repaired': result.repaired, 'first_problems': result.first_problems,
                     'questions': result.questions, 'left_out': result.dropped}
            (out / 'quizzes' / f'{Path(path).stem}-run{run}.json').write_text(
                json.dumps(saved, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
            rows.append(row | {'first_reply_ok': 'no' if result.repaired else 'yes',
                               'repaired': 'yes' if result.repaired else 'no', 'shown': len(result.questions),
                               'left_out': len(result.dropped), 'calls': result.calls, 'seconds': result.seconds})
            run += 1
        if stop:
            break
    path = save_runs(rows, out)
    made = [r for r in rows if 'shown' in r]
    print(f'\nRuns: {len(rows)}. Quizzes made: {len(made)}. First reply usable: '
          f'{sum(r["first_reply_ok"] == "yes" for r in made)} of {len(made)}. Questions shown: '
          f'{sum(r["shown"] for r in made)} of {sum(r["asked"] for r in made)} asked for. Saved in {path}.')
    return 0 if made else 1


if __name__ == '__main__':
    sys.exit(main())
