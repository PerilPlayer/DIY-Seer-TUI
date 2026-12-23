def apply_damage(target, amount):
    lost = min(target.hp, max(0, round(amount)))
    target.hp -= lost
    return lost


def attack_damage(action):
    actor, target, move = action.actor, action.target, action.move
    physical = move["kind"] == "物攻"
    attack = actor.effective("attack" if physical else "sp_attack")
    defense = target.effective("defense" if physical else "sp_defense")
    factor = target.multiplier(move)
    amount = move["power"] * 0.48 * attack / defense * factor
    if target.shield:
        amount *= 0.25
    return apply_damage(target, max(1, amount))


def fixed_damage(target, amount):
    resistance = min(100, max(0, target.resistances["damage"]["fixed"]))
    return apply_damage(target, amount * (100 - resistance) / 100)
