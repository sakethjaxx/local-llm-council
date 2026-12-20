"""The consensus gate must notice a dissenter however the model formats the stance."""
import asyncio
from unittest.mock import patch

import numpy as np
import pytest

import smart_phase

AGREE = "## RISKS\nsame text\n## POSITION\n- SHIP, looks fine"


class IdenticalEmbedder:
    """Every text embeds the same, so only the stated positions can stop a skip."""

    def encode(self, texts):
        return np.ones((len(texts), 3))


def skips(*analyses):
    with patch.object(smart_phase, "get_embedder", return_value=IdenticalEmbedder()):
        return asyncio.run(smart_phase.should_skip(dict(enumerate(analyses))))[0]


DISSENTS = [
    "## POSITION\nBLOCK", "## POSITION\n- `BLOCK`: no auth", "## POSITION\n**BLOCK**", "## POSITION\n- **BLOCK** no auth",
    "## POSITION\n> BLOCK", "## POSITION\nI recommend BLOCK.", "## POSITION: BLOCK", "### Position\nblock",
    "**POSITION**\nBLOCK", "**POSITION:** BLOCK", "## 4. POSITION\nBLOCK", "## Final Position\nBLOCK",
    "POSITION - BLOCK", "## POSITION\n\n* __BLOCK__ no auth",
]


@pytest.mark.parametrize("dissent", DISSENTS)
def test_formatted_dissent_is_read_and_forces_debate(dissent):
    assert smart_phase._position(dissent) == "BLOCK"
    assert not skips(AGREE, AGREE, dissent)


@pytest.mark.parametrize("unclear", [
    "## POSITION\nSHIP / REVISE / BLOCK", "## POSITION\nSHIP or BLOCK", "## POSITION\nDo not SHIP this",
    "## POSITION\nNot sure yet", "## POSITION\n", "## RISKS\nno position section",
])
def test_unreadable_stance_next_to_a_clear_one_forces_debate(unclear):
    assert smart_phase._position(unclear) is None
    assert not skips(AGREE, AGREE, unclear)


def test_unanimous_council_still_skips_whatever_the_formatting():
    assert skips(AGREE, "### Position\n**SHIP**", "**POSITION:** `SHIP` nothing to BLOCK on")


def test_word_position_in_prose_is_not_a_heading():
    assert smart_phase._position("## RISKS\nPosition sizes BLOCK trades\n## POSITION\nSHIP") == "SHIP"
