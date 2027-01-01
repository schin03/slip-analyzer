import pytest

from app.config import Settings
from app.providers import get_provider
from app.providers.mock import MockOddsProvider


def test_mock_returns_mock_provider():
    provider = get_provider(Settings(odds_provider="mock"))
    assert isinstance(provider, MockOddsProvider)


def test_unknown_provider_raises():
    with pytest.raises(ValueError):
        get_provider(Settings(odds_provider="nope"))
