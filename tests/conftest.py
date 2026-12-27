from __future__ import annotations

from pathlib import Path

import pytest

DATA = Path(__file__).parent / "data"


@pytest.fixture
def valid_xml() -> str:
    return (DATA / "valid.xml").read_text(encoding="utf-8")


@pytest.fixture
def envelope_xml() -> str:
    return (DATA / "envelope.xml").read_text(encoding="utf-8")
