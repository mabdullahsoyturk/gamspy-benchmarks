"""Graphs from codes.

The vertices are words of zeros and ones. A channel makes errors, so it can turn a word
into different other words. Two words have an edge if the channel can turn both into the
same word, because then the receiver doesn't know which one was sent.

A name like `1dc.64` has the kind of the channel and the number of words:

- `1dc` and `2dc`: one or two bits get lost.
- `1tc`: two neighboring bits can change places.
- `1et`: the same, and the first and the last bit are neighbors too.
- `1zc`: one bit can change from 1 to 0.

`cod105` has the words with 10 bits, and up to two bits can change.
"""

from itertools import combinations

import pandas as pd


def swap(word: str, one: int, two: int) -> str:
    bits = list(word)
    bits[one], bits[two] = bits[two], bits[one]
    return "".join(bits)


def flip(word: str, places: tuple[int, ...]) -> str:
    return "".join(str(int(b) ^ (i in places)) for i, b in enumerate(word))


def get_received(kind: str, word: str) -> set[str]:
    """Return all words that the receiver can get if this word is sent."""
    places = range(len(word))
    match kind:
        case "1dc" | "2dc":
            kept = combinations(word, len(word) - int(kind[0]))
            return {"".join(bits) for bits in kept}
        case "1tc":
            return {word} | {swap(word, i, i + 1) for i in places[:-1]}
        case "1et":
            return {word} | {swap(word, i, i - 1) for i in places}
        case "1zc":
            return {word} | {word[:i] + "0" + word[i + 1 :] for i in places}
        case "cod105":
            return {
                flip(word, changed)
                for errors in range(3)
                for changed in combinations(places, errors)
            }
    raise ValueError(f"Unknown channel {kind}")


def load(name: str = "1dc.64") -> pd.DataFrame:
    """Return the columns `received` and `sent` with all pairs that are possible."""
    kind, _, size = name.partition(".")
    size = 1024 if name == "cod105" else int(size)
    bits = size.bit_length() - 1
    if size != 2**bits:
        raise ValueError("The number of words must be a power of 2")
    return pd.DataFrame(
        [
            (received, sent)
            for sent in (f"{number:0{bits}b}" for number in range(size))
            for received in sorted(get_received(kind, sent))
        ],
        columns=["received", "sent"],
    )
