from importlib.metadata import version

import repomind


def test_package_metadata_uses_single_source_version():
    assert version("repomind") == repomind.__version__
