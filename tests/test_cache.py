from __future__ import annotations

import pytest

from prompt_toolkit.cache import FastDictCache, SimpleCache


def test_fast_dict_cache_respects_size():
    calls = 0

    def get_value(x: int) -> int:
        nonlocal calls
        calls += 1
        return x * 10

    cache: FastDictCache[tuple[int], int] = FastDictCache(get_value, size=2)

    assert cache[(1,)] == 10
    assert cache[(2,)] == 20
    assert len(cache) == 2

    # Inserting a third key should evict the oldest key and keep at most `size` items.
    assert cache[(3,)] == 30
    assert len(cache) == 2
    assert list(cache.keys()) == [(2,), (3,)]

    # Cached hits should not invoke get_value again.
    assert cache[(2,)] == 20
    assert cache[(3,)] == 30
    assert calls == 3


def test_fast_dict_cache_clear_and_manual_delete():
    cache: FastDictCache[tuple[int], int] = FastDictCache(lambda x: x, size=2)

    assert cache[(1,)] == 1
    assert cache[(2,)] == 2
    del cache[(1,)]
    assert cache[(3,)] == 3
    assert cache[(4,)] == 4
    assert len(cache) == 2
    assert list(cache.keys()) == [(3,), (4,)]

    cache.clear()
    assert len(cache) == 0
    assert len(cache._keys) == 0

    assert cache[(5,)] == 5
    assert cache[(6,)] == 6
    assert cache[(7,)] == 7
    assert len(cache) == 2
    assert list(cache.keys()) == [(6,), (7,)]


def test_fast_dict_cache_error_does_not_evict():
    def get_value(x: int) -> int:
        if x < 0:
            raise ValueError("negative")
        return x

    cache: FastDictCache[tuple[int], int] = FastDictCache(get_value, size=2)
    assert cache[(1,)] == 1
    assert cache[(2,)] == 2

    with pytest.raises(ValueError, match="negative"):
        _ = cache[(-1,)]

    assert len(cache) == 2
    assert list(cache.keys()) == [(1,), (2,)]


def test_simple_cache_respects_maxsize():
    cache: SimpleCache[int, str] = SimpleCache(maxsize=2)
    assert cache.get(1, lambda: "a") == "a"
    assert cache.get(2, lambda: "b") == "b"
    assert cache.get(3, lambda: "c") == "c"
    assert len(cache._data) == 2
    assert 1 not in cache._data
