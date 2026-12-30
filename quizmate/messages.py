"""messages.py: what a visitor sees when something goes wrong. Plain words, no error codes, never a key.

The kinds come from aikit's LLMError (setup, auth, not_found, limit, bad_request, blocked, network, server) and from
quiz.py's QuizError (bad_json, ungrounded). The full technical message goes only to the "Details for the app owner"
box and the terminal; aikit's messages never contain the key.
"""

USER_MESSAGES = {
    'setup': 'The app is not set up yet: its owner needs to add a model and a key in the app settings.',
    'auth': 'The app could not sign in to the AI service. Its owner needs to check the key.',
    'not_found': 'The AI model this app uses was not found. Its owner needs to check the model name.',
    'limit': 'The free AI limit is used up for now. Please try again in a minute, or tomorrow if the daily limit is used up.',
    'bad_request': 'The AI service could not answer this request. Please try again, or try shorter notes.',
    'blocked': "The AI service's safety filter stopped this request. Try different notes.",
    'network': 'The app could not reach the AI service. Please try again in a minute.',
    'server': 'The AI service had a problem. Please try again in a minute.',
    'bad_json': 'The AI did not return a quiz the app could read, even after a second try. Please try again.',
    'ungrounded': ("None of the AI's questions could be matched to your notes, so none are shown. "
                   'Please try again, or try clearer notes.'),
}
OTHER = 'Something went wrong while making the quiz. Please try again.'


def for_user(kind: str) -> str:
    return USER_MESSAGES.get(kind, OTHER)
