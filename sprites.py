from functools import lru_cache

from rich.text import Text


# 两行像素合并为一行终端字符，点号透出战场底色。
PIPI = (
    "....kkk.....kkk....",
    "...kwppk...kppwk...",
    "..kwppsk.k.ksppwk..",
    "..kppkskkpkkskppk..",
    ".kppkkpwwwpppkkppk.",
    ".kpskpwpppppppkspk.",
    "kwpkpppppppppppkpwk",
    "kpskppppkppppkpkspk",
    "kpskppppkppppkpkspk",
    "krskppprrpppprrksrk",
    "kddksppppkkpppskddk",
    "kddkksppprrppskkddk",
    ".kk..ksssssssk..kk.",
    ".....kppkkkppk.....",
    ".....kssk.kssk.....",
    "......kk...kk......",
)

PALETTE = {
    "k": "#572543", "w": "#fff1fa", "p": "#ffcada",
    "s": "#ee8eab", "r": "#f85979", "d": "#9a2046",
}


@lru_cache
def pipi_sprite(background):
    palette = {**PALETTE, ".": background}
    rows = []
    for top, bottom in zip(PIPI[::2], PIPI[1::2]):
        line = Text(no_wrap=True)
        for upper, lower in zip(top, bottom, strict=True):
            line.append("▀", style=f"{palette[upper]} on {palette[lower]}")
        rows.append(line)
    return rows
