"""Runs all three rules over the sample data and checks each candidate gets exactly the right tags."""

import pytest

from backend.models import MatchType as M
from tests import sample_data as d

EXPECTED = {
    "c_producer": {M.PRODUCER_MATCH},
    "c_prod_case": {M.PRODUCER_MATCH},
    "c_other": set(),
    "c_bpm_125": {M.BPM_MATCH},
    "c_bpm_115": {M.BPM_MATCH},
    "c_bpm_126": set(),
    "c_bpm_114": set(),
    "c_playlist": {M.PLAYLIST_MATCH},
    "c_other_pl": set(),
    "c_all": {M.PRODUCER_MATCH, M.BPM_MATCH, M.PLAYLIST_MATCH},
    "c_nodata": set(),
}


@pytest.mark.parametrize("candidate", d.ALL_CANDIDATES, ids=lambda c: c.id)
def test_each_candidate_gets_exactly_the_expected_tags(candidate, source, producer_criterion,
                                                       bpm_criterion, playlist_criterion):
    tags = {
        c.type for c in (producer_criterion, bpm_criterion, playlist_criterion)
        if c.evaluate(source, candidate) is not None
    }
    assert tags == EXPECTED[candidate.id]


def test_expected_table_covers_every_sample_candidate():
    assert set(EXPECTED) == {c.id for c in d.ALL_CANDIDATES}
