"""The shared fixtures Medium's checks read.

Re-earned for this port from the pinned source's `grader/_contract.py` at `0e4a9b68`; the
names and the two helpers are the checks' vocabulary. Importing `app` here is what makes a
copy outside the workspace grade the candidate rather than itself, and entering the client
at import runs the lifespan before any snapshot is taken.
"""

from starlette.testclient import TestClient
from turbohtml import Doctype

from app import app

client = TestClient(app)
client.__enter__()  # run the lifespan/startup before the first snapshot

TAGLINE = "Come in. Sit down. Tell us about your human."
SEED_COMPLAINT = "Scope creep never ends."


def _normalized_text(element) -> str:
    return " ".join(element.text.split())


def _has_html5_doctype(document) -> bool:
    return any(
        isinstance(node, Doctype) and node.name.casefold() == "html"
        for node in document.children
    )
