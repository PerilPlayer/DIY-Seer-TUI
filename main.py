import sys
from time import monotonic

from rich.cells import cell_len
from rich.text import Text
from textual.app import App
from textual.containers import Container
from textual.geometry import Region
from textual.widgets import Static

from battle import Battle, ITEMS, STAGE_NAMES, TYPES, load_table
from sprites import pipi_sprite
from title_screen import TitleScreen

if sys.platform == "win32":
    import ctypes

    def tab_down():
        return bool(ctypes.windll.user32.GetAsyncKeyState(9) & 0x8000)
else:
    def tab_down():
        return False


CANVAS_WIDTH = 160
CANVAS_HEIGHT = 45
BUTTON_WIDTH = 15
BG = "#081121"
PANEL = "#10223b"
CYAN = "#65e3ff"
GOLD = "#ffd072"
WHITE = "#e6f4ff"
MUTED = "#95acc8"
TYPE_STYLES = load_table("type_styles")
COLORS = {name: style["color"] for name, style in TYPE_STYLES.items()}
SLOTS = (4, 0, 1, 2, 3)
MENUS = ("战斗", "道具", "精灵", "撤退")
EFFECTS = {
    "shield": "本回合受到的伤害降低 75%",
    "drain": "回复实际伤害一半的体力",
    "boost_all": "自身物攻、特攻、物防、特防、速度、命中各 +1",
}


def block(label, width, color=WHITE, background=BG, bold=False):
    line = Text(label, style=f"{color} on {background}", no_wrap=True)
    line.truncate(width, overflow="ellipsis")
    padding = width - cell_len(line.plain)
    line.pad_left(padding // 2)
    line.pad_right(padding - padding // 2)
    if bold:
        line.stylize("bold")
    return line


def card(lines, width, selected, accent, ultimate=False, move=None):
    edge = CYAN if selected else accent
    fill = "#194669" if selected else PANEL
    title = ("▸" if selected else "") + lines[0]
    content = [title, *lines[1:]]
    if ultimate:
        edge = GOLD
        fill = "#704913" if selected else "#352712"
        content = ["★ 第五技能", title, *lines[1:]]
    rows = [block("╭" + "─" * (width - 2) + "╮", width, edge)]
    for i, label in enumerate(content):
        highlighted = i == 0 or (ultimate and i == 1)
        color = accent if highlighted else WHITE
        if move and not highlighted:
            element = move["type"]
            if move["kind"] in ("防御", "属性"):
                icon, category, tone = "✶", "属性", "#619fff"
            else:
                icon, category, tone = TYPE_STYLES[element]["icon"], element, COLORS[element]
            badge = icon if i == len(content) - 2 else category
            body = block(badge, 7, tone, fill, True) + block(label, width - 9, WHITE, fill)
        else:
            body = block(label, width - 2, color, fill, highlighted)
        rows.append(block("│", 1, edge) + body + block("│", 1, edge))
    rows.append(block("╰" + "─" * (width - 2) + "╯", width, edge))
    return rows


def health(pet, width, enemy=False):
    ratio = pet.hp / pet.stats["hp"]
    color = "#67e8b5" if ratio > 0.5 else GOLD if ratio > 0.2 else "#ff7979"
    length = width - 9
    full = round(length * ratio)
    bar = block("█" * full, full, color)
    empty = block("░" * (length - full), length - full, "#304764")
    value = block(f"{pet.hp}/{pet.stats['hp']}", 9)
    return value + empty + bar if enemy else bar + empty + value


def status_rows(pet, width, enemy):
    def align(line):
        padding = block("", width - line.cell_len)
        return padding + line if enemy else line + padding

    def icons(items, tone):
        line = Text()
        for item in items:
            if line.cell_len + 8 > width - 5:
                line += block("…", 5, tone, PANEL)
                break
            line += block(f"{item['icon']} {item['turns']}", 7, tone, PANEL, True) + block("", 1)
        return align(line)

    names, values = Text(), Text()
    for key, label in STAGE_NAMES.items():
        level = pet.stages[key]
        if not level:
            continue
        tone, fill = (GOLD, "#392c18") if level > 0 else ("#ff929e", "#422333")
        names += block(label, 7, tone, fill, True) + block("", 1)
        values += block(f"{level:+d}", 7, tone, fill, True) + block("", 1)
    return [icons(pet.ailments, "#ff929e"), align(names), align(values), icons(pet.effects, CYAN)]


def team_panel(pet, width, enemy=False):
    color = COLORS[pet.element]
    portrait = ["╭────────╮", "│        │", "│        │", "│        │", "╰────────╯"]
    space = width - 11
    team = "对手" if enemy else "我方"
    info = [
        block("", space),
        block(f"{team}  {pet.name}  {pet.element}系", space, color, bold=True),
        health(pet, space, enemy),
        *status_rows(pet, space, enemy),
    ]
    for i, line in enumerate(info):
        if i == 2:
            tone = "#d2a5ff" if pet.soul_mark else MUTED
            avatar = block("│", 1, color, PANEL) + block("◈ 魂印", 8, tone, PANEL, True) + block("│", 1, color, PANEL)
        elif i < len(portrait):
            avatar = block(portrait[i], 10, color, PANEL)
        elif i == len(portrait):
            avatar = block("≡ 状态", 10, CYAN, "#194669", True)
        else:
            avatar = block("", 10)
        gap = block("", 1)
        yield line + gap + avatar if enemy else avatar + gap + line


def fighter_line(pet, offset, width):
    color = COLORS[pet.element]
    if pet.species == "pipi":
        sprite = pipi_sprite(BG)
        index = offset + len(sprite) // 2
        if 0 <= index < len(sprite):
            line = sprite[index]
            pad = (width - line.cell_len) // 2
            return block("", pad) + line + block("", width - pad - line.cell_len)
        if index == len(sprite):
            return block(pet.name, width, color, bold=True)
    elif offset == 0:
        return block(f"〈 {pet.name} 〉", width, color, bold=True)
    elif abs(offset) == 1:
        return block("·   ────   ◇   ────   ·", width, color)
    return block("", width)


def status_report(pet):
    report = Text()
    for title, items, tone in (("异常状态", pet.ailments, "#ff929e"), ("技能效果", pet.effects, CYAN)):
        report.append(f" ◆ {title} \n", style=f"bold {tone} on #1b3659")
        if not items:
            report.append("   暂无\n", style=MUTED)
        for item in items:
            report.append(f"   {item['icon']}  {item['name']}    剩余 {item['turns']} 回合\n", style=tone)
            report.append(f"      {item['description']}\n", style=WHITE)
    report.append(" ◆ 能力等级 \n", style=f"bold {GOLD} on #1b3659")
    if not any(pet.stages.values()):
        report.append("   暂无变化", style=MUTED)
    for key, label in STAGE_NAMES.items():
        level = pet.stages[key]
        if level:
            factor = pet.stage_factor(key)
            detail = "技能命中率最高 100%" if key == "accuracy" else f"{pet.stats[key]} → {pet.effective(key):.1f}"
            report.append(f"   {label}  {level:+d}     倍率 ×{factor:.2f}     {detail}\n",
                          style=GOLD if level > 0 else "#ff929e")
    return report


def soul_report(pet):
    mark = pet.soul_mark
    if not mark:
        return Text(f"{pet.name} 暂无魂印", style=MUTED)
    report = Text(f"◈ {mark['name']}\n\n", style="bold #d2a5ff")
    report.append(mark["description"] or "暂无效果说明", style=WHITE)
    return report


def battle_report(game):
    report = Text()
    if not game.history:
        report.append("首回合尚未结算，出招后可在这里查看战报。", style=MUTED)
    for turn, events in game.history.items():
        report.append(f"  第 {turn} 回合  \n", style=f"bold {WHITE} on #1b3659")
        for event in events:
            side, _, message = event.partition("  ")
            report.append(f"  {side}  ", style=CYAN if side == "我方" else GOLD)
            report.append(message + "\n", style=WHITE)
        report.append("\n")
    if game.result:
        report.append(f"本场结果 · {game.result}", style=f"bold {GOLD}")
    return report


def skill_details(game, slot):
    pet = game.active
    move = pet.moves[slot]
    element = move["type"]
    tone = COLORS[element]
    width = 64
    kind = {"物攻": "物理攻击", "特攻": "特殊攻击"}.get(move["kind"], "属性攻击")
    heading = Text(move["name"], style=f"bold {WHITE}")
    attribute = f"{TYPE_STYLES[element]['icon']}  {element}系"
    heading.pad_right(width - heading.cell_len - cell_len(attribute))
    heading.append(attribute, style=f"bold {tone}")

    stats = Text(kind, style=f"bold {tone}")
    for label, value in (("威力", move["power"] or "—"),
                         ("命中率", f"{pet.accuracy(move):.0f}%"),
                         ("先制等级", f"{move.get('priority', 0):+d}"),
                         ("PP", f"{pet.pp[slot]}/{move['pp']}")):
        stats.append(f"    {label} ", style=MUTED)
        stats.append(str(value), style=f"bold {WHITE}")

    effects = []
    if move["power"]:
        effects.append(f"对目标造成{kind[:2]}伤害。")
    if move.get("effect") in EFFECTS:
        effects.append(EFFECTS[move["effect"]] + "。")
    rows = [heading, stats, Text("─" * width, style="#315679"), Text("技能效果", style=f"bold {GOLD}")]
    rows.extend(Text(f"• {effect}", style=WHITE) for effect in effects)
    if move["power"]:
        rows.append(Text(f"对{game.enemy.name}的属性倍率 ×{game.enemy.multiplier(move)}", style=MUTED))
    else:
        rows.append(Text("作用目标  自身", style=MUTED))
    return rows


class DetailPopup(Static):
    def show_at(self, lines, color, center, bottom, screen_width, min_left):
        width = min(screen_width - min_left, max(40, max(line.cell_len for line in lines) + 6))
        left = max(min_left, min(center - width // 2, screen_width - width))
        self.styles.width = width
        self.styles.offset = (left, bottom - len(lines) - 2)
        self.styles.border = ("round", color)
        for line in lines:
            line.pad_left(2)
        self.update(Text("\n").join(lines))
        self.display = True


class Arena(App):
    ALLOW_SELECT = False
    CSS = """
    Screen { background: black; align: center middle; }
    #canvas { background: #081121; layers: field popup; }
    #resize { height: auto; text-align: center; color: #65e3ff; display: none; }
    #board { height: 100%; layer: field; }
    DetailPopup { display: none; layer: popup; height: auto; background: #10223b; }
    #status {
        display: none; layer: popup; width: 76; height: auto; max-height: 25;
        offset: 42 10; padding: 1 2; overflow-y: auto;
        background: #10223b; border: round #65e3ff;
    }
    """
    BINDINGS = [("ctrl+q", "quit", "退出")]

    def compose(self):
        with Container(id="canvas"):
            yield Static(id="board", markup=False)
            yield DetailPopup(markup=False)
            with Container(id="status"):
                yield Static(id="report", markup=False)
        yield Static(id="resize", markup=False)

    def on_mount(self):
        self.canvas = self.query_one("#canvas", Container)
        self.canvas.styles.width = CANVAS_WIDTH
        self.canvas.styles.height = CANVAS_HEIGHT
        self.resize_hint = self.query_one("#resize", Static)
        self.board = self.query_one("#board", Static)
        self.popup = self.query_one(DetailPopup)
        self.status_panel = self.query_one("#status", Container)
        self.report = self.query_one("#report", Static)
        self.report_key = None
        self.restart()
        self.show_title()

    def show_title(self):
        self.clear_hover()
        self.pointer = self.tab_start = self.report_key = None
        self.details = self.popup.display = self.status_panel.display = False
        self.push_screen(TitleScreen(), lambda _: self.call_after_refresh(self.draw))

    def restart(self):
        self.hover_card = False
        self.hover_side = None
        self.pointer = None
        self.game = Battle()
        self.menu = 0
        self.positions = [1, 0, 0, 0]
        if not self.game.active.hp and not self.game.result:
            self.menu = 2
            self.positions[2] = next(i for i, pet in enumerate(self.game.team) if pet.hp)
        self.targeting = False
        self.details = False
        self.tab_start = None
        self.notice = ""
        self.draw()

    def on_resize(self):
        if hasattr(self, "board"):
            self.clear_hover()
            self.call_after_refresh(self.draw)

    @property
    def index(self):
        return self.positions[self.menu]

    def change(self, menu):
        if not self.game.active.hp and menu != 2:
            self.notice = "精灵已倒下，请选择后备精灵"
            return
        self.menu = menu
        self.targeting = self.details = False
        self.positions[3] = 0
        self.notice = ""

    def confirm(self):
        game = self.game
        if self.targeting:
            action, slot = "pp", SLOTS[self.index]
        elif self.menu == 0:
            action, slot = "move", SLOTS[self.index]
        elif self.menu == 1:
            if self.index == 1:
                if not game.stock["pp"]:
                    self.notice = "PP 药剂已用完"
                    return
                self.change(0)
                self.targeting = True
                return
            action, slot = "hp", 0
        elif self.menu == 2:
            action, slot = "switch", self.index
        else:
            if self.index == 0:
                self.change(0)
                return
            action, slot = "retreat", 0
        self.notice = game.play(action, slot)
        if self.notice or game.result:
            return
        if game.active.hp:
            self.change(0)
        else:
            self.change(2)
            self.positions[2] = next(i for i, pet in enumerate(game.team) if pet.hp)

    def check_release(self):
        if self.tab_start is None:
            return
        if tab_down():
            self.set_timer(0.04, self.check_release)
            return
        if monotonic() - self.tab_start >= 0.25:
            self.details = False
        self.tab_start = None
        self.draw()

    def show_pet_report(self, key, enemy):
        self.report_key = key
        self.status_panel.border_subtitle = f"← 我方   对手 →    ↑ ↓ 滚动    {key.upper()} / Esc 关闭"
        pet = self.game.enemy if enemy else self.game.active
        side = "对手" if enemy else "我方"
        title = "魂印详情" if key == "f" else "状态详情"
        self.status_panel.border_title = f"{title} · {side} · {pet.name}"
        self.report.update(soul_report(pet) if key == "f" else status_report(pet))
        self.status_panel.display = True
        self.status_panel.scroll_home(animate=False)

    def show_history(self):
        self.report_key = "t"
        self.status_panel.border_title = "本场战报"
        self.status_panel.border_subtitle = "↑ ↓ 滚动    PgUp / PgDn 翻页    T / Esc 关闭"
        self.report.update(battle_report(self.game))
        self.status_panel.display = True
        self.status_panel.scroll_end(animate=False)

    def clear_hover(self):
        if self.hover_side is not None:
            self.status_panel.display = False
            self.report_key = None
            self.hover_side = None
        if self.hover_card:
            self.hover_card = False
            self.details = False
            self.popup.display = False

    def mouse_target(self, event):
        if self.popup.display and self.popup.region.contains(event.screen_x, event.screen_y):
            return None, None
        x = event.screen_x - self.canvas.region.x
        y = event.screen_y - self.canvas.region.y
        for region, action, index in self.targets:
            if region.contains(x, y):
                return action, index
        return None, None

    def on_mouse_move(self, event):
        if isinstance(self.screen, TitleScreen):
            return
        if not self.canvas.display or event.button or self.pointer == event.screen_offset:
            return
        self.pointer = event.screen_offset
        if self.report_key and self.hover_side is None:
            return
        action, index = self.mouse_target(event)
        if action in ("avatar", "status") and self.hover_side == (action, index):
            return
        if action == "card" and self.hover_card and self.index == index:
            return
        self.clear_hover()
        if action in ("avatar", "status"):
            self.details = self.popup.display = False
            self.hover_side = (action, index)
            self.show_pet_report("f" if action == "avatar" else "s", index)
        elif action == "card" and not self.game.result:
            self.positions[self.menu] = index
            self.hover_card = self.details = True
            self.notice = ""
            self.draw()

    def on_click(self, event):
        if isinstance(self.screen, TitleScreen):
            return
        if not self.canvas.display or event.button not in (1, 3):
            return
        action, index = self.mouse_target(event)
        self.clear_hover()
        if event.button == 3:
            self.handle_input("escape")
            return
        if self.report_key and self.status_panel.region.contains(event.screen_x, event.screen_y):
            return
        if action in ("avatar", "status"):
            self.details = False
            self.popup.display = False
            self.show_pet_report("f" if action == "avatar" else "s", index)
        elif action == "key":
            self.handle_input(index)
        elif self.report_key:
            self.handle_input("escape")
        elif action == "card" and not self.game.result:
            self.positions[self.menu] = index
            self.handle_input("enter")
        elif action == "menu":
            self.handle_input(str(index + 1))

    def on_key(self, event):
        if isinstance(self.screen, TitleScreen):
            return
        event.prevent_default()
        self.clear_hover()
        self.handle_input(event.key)

    def handle_input(self, key):
        if key == "ctrl+q":
            self.exit()
            return
        if key == "m":
            self.show_title()
            return
        if not self.canvas.display:
            return
        if self.report_key and key in (self.report_key, "escape"):
            self.status_panel.display = False
            self.report_key = None
            return
        if key in ("s", "f", "t"):
            self.details = False
            self.popup.display = False
            if key in ("s", "f"):
                self.show_pet_report(key, False)
            else:
                self.show_history()
            return
        if self.report_key:
            if self.report_key in ("s", "f") and key in ("left", "right"):
                self.show_pet_report(self.report_key, key == "right")
            elif key in ("up", "down", "pageup", "pagedown"):
                step = self.status_panel.size.height if key.startswith("page") else 1
                delta = step if key.endswith("down") else -step
                self.status_panel.scroll_relative(y=delta, animate=False)
            return
        if self.game.result:
            if key == "r":
                self.restart()
            return
        if key == "tab":
            if self.tab_start is not None:
                return
            self.details = not self.details
            if tab_down():
                self.tab_start = monotonic()
                self.set_timer(0.04, self.check_release)
        elif key in ("1", "2", "3", "4"):
            self.change(int(key) - 1)
        elif key in ("left", "right", "up", "down"):
            step = 1 if key in ("right", "down") else -1
            count = (5, 2, len(self.game.team), 2)[self.menu]
            self.positions[self.menu] = (self.index + step) % count
            self.notice = ""
        elif key == "escape":
            if self.details:
                self.details = False
            else:
                self.change(1 if self.targeting else 0)
        elif key == "enter":
            self.details = False
            self.confirm()
        self.draw()

    def entries(self):
        game = self.game
        pet = game.active
        if self.menu == 0:
            for slot in SLOTS:
                move = pet.moves[slot]
                tone = GOLD if slot == 4 else COLORS[move["type"]]
                if not pet.pp[slot]:
                    tone = MUTED
                power = move["power"] or "—"
                yield (move["name"], f"PP {pet.pp[slot]}/{move['pp']}", f"威力 {power}"), tone
        elif self.menu == 1:
            for key, unit in (("hp", "HP"), ("pp", "PP")):
                item = ITEMS[key]
                yield (item["name"], f"库存 × {game.stock[key]}", f"+{item['amount']} {unit}"), CYAN
        elif self.menu == 2:
            for member in game.team:
                status = "出战中" if member is pet else "后备"
                if not member.hp:
                    status = "倒下"
                yield (member.name, f"HP {member.hp}/{member.stats['hp']}", status), COLORS[member.element]
        else:
            yield ("继续战斗", "返回技能栏", ""), CYAN
            yield ("确认撤退", "结束本场", ""), "#ff947e"

    def description(self, color=CYAN):
        game = self.game
        if self.menu == 0:
            return skill_details(game, SLOTS[self.index])
        if self.menu == 1:
            key = ("hp", "pp")[self.index]
            item = ITEMS[key]
            target = "当前精灵的体力" if key == "hp" else "指定技能的 PP"
            lines = [item["name"], f"恢复{target} {item['amount']} 点，使用占一回合"]
        elif self.menu == 2:
            pet = game.team[self.index]
            lines = [f"{pet.name}   {pet.element}系   速度 {pet.effective('speed'):g}",
                    "   ".join(f"{STAGE_NAMES[key]} {pet.effective(key):g}"
                               for key in ("attack", "defense", "sp_attack", "sp_defense"))]
            if pet.soul_mark:
                lines.extend([f"◈ 魂印 · {pet.soul_mark['name']}", pet.soul_mark["description"]])
            else:
                lines.append("暂无魂印")
        else:
            lines = ["撤退确认", "选择确认撤退将结束本场训练赛"]
        width = max(34, max(map(cell_len, lines)))
        return [block(line, width, color if i == 0 else WHITE, PANEL, i == 0)
                for i, line in enumerate(lines)]

    def controls(self, width, bottom):
        entries = list(self.entries())
        space = width - (2 * BUTTON_WIDTH + 2)
        unit = int(space / (len(entries) + (0.3 if self.menu == 0 else 0)))
        if self.menu == 0:
            unit += 1
        first_width = space - unit * (len(entries) - 1)
        rows = [Text() for _ in range(6)]
        left = 0
        for i, (lines, color) in enumerate(entries):
            size = unit if i else first_width
            ultimate = self.menu == 0 and i == 0
            move = self.game.active.moves[SLOTS[i]] if self.menu == 0 else None
            parts = card(lines, size, self.index == i, color, ultimate, move)
            self.targets.append((Region(left, bottom - len(parts), size, len(parts)), "card", i))
            if self.details and self.index == i:
                if move:
                    color = COLORS[move["type"]]
                min_left = first_width if self.menu == 0 and not ultimate else 0
                description = self.description(color)
                self.popup.show_at(description, color, left + size // 2,
                                   bottom - len(parts), width, min_left)
            for row in rows[:-len(parts)]:
                row.append_text(block("", size))
            for row, part in zip(rows[-len(parts):], parts):
                row.append_text(part)
            left += size
        for y, row in enumerate(rows):
            for x in range(2):
                row.append_text(block("", 1))
                index = (y // 3) * 2 + x
                if y % 3 == 0:
                    start = space + 1 + x * (BUTTON_WIDTH + 1)
                    self.targets.append((Region(start, bottom - len(rows) + y, BUTTON_WIDTH, 3), "menu", index))
                active = index == (1 if self.targeting else self.menu)
                edge = CYAN if active else "#42678c"
                fill = CYAN if active else PANEL
                if y % 3 == 1:
                    label = f"{index+1}  {MENUS[index]}"
                    row.append_text(block("│", 1, edge, fill)
                                    + block(label, BUTTON_WIDTH - 2, BG if active else WHITE, fill, True)
                                    + block("│", 1, edge, fill))
                else:
                    start, end = ("╭", "╮") if y % 3 == 0 else ("╰", "╯")
                    row.append_text(block(start + "─" * (BUTTON_WIDTH - 2) + end, BUTTON_WIDTH, edge))
        return rows

    def draw(self):
        width, height = CANVAS_WIDTH, CANVAS_HEIGHT
        fits = self.size.width >= width and self.size.height >= height
        self.canvas.display = fits
        self.resize_hint.display = not fits
        if not self.details or not fits:
            self.popup.display = False
        if not fits:
            self.resize_hint.update(
                f"画布需要 {width} 列 × {height} 行，当前 {self.size.width} 列 × {self.size.height} 行\n"
                "请最大化终端或缩小字号（Ctrl + 减号）  ·  M 主菜单  ·  Ctrl+Q 退出"
            )
            return
        game = self.game
        pet, foe = game.active, game.enemy
        side = (width - 16) // 2
        self.targets = []
        for enemy, member in ((False, pet), (True, foe)):
            avatar_x = width - 10 if enemy else 0
            self.targets.append((Region(avatar_x, 1, 10, 5), "avatar", enemy))
            self.targets.append((Region(avatar_x, 6, 10, 1), "status", enemy))
            for y, items, rows_high in ((4, member.ailments, 1),
                                        (5, [v for v in member.stages.values() if v], 2),
                                        (7, member.effects, 1)):
                if items:
                    span = min(side - 11, len(items) * 8)
                    start = width - 11 - span if enemy else 11
                    self.targets.append((Region(start, y, span, rows_high), "status", enemy))
        middle = width - 2 * side
        left = sum(bool(member.hp) for member in game.team)
        right = sum(bool(member.hp) for member in game.rivals)
        rows = [
            block("星潮  /  精灵训练场", side, CYAN, PANEL, True)
            + block(f"第 {game.turn} 回合", middle, GOLD, PANEL)
            + block("单人训练   ·   3 对 3", side, MUTED, PANEL),
        ]
        outgoing = TYPES[pet.element].get(foe.element, 1)
        incoming = TYPES[foe.element].get(pet.element, 1)
        blank = block("", middle)
        centers = [
            blank,
            block("VS", middle, MUTED),
            block(f"×{outgoing} →", 7, CYAN, bold=True)
            + block("", middle - 14)
            + block(f"← ×{incoming}", 7, GOLD, bold=True),
            block(f"{left}  ·  {right}", middle, MUTED),
            blank, blank, blank,
        ]
        for ours, center, theirs in zip(team_panel(pet, side), centers, team_panel(foe, side, enemy=True)):
            rows.append(ours + center + theirs)
        status = game.result or ("你的回合" if pet.hp else "选择补位")
        arena_height = height - len(rows) - 11
        for i in range(arena_height):
            offset = i - arena_height // 2
            if abs(offset) <= 8:
                center = block(status, middle, GOLD, PANEL, True) if offset == 0 else blank
                row = fighter_line(pet, offset, side) + center + fighter_line(foe, offset, side)
            else:
                row = block("·         ✦             ·        " * (width // 34) if offset % 3 == 0 else "", width, "#28466c")
            rows.append(row)
        messages = game.log[-3:]
        self.targets.append((Region(0, len(rows), width, 3), "key", "t"))
        for line in [""] * (3 - len(messages)) + messages:
            rows.append(block(line, width, MUTED, PANEL))
        hint = ("选择技能", "选择药剂", "选择出战精灵", "确定结束本场训练？")[self.menu]
        if self.menu == 0:
            slot = SLOTS[self.index]
            move = pet.moves[slot]
            label = "第五技能 · 大招" if slot == 4 else f"技能 {slot + 1}"
            hint = f"{label}    {move['type']}系 · {move['kind']}"
            if move["power"]:
                hint += f"    对当前目标 ×{foe.multiplier(move)}"
        if self.targeting:
            hint = "选择要恢复 PP 的技能"
        elif self.menu == 0 and not any(pet.pp):
            hint = "PP 已耗尽，按回车使用奋力一击"
        if game.result:
            hint = f"{game.result}   ·   R 再来一场"
            self.targets.append((Region(0, len(rows), width, 1), "key", "r"))
        rows.append(block(self.notice or hint, width, GOLD if self.notice or game.result else CYAN))
        rows.extend(self.controls(width, height - 1))
        shortcuts = [("← → 选择", None), ("Enter 确认", "enter"), ("Tab 详情", "tab"),
                     ("F 魂印", "f"), ("S 状态", "s"), ("T 战报", "t"),
                     ("Esc 返回", "escape"), ("M 主菜单", "m"), ("Ctrl+Q 退出", "ctrl+q")]
        footer = "    ".join(label for label, _ in shortcuts)
        start = (width - cell_len(footer)) // 2
        for label, key in shortcuts:
            if key:
                self.targets.append((Region(start, height - 1, cell_len(label), 1), "key", key))
            start += cell_len(label) + 4
        rows.append(block(footer, width, MUTED))
        self.board.update(Text("\n").join(rows))


if __name__ == "__main__":
    Arena().run()
