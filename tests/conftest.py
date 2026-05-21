"""
pytest configuration for the Guardian test suite.

asyncio_mode = "auto" makes every async def test automatically awaited —
no per-test @pytest.mark.asyncio decorator required by pytest-asyncio >= 0.21.
"""
import pytest


def pytest_configure(config: pytest.Config) -> None:
    config.addinivalue_line(
        "markers",
        "asyncio: mark test as async (auto-collected in asyncio_mode=auto)",
    )
