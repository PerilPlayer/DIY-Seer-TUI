from rich.text import Text
from textual.app import App
from textual.widgets import Static

from main import BG, CYAN, MUTED, PANEL, TYPES, TYPE_STYLES, block, card


ELEMENTS = tuple(TYPES)
COLUMNS = 5
WIDTH = 100


class TypePreview(App):
    CSS = """
    Screen { background: #081121; align: center middle; }
    Static { width: 100; height: auto; }
    """
    BINDINGS = [("escape,q,ctrl+q", "quit", "退出")]

    def compose(self):
        yield Static(id="preview", markup=False)

    def on_mount(self):
        self.index = 0
        self.panel = self.query_one(Static)
        self.draw()

    def on_resize(self):
        if hasattr(self, "panel"):
            self.call_after_refresh(self.draw)

    def on_key(self, event):
        if event.key in ("left", "right"):
            step = 1 if event.key == "right" else -1
            self.index = (self.index + step) % len(ELEMENTS)
        elif event.key in ("up", "down"):
            step = COLUMNS if event.key == "down" else -COLUMNS
            self.index = min(len(ELEMENTS) - 1, max(0, self.index + step))
        else:
            return
        self.draw()

    def draw(self):
        if self.size.width < WIDTH or self.size.height < 27:
            self.panel.styles.width = self.size.width
            self.panel.update("请放大终端至 100 列 × 27 行，或缩小字号。Esc 退出")
            return
        self.panel.styles.width = WIDTH
        rows = [block(f"星潮   /   单属性图鉴    ·    {len(ELEMENTS)} 种", WIDTH, CYAN, PANEL, True),
                block("", WIDTH)]
        for start in range(0, len(ELEMENTS), COLUMNS):
            group = ELEMENTS[start:start + COLUMNS]
            pad = block("", (WIDTH - len(group) * 20) // 2)
            line = pad.copy()
            for i, name in enumerate(group, start):
                style = TYPE_STYLES[name]
                selected = i == self.index
                fill = "#194669" if selected else PANEL
                tone = style["color"]
                line += block("▸" if selected else "", 3, CYAN, fill)
                line += block(style["icon"], 5, tone, fill, True)
                line += block(name, 8, tone, fill, True)
                line += block("", 3, tone, fill)
                line += block("", 1)
            rows.extend([line + pad, block("", WIDTH)])

        name = ELEMENTS[self.index]
        tone = TYPE_STYLES[name]["color"]
        rows.append(block(f"{name}系    ·    {tone}", WIDTH, tone, BG, True))
        rows.append(block("普通技能                  选中技能                   第五技能", WIDTH, MUTED))
        move = {"type": name, "kind": "特攻"}
        sample = (f"{name}之力", "PP 10/10", "威力 80")
        normal = card(sample, 25, False, tone, move=move)
        selected = card(sample, 25, True, tone, move=move)
        ultimate = card(sample, 28, False, "#ffd072", True, move)
        for i, row in enumerate(ultimate):
            left = normal[i - 1] if i else block("", 25)
            center = selected[i - 1] if i else block("", 25)
            rows.append(block("", 7) + left + block("", 4) + center + block("", 4) + row + block("", 7))
        rows.extend([block("", WIDTH), block("方向键 切换属性     ·     Esc 退出", WIDTH, MUTED)])
        self.panel.update(Text("\n").join(rows))


if __name__ == "__main__":
    TypePreview().run()
