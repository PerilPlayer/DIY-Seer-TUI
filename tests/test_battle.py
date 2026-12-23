import unittest
from unittest.mock import patch

from battle import Battle
from battle.phases import ACTION_PHASES


def fixed(phase, value):
    return {"phase": phase, "effect": "fixed_damage", "value": value}


def give_move(pet, *rules, **changes):
    pet.moves[1] = {**pet.moves[1], "triggers": list(rules), **changes}


class BattleTests(unittest.TestCase):
    def setUp(self):
        self.game = Battle()
        self.pet = self.game.active
        self.enemy = self.game.enemy
        chooser = patch("battle.engine.random.choice", return_value=0)
        chooser.start()
        self.addCleanup(chooser.stop)

    def test_hit_skill_then_mark_and_fixed_ko(self):
        give_move(self.pet, fixed("after_attack_hit", 5))
        self.enemy.hp = 30
        self.game.play("move", 1)
        self.assertEqual(self.enemy.hp, 0)
        self.assertIn("固定伤害 -5", self.game.log[1])
        self.assertIn("灵羽", self.game.log[2])
        self.assertEqual(self.game.enemy.hp, self.game.enemy.stats["hp"])
        self.assertEqual(self.enemy.pp[0], self.enemy.moves[0]["pp"])

    def test_overkill_skips_mark_but_keeps_heal_and_defeat_trigger(self):
        self.pet.hp = 100
        self.enemy.hp = 1
        self.enemy.soul_mark = {"name": "反击", "triggers": [fixed("on_defeat", 3)]}
        give_move(self.pet, {"phase": "on_kill", "effect": "heal", "target": "self", "value": 8})
        self.game.play("move", 1)
        self.assertEqual(self.pet.hp, 105)
        self.assertNotIn("灵羽", "".join(self.game.log))

    def test_resistance_miss_and_attribute_move(self):
        self.enemy.resistances["damage"]["fixed"] = 20
        self.game.play("move", 1)
        self.assertIn("固定伤害 -8", self.game.log[1])
        self.game.play("move", 0)
        self.assertNotIn("灵羽", "".join(self.game.log))
        self.pet.stages["accuracy"] = 0
        with patch("battle.phases.random.random", return_value=0.99):
            self.game.play("move", 4)
        self.assertNotIn("灵羽", "".join(self.game.log))
        self.assertEqual(self.pet.pp[4], 2)

    def test_same_node_double_ko_even_with_reserves(self):
        for pet in (self.pet, self.enemy):
            pet.soul_mark = {"name": "终结", "triggers": [fixed("turn_end", 999)]}
        self.game.play("move", 0)
        self.assertEqual(self.game.result, "平局")
        self.assertEqual((self.pet.hp, self.enemy.hp), (0, 0))
        self.assertEqual(self.game.turn, 1)

    def test_order_by_priority_then_speed(self):
        for index, first in [(1, self.enemy), (0, self.pet)]:
            game = self.game
            for pet in (self.pet, self.enemy):
                pet.soul_mark = {"name": "测试", "triggers": [fixed("turn_end", 1)]}
            with patch("battle.engine.random.choice", return_value=index):
                game.play("move", 1)
            events = [e for e in game.events if e.phase == "turn_end" and e.turn == game.turn - 1]
            self.assertTrue(events[0].message.startswith(first.name))

    def test_duration_and_switch(self):
        for priority, remaining in [(1, 2), (-1, 3)]:
            game = Battle()
            status = {"name":"恢复", "turns":3, "triggers":[
                {"phase":"turn_end", "effect":"heal", "value":5, "target":"self"}]}
            give_move(game.active, {"phase":"on_hit", "effect":"status",
                                    "target":"self", "status":status}, priority=priority)
            game.active.hp = 150
            game.play("move", 1)
            self.assertEqual(game.active.effects[0]["turns"], remaining)
            self.assertEqual(any(e.phase == "turn_end" for e in game.events), remaining == 2)
            old = game.active
            old.stages["attack"] = -2
            old.ailments.append({"name":"测试", "turns":3})
            game.play("switch", 1)
            self.assertFalse(old.ailments or old.effects or any(old.stages.values()))

    def test_explicit_inheritance(self):
        self.enemy.hp = 1
        self.enemy.stages.update(speed=-1, defense=2)
        self.enemy.ailments.append({"name":"测试", "turns":2})
        give_move(self.pet, inherit_on_ko=["negative_stages", "ailments"])
        self.game.play("move", 1)
        self.assertEqual(self.game.enemy.stages["speed"], -1)
        self.assertEqual(self.game.enemy.stages["defense"], 0)
        self.assertEqual(self.game.enemy.ailments[0]["turns"], 2)
        self.assertFalse(self.enemy.ailments)

    def test_forced_replacement_and_invalid_input(self):
        self.assertTrue(self.game.play("hp"))
        self.assertFalse(self.game.events)
        self.pet.hp = 1
        self.game.play("move", 0)
        self.assertEqual(self.pet.hp, 0)
        self.game.play("switch", 1)
        self.assertEqual(self.game.turn, 2)
        self.assertEqual(self.game.active.hp, self.game.active.stats["hp"])
        self.assertIn("补位", self.game.history[1][-1])

    def test_enter_and_start_once(self):
        pet = self.game.team[1]
        pet.soul_mark = {"name": "测试", "triggers": [fixed("on_enter", 2), fixed("turn_start", 3)]}
        self.game.play("switch", 1)
        self.assertEqual(self.enemy.hp, self.enemy.stats["hp"] - 5)
        self.assertEqual(self.game.events[-1].turn, 2)
        self.game.play("switch", 1)
        self.assertEqual(self.enemy.hp, self.enemy.stats["hp"] - 5)

    def test_extra_check_before_spending_pp(self):
        def block_player(exchange, action):
            return action.actor is not self.pet

        phases = list(ACTION_PHASES)
        insert_at = next(i for i, step in enumerate(phases) if step[0] == "use_skill")
        phases.insert(insert_at, ("check_seal", None, block_player))
        with patch("battle.phases.ACTION_PHASES", phases):
            self.game.play("move", 1)
        self.assertEqual(self.pet.pp[1], self.pet.moves[1]["pp"])
        self.assertEqual(self.enemy.hp, self.enemy.stats["hp"])
        self.assertLess(self.pet.hp, self.pet.stats["hp"])

    def test_drain_after_lethal_hit(self):
        self.pet.hp = 100
        self.enemy.hp = 10
        give_move(self.pet, effect="drain")
        self.game.play("move", 1)
        self.assertEqual(self.pet.hp, 105)
        self.assertNotIn("灵羽", "".join(self.game.log))
