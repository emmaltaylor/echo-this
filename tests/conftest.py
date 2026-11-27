import pytest

from backend.criteria import BpmCriterion, PlaylistCriterion, ProducerCriterion
from tests import sample_data as d
from tests.fakes import FakeProvider


@pytest.fixture
def source():
    return d.SOURCE


@pytest.fixture
def provider():
    return FakeProvider([d.SOURCE, *d.ALL_CANDIDATES], playlists=d.PLAYLISTS, urls=d.URLS)


@pytest.fixture
def producer_criterion():
    return ProducerCriterion()


@pytest.fixture
def bpm_criterion():
    return BpmCriterion()


@pytest.fixture
def playlist_criterion(provider):
    return PlaylistCriterion(provider)


@pytest.fixture
def service(provider):
    from backend.service import RecommendationService
    return RecommendationService(provider, [ProducerCriterion(), BpmCriterion(), PlaylistCriterion(provider)])
