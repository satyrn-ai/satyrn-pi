"""The shared fixtures Easy's four checks read.

Re-earned for this port from the pinned source's `grader/_contract.py`; the constants and
the two helpers are the assertions' vocabulary, not their logic. Importing `app` here is
what makes the copy outside the workspace grade the candidate rather than itself.
"""

from starlette.testclient import TestClient
from turbohtml import Doctype

from app import app

client = TestClient(app)
client.__enter__()  # run the lifespan/startup before the first snapshot

TAGLINE = "Come in. Sit down. Tell us about your human."


def _normalized_text(element) -> str:
    return " ".join(element.text.split())


def _has_html5_doctype(document) -> bool:
    return any(
        isinstance(node, Doctype) and node.name.casefold() == "html"
        for node in document.children
    )
