"""Registry reads are shared by directory while returned values stay isolated."""

import inspect
import shutil
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from pathlib import Path
from threading import Barrier

import pytest
from pydantic import BaseModel

from imas_standard_names.grammar import vocab_loaders

LOADERS = [
    loader
    for name, loader in inspect.getmembers(vocab_loaders, inspect.isfunction)
    if name.startswith("load_")
]
CONVENTION_LOADERS = [
    vocab_loaders.load_concepts,
    vocab_loaders.load_notation,
    vocab_loaders.load_templates,
    vocab_loaders.load_conventions,
]


@pytest.fixture
def registry_directory(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    directory = tmp_path / "vocabularies"
    shutil.copytree(vocab_loaders._VOCAB_DIR, directory)
    monkeypatch.setattr(vocab_loaders, "_VOCAB_DIR", directory)
    monkeypatch.setattr(vocab_loaders, "_CONVENTIONS_DIR", directory / "conventions")
    return directory


def test_public_loaders_read_each_registry_once(
    registry_directory: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    reads = Counter()
    opens = Counter()
    original_load = vocab_loaders._load_yaml
    original_open = Path.open

    def counted_load(filename: str, directory: Path | None = None) -> dict | list:
        reads[((directory or registry_directory) / filename).resolve()] += 1
        return original_load(filename, directory)

    def counted_open(path: Path, *args: object, **kwargs: object):
        if path.is_relative_to(registry_directory):
            opens[path.resolve()] += 1
        return original_open(path, *args, **kwargs)

    monkeypatch.setattr(vocab_loaders, "_load_yaml", counted_load)
    monkeypatch.setattr(Path, "open", counted_open)
    for loader in LOADERS:
        assert loader()
        assert loader()

    assert reads[registry_directory / "locus_registry.yml"] >= 1
    assert reads[registry_directory / "conventions" / "notation.yml"] >= 1
    assert set(reads.values()) == {1}, reads
    assert set(opens.values()) == {1}, opens
    assert set(opens) == set(reads)


def _mutate(value: object) -> bool:
    if isinstance(value, BaseModel):
        return any(_mutate(getattr(value, key)) for key in type(value).model_fields)
    if isinstance(value, dict):
        if any(_mutate(item) for item in value.values()):
            return True
        value.clear()
        return True
    if isinstance(value, list):
        value.append("mutation")
        return True
    return False


@pytest.mark.parametrize("loader", LOADERS, ids=lambda loader: loader.__name__)
def test_returned_registry_mutation_is_isolated(
    registry_directory: Path, loader: object
) -> None:
    returned = loader()
    expected = deepcopy(returned)
    if not _mutate(returned):
        assert isinstance(returned, (tuple, frozenset))
    else:
        assert returned != expected
    assert loader() == expected


@pytest.mark.parametrize(
    "loader", CONVENTION_LOADERS, ids=lambda loader: loader.__name__
)
def test_convention_directories_are_independent(
    registry_directory: Path,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    loader: object,
) -> None:
    for name, symbol in (("first", "a"), ("second", "b")):
        directory = tmp_path / name
        shutil.copytree(registry_directory / "conventions", directory)
        (directory / "notation.yml").write_text(
            f"notation:\n  density:\n    symbol: {symbol}\n", encoding="utf-8"
        )
        (directory / "concepts.yml").write_text(
            "concepts:\n  flux_surface_averaged:\n"
            f"    phrase: {name}\n    equation: x\n    restates_equation: false\n",
            encoding="utf-8",
        )
        (directory / "templates.yml").write_text(
            f"templates:\n  - base: density\n    description: {name}\n"
            f"    documentation: {name}\n",
            encoding="utf-8",
        )

    reads = Counter()
    original = vocab_loaders._load_yaml

    def counted_load(filename: str, directory: Path | None = None) -> dict | list:
        reads[((directory or registry_directory) / filename).resolve()] += 1
        return original(filename, directory)

    monkeypatch.setattr(vocab_loaders, "_load_yaml", counted_load)
    first = loader(directory=tmp_path / "first")
    second = loader(tmp_path / "second")
    assert first != second
    monkeypatch.chdir(tmp_path)
    assert loader(Path("first")) == first
    assert loader(tmp_path / "first" / ".") == first
    assert any(path.parent == tmp_path / "first" for path in reads)
    assert any(path.parent == tmp_path / "second" for path in reads)
    assert set(reads.values()) == {1}, reads


def test_concurrent_first_reads_are_shared(
    registry_directory: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    reads = Counter()
    original = vocab_loaders._load_yaml
    barrier = Barrier(4)

    def counted_load(filename: str, directory: Path | None = None) -> dict | list:
        reads[filename] += 1
        return original(filename, directory)

    def load() -> object:
        barrier.wait(timeout=10)
        return vocab_loaders.load_locus_registry()

    monkeypatch.setattr(vocab_loaders, "_load_yaml", counted_load)
    with ThreadPoolExecutor(max_workers=4) as executor:
        registries = list(executor.map(lambda _: load(), range(4)))
    assert all(registry == registries[0] for registry in registries)
    assert reads == {"locus_registry.yml": 1}
