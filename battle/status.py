from copy import deepcopy


def add_status(pet, group, definition, turn, second):
    """后手施加的状态立即可见，下一回合才开始计时。"""
    item = deepcopy(definition)
    item["first_tick"] = turn + int(second)
    item.setdefault("description", "")
    item.setdefault("icon", "◆")
    entries = pet.ailments if group == "ailment" else pet.effects
    entries[:] = [entry for entry in entries if entry["name"] != item["name"]]
    entries.append(item)


def tick(pet, turn):
    for entries in (pet.ailments, pet.effects):
        for item in entries:
            if turn >= item.get("first_tick", 0):
                item["turns"] -= 1
        entries[:] = [item for item in entries if item["turns"] > 0]
    pet.shield = False


def inheritance(pet, fields):
    """仅复制击杀技能明确指定的负面状态。"""
    stages = {}
    if "negative_stages" in fields:
        stages = {key: value for key, value in pet.stages.items() if value < 0}
    ailments = deepcopy(pet.ailments) if "ailments" in fields else []
    return stages, ailments
