"""Provenance policy for automatic prompt context injection."""

from __future__ import annotations


def requires_owner_approval(
    record_type: str,
    confidence: str,
    verification: str,
) -> bool:
    """Return True when external evidence lacks owner approval for automatic context."""
    if record_type != "evidence":
        return False
    approved = confidence == "confirmed" and verification != "retrieved-source"
    return not approved


def is_auto_context_allowed(
    record_type: str,
    confidence: str,
    verification: str,
) -> bool:
    return not requires_owner_approval(record_type, confidence, verification)


# SQL predicates for queries that use the `records` table with alias `r`.
AUTO_CONTEXT_ALLOWED_SQL = (
    "(r.record_type != 'evidence' "
    "OR (r.confidence = 'confirmed' AND r.verification != 'retrieved-source'))"
)
EXTERNAL_REQUIRES_APPROVAL_SQL = (
    "(r.record_type = 'evidence' "
    "AND NOT (r.confidence = 'confirmed' AND r.verification != 'retrieved-source'))"
)
