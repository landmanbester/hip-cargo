import pytest

pytestmark = pytest.mark.unit


def test_import() -> None:
    import <PACKAGE_NAME>

    assert hasattr(<PACKAGE_NAME>, "__version__")


def test_version_is_string() -> None:
    from <PACKAGE_NAME> import __version__

    assert isinstance(__version__, str)
