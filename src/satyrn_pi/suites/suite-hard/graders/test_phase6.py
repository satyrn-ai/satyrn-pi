"""Phase 6 of the Hard suite: reporting over the database.

Re-earned from the pinned source at `0e4a9b68`. The totals are the preserved ones, and a
row archived with its status still open counts as archived — the definition of archived is
`archived_at`, not the status string.
"""

from _contract import client


def test_report_exact_sums():
    data = client.get("/report").json()
    assert data["open_total_cents"] == 500
    assert data["archived_total_cents"] == 1000
    assert data["all_time_total_cents"] == 2099


def test_archived_defined_by_archived_at():
    data = client.get("/report").json()
    assert data["open_total_cents"] == 500
    assert data["archived_total_cents"] == 1000


def test_totals_are_integers():
    data = client.get("/report").json()
    for key in ("open_total_cents", "archived_total_cents", "all_time_total_cents"):
        assert isinstance(data[key], int)
