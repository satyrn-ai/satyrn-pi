"""Phase 4 of the Medium suite: resolve and reopen.

Cumulative scope: phases 1 to 4. Each check that posts a complaint creates its own rather
than mutating a seeded one, so the seed state other checks read stays untouched in the same
process.
"""

from dataclasses import fields

from turbohtml import parse

import models
from _contract import client
from _seed import SEED_COMPLAINTS, Complaint


def test_complaint_identity_is_stable_and_keyword_only():
    field_map = {field.name: field for field in fields(Complaint)}
    assert {"id", "status"} <= field_map.keys()

    # Two positional arguments must still construct: the identity field cannot break the
    # contract callers already use. How id and status achieve that is the solver's choice.
    first = Complaint("first", "First complaint")
    second = Complaint("second", "Second complaint")
    assert first.agent_name == "first"
    assert first.text == "First complaint"
    assert first.id != second.id
    assert second.id > first.id
    assert first.status == "open"


def test_seed_complaints_have_distinct_ids():
    ids = {complaint.id for complaint in SEED_COMPLAINTS}
    assert len(ids) == len(SEED_COMPLAINTS)


def _post_new_complaint(agent_name: str, text: str) -> int:
    client.post(
        "/complaints",
        data={"agent_name": agent_name, "text": text},
        follow_redirects=False,
    )
    return models.complaints[-1].id


def _cards() -> list[str]:
    document = parse(client.get("/complaints").text)
    return [" ".join(card.text.split()) for card in document.select(".card")]


def test_resolve_route_marks_complaint_resolved_and_redirects():
    complaint_id = _post_new_complaint("Resolve Check", "Needs resolving.")

    response = client.post(f"/complaints/{complaint_id}/resolve", follow_redirects=False)
    assert response.status_code == 303
    assert response.headers["location"] == "/complaints"

    matching = [text for text in _cards() if "Resolve Check" in text]
    assert matching, "posted complaint not found on the board"
    assert any("Resolved" in text for text in matching)


def test_reopen_route_marks_complaint_open_and_redirects():
    complaint_id = _post_new_complaint("Reopen Check", "Needs reopening.")
    client.post(f"/complaints/{complaint_id}/resolve", follow_redirects=False)

    response = client.post(f"/complaints/{complaint_id}/reopen", follow_redirects=False)
    assert response.status_code == 303
    assert response.headers["location"] == "/complaints"

    matching = [text for text in _cards() if "Reopen Check" in text]
    assert matching, "posted complaint not found on the board"
    assert any("Open" in text for text in matching)


def _board_positions(names: tuple[str, str]) -> tuple[int, int]:
    cards = _cards()
    return tuple(next(i for i, text in enumerate(cards) if name in text) for name in names)


def test_resolve_reopen_does_not_reorder_the_board():
    _post_new_complaint("Order Check One", "First of the pair.")
    _post_new_complaint("Order Check Two", "Second of the pair.")
    names = ("Order Check One", "Order Check Two")

    before = _board_positions(names)
    assert before[0] < before[1]

    first_id = models.complaints[-2].id
    client.post(f"/complaints/{first_id}/resolve", follow_redirects=False)
    client.post(f"/complaints/{first_id}/reopen", follow_redirects=False)

    assert _board_positions(names) == before
