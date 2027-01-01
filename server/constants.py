"""Shared constants for PIR records and the service."""

from __future__ import annotations

DOMAINS = {
    "00-Identity",
    "01-Cognition",
    "02-Communication",
    "03-Knowledge",
    "04-Projects",
    "05-Preferences",
    "06-Feedback",
    "07-Memory",
    "08-Evidence",
    "09-Dashboards",
    "10-Intellectual-Standards",
}

RECORD_TYPES = {
    "profile",
    "preference",
    "project",
    "decision",
    "feedback",
    "knowledge",
    "reference",
    "evidence",
    "memory",
    "standard",
    "dashboard",
    "template",
}

CONFIDENCE_LEVELS = {"confirmed", "observed", "hypothesis", "unverified"}
SENSITIVITY_LEVELS = {"general", "private", "restricted", "secret"}
