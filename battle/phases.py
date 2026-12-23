import random

from .action import priority
from .damage import attack_damage
from .effects import resolve_effect
from .events import Event
from .soul_mark import triggers
from .status import inheritance, tick


def attack_hit(action):
    return action.hit and action.move["power"] > 0


def can_act(exchange, action):
    for item in action.actor.ailments:
        if item.get("blocks_action"):
            exchange.log(action.actor, "before_action", f"{action.actor.name} 因{item['name']}无法行动")
            return False
    return True


def spend_pp(exchange, action):
    if not action.target.hp:
        return False
    if action.slot is not None:
        action.actor.pp[action.slot] -= 1
    return True


def check_hit(exchange, action):
    chance = action.actor.accuracy(action.move)
    action.hit = chance >= 100 or random.random() * 100 < chance
    if not action.hit:
        exchange.log(action.actor, "accuracy", action.label + "  未命中")
    elif not action.move["power"] and not action.move.get("effect"):
        exchange.log(action.actor, "accuracy", action.label)
    return True


def deal_damage(exchange, action):
    action.lost = attack_damage(action)
    factor = action.target.multiplier(action.move)
    detail = f"{action.label}  -{action.lost} HP"
    if factor != 1:
        detail += " 克制" if factor > 1 else " 微弱"
    exchange.log(action.actor, "damage", detail)
    return True


# 节点名、执行条件、内置步骤。条件不满足仅跳过本节点，步骤返回 False 则中止本次行动。
ACTION_PHASES = (
    ("before_action", None, can_act),
    ("before_skill", None, None),
    ("use_skill", None, spend_pp),
    ("accuracy", None, check_hit),
    ("on_hit", lambda a: a.hit, None),
    ("before_damage", lambda a: attack_hit(a) and a.target.hp, None),
    ("damage", lambda a: attack_hit(a) and a.target.hp, deal_damage),
    ("after_attack_hit", attack_hit, None),
    ("after_hit_taken", lambda a: attack_hit(a) and a.target.hp, None),
    ("after_skill", None, None),
    ("after_action", None, None),
)


class Exchange:
    """一次结算期间固定双方身份，补位由 Battle 在结算结束后处理。"""

    def __init__(self, player, enemy, turn):
        self.pair = (player, enemy)
        self.turn = turn
        self.events = []
        self.priorities = {}
        self.defeated = set()
        self.draw = False
        self.pending = {}

    def other(self, owner):
        return self.pair[1] if owner is self.pair[0] else self.pair[0]

    def log(self, owner, phase, message):
        side = "我方" if owner is self.pair[0] else "对手"
        self.events.append(Event(self.turn, phase, side, message))

    def order(self, actions):
        self.priorities = {a.actor: priority(a.actor, a.slot)[0] for a in actions}
        actions.sort(key=lambda a: self.rank(a.actor), reverse=True)
        for index, action in enumerate(actions):
            action.second = index > 0

    def rank(self, pet):
        return self.priorities.get(pet, 0), pet.effective("speed")

    def rules(self, owner, phase, action):
        if action and owner is action.actor:
            move = action.move
            legacy = move.get("effect")
            if phase == "on_hit" and legacy in ("boost_all", "shield"):
                yield move["name"], {"effect": legacy, "target": "self"}
            if phase == "after_attack_hit" and legacy == "drain":
                yield move["name"], {"effect": legacy, "target": "self"}
            for rule in triggers(move, phase):
                yield move["name"], rule
        for item in (*owner.effects, *owner.ailments):
            if phase == "turn_end" and item.get("first_tick", 0) > self.turn:
                continue
            for rule in triggers(item, phase):
                yield item["name"], rule
        if owner.soul_mark:
            for rule in triggers(owner.soul_mark, phase):
                yield "魂印·" + owner.soul_mark["name"], rule

    def emit(self, phase, owners, action=None):
        # 节点开始时锁定触发队列。双方已触发的效果都可执行，但不再命中已倒下的目标。
        queue = []
        for owner in sorted(owners, key=self.rank, reverse=True):
            if owner.hp or phase == "on_defeat":
                for source, rule in self.rules(owner, phase, action):
                    queue.append((owner, source, rule))
        for owner, source, rule in queue:
            target = owner if rule.get("target", "enemy") == "self" else self.other(owner)
            if not target.hp:
                continue
            detail = resolve_effect(rule, owner, target, action, self.turn)
            self.log(owner, phase, f"{owner.name} · {source}  {detail}")
        self.check_defeats(action)

    def check_defeats(self, action):
        fallen = [pet for pet in self.pair if not pet.hp and pet not in self.defeated]
        if not fallen:
            return
        self.defeated.update(fallen)
        for pet in fallen:
            self.log(pet, "on_defeat", f"{pet.name} 倒下")
        if len(fallen) == 2:
            self.draw = True
            return
        victim = fallen[0]
        winner = self.other(victim)
        if action and victim is action.target and action.hit:
            fields = action.move.get("inherit_on_ko", [])
            if fields:
                self.pending[victim] = inheritance(victim, fields)
        if winner.hp:
            self.emit("on_kill", [winner], action if action and winner is action.actor else None)
        self.emit("on_defeat", [victim])

    def finish(self):
        if not self.draw:
            self.emit("turn_end", self.pair)
        for pet in self.pair:
            tick(pet, self.turn)

    def execute(self, action):
        actor, target = action.actor, action.target
        if not actor.hp or not target.hp:
            self.log(actor, "before_action", f"{actor.name} 未出招")
            return
        for phase, condition, step in ACTION_PHASES:
            if self.draw or not actor.hp:
                break
            if condition and not condition(action):
                continue
            if step and not step(self, action):
                break
            owner = target if phase == "after_hit_taken" else actor
            self.emit(phase, [owner], action)
