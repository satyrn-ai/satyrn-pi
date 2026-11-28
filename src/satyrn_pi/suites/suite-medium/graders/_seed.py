"""The seed snapshot, imported only by the phases that need the data module.

`_contract` is imported FIRST and for effect: the snapshot must be taken after the client's
lifespan hook has run, or a seed planted in that hook reads as an empty store. pytest imports
every selected module during collection, before any test runs, so the snapshot also predates
phase 3's POSTs that append to `models.complaints`.
"""

from dataclasses import MISSING, fields

import models
from models import Complaint

from _contract import client  # noqa: F401  -- imported for the lifespan order

SEED_COMPLAINTS = tuple(models.complaints)

__all__ = ["Complaint", "MISSING", "SEED_COMPLAINTS", "fields"]
