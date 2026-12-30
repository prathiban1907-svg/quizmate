"""app.py: QuizMate, the web page. Paste study notes, get a short multiple-choice quiz, check it, rate it.

    pip install -r requirements.txt
    streamlit run app.py

On your computer the settings come from .env. Online they come from the host's Secrets (guides/deploying.md).
"""
from __future__ import annotations

import os
import sys
import uuid
from pathlib import Path

import streamlit as st

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

# Streamlit Community Cloud keeps keys in the app's Secrets. Copy the simple ones into the environment, where aikit
# and the settings look for them. On your own computer there is usually no secrets file, and .env is used instead.
try:
    if st.secrets.load_if_toml_exists():
        for _name, _value in st.secrets.items():
            if _name.isupper() and isinstance(_value, (str, int, float)):
                os.environ.setdefault(_name, str(_value))
except Exception:  # an older or newer Streamlit without this method, or an unreadable secrets file
    pass

from aikit import LLMError, Model  # noqa: E402
from quizmate import QuizError, __version__, make_quiz  # noqa: E402
from quizmate.limits import AppLimit, SessionLimit, check_notes  # noqa: E402
from quizmate.messages import for_user  # noqa: E402
from quizmate.ratings import FILE_NAME, REASONS, log_folder, make_row, passcode_ok, save_rating, summary  # noqa: E402
from quizmate.settings import load_settings  # noqa: E402

AI_NOTICE = ('QuizMate writes a short quiz from your notes with an AI model. AI can be wrong: every answer shows the '
             'words from your notes it is based on, so check them. Do not paste personal information.')
SAMPLES = {p.stem.replace('-', ' ').capitalize(): p for p in sorted((HERE / 'notes').glob('*.md'))}
MAX_PASSCODE_TRIES = 5

st.set_page_config(page_title='QuizMate: a quiz from your notes')
st.title('QuizMate')
st.caption(AI_NOTICE)


@st.cache_resource(show_spinner=False)
def get_model() -> Model:
    return Model()


@st.cache_resource(show_spinner=False)
def get_app_limit(most: int) -> AppLimit:
    return AppLimit(most)  # one for the whole app, shared by every visitor


@st.cache_resource(show_spinner=False)
def get_log_folder(name: str) -> Path:
    folder = Path(name)
    return log_folder(folder if folder.is_absolute() else HERE / folder)


def report(kind: str, details: str) -> None:
    """The visitor sees a plain message and a short code. The details go to the app's log (the terminal on your
    computer, the logs panel online), never to the page: they are for you, not for every visitor."""
    st.error(for_user(kind))
    st.caption(f'Code for the app owner: {kind}')
    print(f'[quizmate] {kind}: {details}', file=sys.stderr, flush=True)


try:
    settings = load_settings()
    model = get_model()
except (LLMError, ValueError) as err:
    report('setup', str(err))
    st.stop()

ss = st.session_state
if 'session_code' not in ss:
    ss.session_code = uuid.uuid4().hex[:8]  # random: it only links ratings from the same visit
    ss.limit = SessionLimit(settings.quizzes_per_session, settings.seconds_between)
    ss.passcode_tries = 0
app_limit = get_app_limit(settings.quizzes_per_hour)
try:
    ratings_folder = get_log_folder(settings.ratings_dir)
except OSError:
    ratings_folder = None

# ------------------------------------------------------------------------------------------------------ sidebar ---
with st.sidebar:
    st.subheader('About this app')
    st.write(f'Model: {model.name}')
    st.write(f'Notes: up to {settings.max_notes_chars:,} characters. Quizzes left in this visit: {ss.limit.left} '
             f'(one every {settings.seconds_between} seconds at most).')
    if model.provider == 'offline':
        st.warning('Practice stand-in: not an AI. Set LLM_PROVIDER for real quizzes.')
    st.caption('Ratings are saved without names or notes: only the time, a random visit code, the quiz size, your '
               'score and your rating.')
    with st.expander('For the app owner'):
        expected = os.environ.get('RATINGS_PASSCODE', '')
        if ratings_folder is None:
            st.write('Ratings cannot be saved on this host.')
        elif not expected:
            st.write('Set RATINGS_PASSCODE in .env or in the Secrets to download the ratings here.')
        elif ss.passcode_tries >= MAX_PASSCODE_TRIES:
            st.write('Too many wrong passcodes. Reload the page to try again.')
        else:
            given = st.text_input('Passcode', type='password', key='passcode')
            if given and passcode_ok(given, expected):
                log = ratings_folder / FILE_NAME
                counts = summary(log)
                st.write(f'Ratings: {counts["total"]} ({counts["up"]} up, {counts["down"]} down).')
                if counts['total']:
                    st.download_button('Download ratings.csv', log.read_bytes(), file_name='ratings.csv',
                                       mime='text/csv')
                st.caption(f'Saved in `{ratings_folder}`. On a free host this disk is temporary: download the file '
                           'after every test session.')
            elif given:
                if ss.get('last_wrong') != given:  # count each wrong passcode once, not on every rerun
                    ss.passcode_tries += 1
                    ss.last_wrong = given
                st.error('Wrong passcode.')

# ----------------------------------------------------------------------------------------------------- 1. notes ---
st.subheader('1. Your notes')


def use_sample() -> None:
    choice = ss.get('sample')
    if choice in SAMPLES:
        ss.notes = SAMPLES[choice].read_text(encoding='utf-8')


st.selectbox('Try a sample, or paste your own notes below', ['(my own notes)'] + list(SAMPLES), key='sample',
             on_change=use_sample)
# No max_chars on the box: it would cut a long paste short without a word. check_notes() refuses it with a message.
notes = st.text_area('Your notes', key='notes', height=260,
                     placeholder=f'Paste the notes you want to revise, up to {settings.max_notes_chars:,} characters: '
                                 'one topic at a time works best.')
count = st.slider('Number of questions', 3, 8, settings.questions)
language = st.radio('Quiz language', ['English', 'Tamil'], horizontal=True, key='language')

if st.button('Make my quiz', type='primary'):
    refusal = check_notes(notes, settings.min_notes_chars, settings.max_notes_chars) or ss.limit.refusal()
    if not refusal and not app_limit.take():
        refusal = 'This app has made all the quizzes it allows for this hour. Please try again later.'
    if refusal:
        st.warning(refusal)
    else:
        ss.limit.record()
        try:
            with st.spinner('Writing your quiz...'):
                result = make_quiz(model, notes.strip(), count, language)
        except QuizError as err:
            report(err.kind, f'{err} | ' + ' | '.join(err.problems[:5]))
        except LLMError as err:
            report(err.kind, str(err))
        else:
            ss.quiz = result
            ss.quiz_id = uuid.uuid4().hex[:6]
            ss.pop('score', None)

# ------------------------------------------------------------------------------------------------------ 2. quiz ---
result = ss.get('quiz')
if result is not None:
    qid = ss.quiz_id
    st.subheader('2. Your quiz')
    if result.practice:
        st.warning('Practice run: these questions were made by the offline stand-in, not an AI.')
    if result.dropped:
        st.info(f'{len(result.dropped)} question(s) were left out because the words they quoted are not in your notes.')
    with st.form(f'quiz-{qid}'):
        for i, q in enumerate(result.questions):
            st.markdown(f'**{i + 1}. {q["question"]}**')
            st.radio(f'Answer to question {i + 1}', range(4), format_func=lambda k, q=q: q['options'][k],
                     index=None, key=f'{qid}-answer-{i}', label_visibility='collapsed')
        checked = st.form_submit_button('Check my answers')
    if checked:
        ss.score = (qid, sum(ss.get(f'{qid}-answer-{i}') == q['answer_index'] for i, q in enumerate(result.questions)))
    if ss.get('score', (None,))[0] == qid:
        for i, q in enumerate(result.questions):
            right = q['options'][q['answer_index']]
            if ss.get(f'{qid}-answer-{i}') == q['answer_index']:
                st.success(f'{i + 1}. Right: {right}')
            else:
                st.error(f'{i + 1}. The answer is: {right}')
            st.caption(f'{q["explanation"]} From your notes: "{q["source_quote"]}"')
        st.write(f'**Score: {ss.score[1]} of {len(result.questions)}.** AI can be wrong: if an answer does not match '
                 'your notes, trust your notes.')

    # ---------------------------------------------------------------------------------------------- 3. rating ---
    st.subheader('3. Was this quiz useful?')
    if ratings_folder is None:
        st.caption('Ratings cannot be saved on this host.')
    elif ss.get('rated') == qid:
        st.write('Thank you. Your rating was saved without your name or your notes.')
    else:
        thumbs = st.feedback('thumbs', key=f'{qid}-thumbs')
        reason = st.selectbox('What was the main problem? (optional)', REASONS, key=f'{qid}-reason',
                              format_func=lambda r: r or '(nothing in particular)')
        if st.button('Send my rating', disabled=thumbs is None):
            score = ss.get('score', (None, 0))
            row = make_row(session=ss.session_code, app_version=__version__, model=result.model,
                           questions_asked=result.asked, questions_shown=len(result.questions),
                           repaired=result.repaired, rating='up' if thumbs == 1 else 'down', reason=reason,
                           quiz_score=f'{score[1]}/{len(result.questions)}' if score[0] == qid else '')
            try:
                save_rating(row, ratings_folder)
            except OSError as err:
                st.error('Your rating could not be saved. Please try again.')
                print(f'[quizmate] rating not saved: {err}', file=sys.stderr, flush=True)
            else:
                ss.rated = qid
                st.rerun()

st.divider()
st.caption(f'QuizMate {__version__}. {AI_NOTICE}')
