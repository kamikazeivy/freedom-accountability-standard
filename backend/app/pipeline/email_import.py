"""Gmail import — NOT IMPLEMENTED in this pass.

Intended shape (see docs/ARCHITECTURE.md section 4.2/7): the Android client
runs standard Google Sign-In with the Gmail readonly scope, hands the OAuth
token to POST /api/v1/import/gmail, and this module calls the Gmail API
server-side to pull matching messages, turning each into an Item(kind="email")
with attachments as child Items. Left as an explicit stub rather than a fake
success path — wire up google-api-python-client here in the follow-up pass.
"""


def import_gmail_messages(oauth_token: str, query: str) -> list[dict]:
    raise NotImplementedError("Gmail import is scaffolded but not implemented yet.")
