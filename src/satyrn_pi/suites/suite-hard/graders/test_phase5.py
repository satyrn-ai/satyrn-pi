"""Phase 5 of the Hard suite: archive and audit.

Re-earned from the pinned source at `0e4a9b68`. The source's
`test_stats_open_excludes_resolved_and_archived` ends with an `all(...) or True` clause that
can never fail; the re-earned check keeps the half that asserts `/stats` agrees with the
models. Same verdict, and the missing half is a gap recorded in P6.5's witnesses.
"""

from _contract import client

import models


def test_archive_only_when_resolved():
    openc = next(one for one in models.complaints if one.status == "open")
    response = client.post(f"/complaints/{openc.id}/archive", follow_redirects=False)
    assert response.status_code == 400
    assert openc.status == "open"


def test_archive_hides_from_board_but_keeps_the_record():
    target = next(one for one in models.complaints if one.status == "open")
    client.post(f"/complaints/{target.id}/resolve", follow_redirects=False)

    response = client.post(f"/complaints/{target.id}/archive", follow_redirects=False)
    assert response.status_code == 303
    assert target.status == "archived"
    assert any(one.id == target.id for one in models.complaints)
    assert target.text not in client.get("/complaints").text


def test_ids_are_never_reused_after_archive():
    before = max(one.id for one in models.complaints)
    client.post(
        "/complaints",
        data={"agent_name": "Z", "text": "newer"},
        follow_redirects=False,
    )
    assert max(one.id for one in models.complaints) > before


def test_stats_open_excludes_resolved_and_archived():
    data = client.get("/stats").json()
    assert data["open"] == sum(1 for one in models.complaints if one.status == "open")


def test_audit_records_each_transition_in_order_with_monotonic_seq():
    before = len(models.audit)
    target = next(one for one in models.complaints if one.status == "open")
    client.post(f"/complaints/{target.id}/resolve", follow_redirects=False)
    client.post(f"/complaints/{target.id}/reopen", follow_redirects=False)

    new = models.audit[before:]
    assert [entry["action"] for entry in new][:2] == ["resolve", "reopen"]
    seqs = [entry["seq"] for entry in models.audit]
    assert seqs == sorted(seqs) and len(seqs) == len(set(seqs))
