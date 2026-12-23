from copy import deepcopy

from .data import MOVES, SPECIES, STAGE_NAMES, STAT_KEYS, TYPES


class Pet:
    def __init__(self, species):
        template = SPECIES[species]
        self.species = species
        self.stages = dict.fromkeys(STAGE_NAMES, 0)
        self.ailments = []
        self.effects = []
        self.name = template["name"]
        self.element = template["type"]
        # 兼容早期直接把六项数值写在精灵模板顶层的配置。
        base = template.get("base_stats", template)
        self.base_stats = {key: base[key] for key in STAT_KEYS}
        self.stats = self.base_stats.copy()
        resistances = template.get("resistances", {})
        self.resistances = {
            "damage": {"critical": 0, "fixed": 0, "percentage": 0, **resistances.get("damage", {})},
            "status": resistances.get("status", {}).copy(),
        }
        mark = template.get("soul_mark")
        self.soul_mark = None
        if mark is not None:
            self.soul_mark = {
                "name": mark["name"],
                "description": mark.get("description", ""),
                "triggers": deepcopy(mark.get("triggers", [])),
            }
        self.hp = self.stats["hp"]
        self.moves = [MOVES[key] for key in template["moves"]]
        self.pp = [move["pp"] for move in self.moves]
        self.shield = False

    def heal(self, amount):
        before = self.hp
        self.hp = min(self.stats["hp"], self.hp + amount)
        return self.hp - before

    def multiplier(self, move):
        return TYPES[move["type"]].get(self.element, 1)

    def stage_factor(self, key):
        base = 3 if key == "accuracy" else 2
        stage = self.stages[key]
        return (base + stage) / base if stage >= 0 else base / (base - stage)

    def effective(self, key):
        return self.stats[key] * self.stage_factor(key)

    def accuracy(self, move):
        return min(100, move.get("accuracy", 100) * self.stage_factor("accuracy"))


    def leave(self):
        self.stages = dict.fromkeys(STAGE_NAMES, 0)
        self.ailments.clear()
        self.effects.clear()
        self.shield = False

    def strike(self, target, slot):
        """单独试招也使用对局中的同一套出招流程。"""
        from .phases import Exchange
        from .action import Action

        exchange = Exchange(self, target, 1)
        exchange.execute(Action(self, target, slot))
        return "  ".join(event.message for event in exchange.events)
