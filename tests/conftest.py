from pathlib import Path

import pytest

from uniassist.bot import load_bot
from uniassist.config import Config
from uniassist.index import build_index

SAMPLE = Path(__file__).parent.parent / "data" / "sample_corpus.txt"


@pytest.fixture()
def cfg(tmp_path):
    return Config.from_env(corpus_path=SAMPLE, index_dir=tmp_path / "index")


@pytest.fixture()
def bot(cfg):
    build_index(cfg, log=lambda *_: None)
    return load_bot(cfg)
