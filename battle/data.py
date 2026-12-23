import json
from pathlib import Path


def load_table(name):
    path = Path(__file__).parent.parent / "data" / f"{name}.json"
    return json.loads(path.read_text(encoding="utf-8"))


SPECIES = load_table("species")
STAT_KEYS = ("attack", "sp_attack", "defense", "sp_defense", "speed", "hp")
STAGE_NAMES = {
    "attack": "物攻", "sp_attack": "特攻", "defense": "物防",
    "sp_defense": "特防", "speed": "速度", "accuracy": "命中",
}
MAX_STAGE = 6
TYPES = load_table("types")
MOVES = load_table("moves")
ITEMS = load_table("items")
STRUGGLE = {"name":"奋力一击", "type":"普通", "kind":"物攻", "power":35}
