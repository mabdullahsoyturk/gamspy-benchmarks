"""Data of the square packing problem: rectangles on a chip."""

# Width and height of all 33 rectangles
RECTANGLES = [
    (118, 84), (356, 118), (132, 140), (560, 132), (132, 314), (314, 140), (182, 350),
    (132, 294), (84, 118), (182, 202), (182, 202), (370, 182), (118, 118), (118, 126),
    (118, 336), (118, 266), (160, 118), (294, 118), (196, 118), (140, 496), (140, 406),
    (174, 118), (118, 48), (182, 118), (160, 140), (378, 118), (336, 132), (126, 378),
    (210, 210), (182, 98), (132, 314), (132, 230), (174, 132),
]  # fmt: skip


def load(number: str = "8") -> list[tuple[int, int]]:
    """Return the first rectangles of the list."""
    return RECTANGLES[: int(number)]
