import os

os.environ["BRIEFREADY_TESTING"] = "1"
os.environ["RATE_LIMIT"] = "1000"

import pytest

from backend.config import settings
from backend.models import Source
from backend.rules.pipeline import analyse


@pytest.fixture(autouse=True)
def clean_settings(tmp_path):
    settings.gemini_key, settings.supabase_url, settings.supabase_key = "", "", ""
    settings.gemini_use = "leftovers"
    settings.local_mode, settings.local_db = True, str(tmp_path / "test.db")


@pytest.fixture
def read():
    return lambda text, **kw: analyse([Source(id="s1", type="text", content=text)], [], **kw)


def get(analysis, concept="", key=""):
    return next((i for i in analysis.items if (concept and i.concept == concept) or (key and i.key == key)), None)
