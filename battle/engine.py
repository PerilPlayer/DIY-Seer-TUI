import random

from .action import Action
from .data import ITEMS
from .events import Event
from .pet import Pet
from .phases import Exchange


class Battle:
    def __init__(self):
        self.team = [Pet(key) for key in ("pipi", "tide", "moss")]
        self.rivals = [Pet(key) for key in ("ember", "moss", "tide")]
        self.active = self.team[0]
        self.stock = {key: item["count"] for key, item in ITEMS.items()}
        self.turn = 1
        self.result = ""
        self.history = {}
        self.events = []
        self.log = ["训练赛开始，选择本回合的行动。"]
        self.pending = {}
        self.awaiting_start = True
        self.prepare([self.active, self.enemy])

    @property
    def enemy(self):
        return self.rivals[0]

    def record(self, event):
        self.events.append(event)
        self.log = self.history.setdefault(event.turn, [])
        self.log.append(event.line())

    def enter(self, old, new):
        if old in self.pending:
            stages, ailments = self.pending.pop(old)
            new.stages.update(stages)
            new.ailments.extend(ailments)

    def settle(self, exchange):
        for event in exchange.events:
            self.record(event)
        self.pending.update(exchange.pending)
        for pet in exchange.defeated:
            pet.leave()
        if exchange.draw:
            self.result = "平局"
        elif not any(pet.hp for pet in self.team):
            self.result = "战败"
        elif not any(pet.hp for pet in self.rivals):
            self.result = "胜利"

    def prepare(self, entrants):
        """登场伤害也可能引发补位。每一回合只发一次 turn_start。"""
        while not self.result:
            if not self.active.hp:
                return
            if not self.enemy.hp:
                old = self.rivals.pop(0)
                self.enter(old, self.enemy)
                self.record(Event(self.events[-1].turn, "replace", "对手", f"{self.enemy.name} 补位出战"))
                entrants.append(self.enemy)
            exchange = Exchange(self.active, self.enemy, self.turn)
            if entrants:
                exchange.emit("on_enter", entrants)
                entrants = []
            if self.awaiting_start and self.active.hp and self.enemy.hp:
                self.awaiting_start = False
                exchange.emit("turn_start", exchange.pair)
            self.settle(exchange)
            if self.enemy.hp:
                return

    def validate(self, action, slot):
        pet = self.active
        if self.result:
            return "比赛已结束"
        if not pet.hp and action != "switch":
            return "请先选择出战精灵"
        if action in ("move", "pp") and not 0 <= slot < len(pet.moves):
            return "无效的技能位置"
        if action == "switch":
            if not 0 <= slot < len(self.team):
                return "无效的精灵位置"
            other = self.team[slot]
            if other is pet or not other.hp:
                return "请选择存活的后备精灵"
        elif action == "move":
            if any(pet.pp) and not pet.pp[slot]:
                return "该技能 PP 已耗尽"
        elif action in ITEMS:
            if not self.stock[action]:
                return "药剂已用完"
            if action == "hp" and pet.hp == pet.stats["hp"]:
                return "体力已满"
            if action == "pp" and pet.pp[slot] == pet.moves[slot]["pp"]:
                return "该技能 PP 已满"
        elif action != "retreat":
            raise ValueError(action)

    def use_item(self, action, slot):
        pet = self.active
        self.stock[action] -= 1
        item = ITEMS[action]
        if action == "hp":
            detail = f"恢复 {pet.heal(item['amount'])} HP"
        else:
            move = pet.moves[slot]
            gain = min(item["amount"], move["pp"] - pet.pp[slot])
            pet.pp[slot] += gain
            detail = f"{move['name']} 恢复 {gain} PP"
        self.record(Event(self.turn, "item", "我方", f"{pet.name} · {item['name']}  {detail}"))

    def play(self, action, slot=0):
        error = self.validate(action, slot)
        if error:
            return error
        if action == "retreat":
            self.result = "已撤退"
            self.record(Event(self.turn, "retreat", "我方", "撤退，训练赛结束"))
            return

        pet = self.active
        if action == "switch":
            self.active = self.team[slot]
            if not pet.hp:
                self.enter(pet, self.active)
                turn = self.events[-1].turn if self.events else self.turn
                self.record(Event(turn, "replace", "我方", f"{self.active.name} 补位出战"))
                self.prepare([self.active])
                return
            pet.leave()
            self.record(Event(self.turn, "switch", "我方", f"{pet.name} → {self.active.name}  主动换入"))
        elif action in ITEMS:
            self.use_item(action, slot)

        enemy = self.enemy
        options = [i for i, pp in enumerate(enemy.pp) if pp]
        reply = random.choice(options) if options else None
        exchange = Exchange(self.active, enemy, self.turn)
        opponent = Action(enemy, self.active, reply)
        if action == "move":
            actions = [Action(pet, enemy, slot if any(pet.pp) else None), opponent]
            exchange.order(actions)
        else:
            actions = [opponent]
            exchange.order(actions)
            opponent.second = True
            if action == "switch":
                exchange.emit("on_enter", [self.active])
        for choice in actions:
            if not exchange.draw:
                exchange.execute(choice)
        exchange.finish()
        self.settle(exchange)
        if not self.result:
            self.turn += 1
            self.awaiting_start = True
            self.prepare([])
