from rich.text import Text
from textual import on
from textual.containers import Vertical
from textual.events import DescendantFocus, Enter
from textual.screen import Screen
from textual.widgets import Button, Static


# 星狐的左半边含中心列。上下两个像素合用一个终端字符。
FOX = (
    "     bb",
    "     bcb",
    "     bwcb",
    "     bwwcb        y",
    "     bcwwcb      yy",
    "     bcpwwcbb     y",
    "      bcppwccbbbbbcc",
    "      bcpppccccwwwwc",
    "      bccpccwwwwwwwy",
    "       bcccwwwccccyy",
    "       bccwwcccccyyy",
    "  cc  bcwwccccccccyy",
    "   wwcccwcccwwcccccy",
    "    bccccccwwwwccccc",
    "     bcccccwddwwccww",
    "      bccccwdwwwcwww",
    "   bbbcccccwddwwwwww",
    "    bcccpppwwwwwwwwd",
    "      bbcccwwwwwwwww",
    "        bbcccwwwwwdd",
    "          bbbccwwwww",
    "         bccbbvyyyyy",
    "        bcwwcbvpppvy",
    "        bwwwwbbvvvvy",
    "         bbbbbbbbbbb",
    "",
)
PALETTE = {
    " ": "#080e1c", "b": "#3958a9", "c": "#62cdf9", "w": "#e4f8ff",
    "p": "#ff9bbe", "d": "#192550", "y": "#ffd67c", "v": "#8764d7",
}

# 字标按像素行定义，避免终端字号改变时笔画错位。
WORDMARK = (
    "  #############        ##    ##     #######",
    "  #############         ##   ##     ##   ##",
    "  ##         ##            ######## ##   ##",
    "  #############       ##     ##     #######",
    "  ##         ##        ##   ######  ##   ##",
    "  #############             ##  ##  ##   ##",
    "  #############          #  ######  #######",
    "        ##              ##  ##  ##  ##   ##",
    "   ##   ##              ##  ######  ##   ##",
    "  ##############       ##    ##     #######",
    " ##     ##             ##  ######## ##   ##",
    "##      ##             ##    ##     ##   ##",
    "   ############        ##    ##     ##   ##",
    "        ##            ##     ##    ##    ##",
    "#################     ##     ##   ##   ####",
    "#################            ##  ##    ####",
)


def pixel_rows(rows, palette):
    art = Text(no_wrap=True)
    for top, bottom in zip(rows[::2], rows[1::2], strict=True):
        if art:
            art.append("\n")
        for upper, lower in zip(top, bottom, strict=True):
            art.append("▀", style=f"{palette[upper]} on {palette[lower]}")
    return art


def fox_art():
    half = [row.ljust(20) for row in FOX]
    fox = [row + row[-2::-1] for row in half]
    return pixel_rows(fox, PALETTE)


def title_art():
    width = max(map(len, WORDMARK))
    colors = ["#e4f8ff", "#bbecff", "#84daff", "#9cbcff"]
    letters = [row.ljust(width).replace("#", str(y // 4)) for y, row in enumerate(WORDMARK)]
    return pixel_rows(letters, {" ": PALETTE[" "], **dict(zip("0123", colors))})


class TitleScreen(Screen):
    CSS = """
    TitleScreen { background: #080e1c; align: center middle; }
    TitleScreen Vertical { width: 54; max-width: 100%; height: auto; align: center middle; }
    #fox-art, #title-art { width: 100%; height: auto; text-align: center; }
    #fox-art { margin-bottom: 1; }
    TitleScreen.short #fox-art { display: none; }
    #game-name { width: 100%; height: 3; content-align: center middle; color: #87b4d2; }
    TitleScreen Button {
        width: 100%; margin: 0 9; height: 3; border: round #345078; background: #0d192c;
        color: #d7e8ff; text-style: bold; padding: 0;
    }
    TitleScreen Button:focus {
        background: #163550; color: #86eaff; border: round #65deff;
        text-style: bold; tint: transparent;
    }
    #menu-hint { width: 100%; height: 2; content-align: center bottom; color: #93abc8; }
    TitleScreen.compact #title-art { display: none; }
    TitleScreen.compact Button { margin: 0 3; }
    TitleScreen.compact #game-name { color: #94ebff; text-style: bold; }
    """
    BINDINGS = [
        ("up,left", "app.focus_previous", "上一项"),
        ("down,right", "app.focus_next", "下一项"),
    ]
    HINT = "↑ ↓  选择      Enter  确认"

    def compose(self):
        with Vertical():
            yield Static(fox_art(), id="fox-art")
            yield Static(title_art(), id="title-art")
            yield Static("✦    精 灵 训 练 场    ✦", id="game-name")
            yield Button("开始游戏", id="start")
            yield Button("载入游戏", id="load")
            yield Button("设置", id="settings")
            yield Button("测试战斗界面", id="training")
            yield Button("退出", id="exit")
            yield Static(self.HINT, id="menu-hint")

    def on_mount(self):
        self.query_one("#training", Button).focus()

    def on_resize(self, event):
        compact = event.size.height < 28 or event.size.width < 44
        self.set_class(compact or event.size.height < 42, "short")
        self.set_class(compact, "compact")
        self.query_one("#game-name", Static).update(
            "星潮  ·  精灵训练场" if compact else "✦    精 灵 训 练 场    ✦"
        )

    @on(Enter, "Button")
    def hover_button(self, event):
        event.node.focus()

    @on(DescendantFocus, "Button")
    def reset_hint(self):
        self.query_one("#menu-hint", Static).update(self.HINT)

    def on_button_pressed(self, event):
        button = event.button
        if button.id == "training":
            self.dismiss()
        elif button.id == "exit":
            self.app.exit()
        else:
            self.query_one("#menu-hint", Static).update(f"「{button.label}」暂未开放")
