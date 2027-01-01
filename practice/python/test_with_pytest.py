import pytest


def test_always_passes():
    assert True

@pytest.mark.xfail(reason="This test is expected to fail")
def test_always_fails():
    assert False