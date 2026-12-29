import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from retriever import load_data  # noqa: E402


@pytest.fixture(scope="session")
def collection(tmp_path_factory):
    return load_data(tmp_path_factory.mktemp("db"))
