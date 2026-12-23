from .damage import fixed_damage
from .data import MAX_STAGE, STAGE_NAMES
from .status import add_status


def resolve_effect(rule, owner, target, action, turn):
    """执行单条效果，返回供战报显示的结果。目标在分发前检查存活。"""
    kind = rule["effect"]
    if kind == "fixed_damage":
        lost = fixed_damage(target, rule["value"])
        return f"{target.name} 固定伤害 -{lost} HP"
    if kind == "heal":
        return f"{target.name} 回复 {target.heal(rule['value'])} HP"
    if kind == "drain":
        return f"回复 {owner.heal(action.lost // 2)} HP"
    if kind == "shield":
        target.shield = True
        return "本回合减伤 75%"
    if kind in ("boost_all", "stage"):
        keys = STAGE_NAMES if kind == "boost_all" else [rule["stat"]]
        delta = rule.get("value", 1)
        changed = []
        for key in keys:
            before = target.stages[key]
            after = min(MAX_STAGE, max(-MAX_STAGE, before + delta))
            if before != after:
                target.stages[key] = after
                changed.append(STAGE_NAMES[key])
        if not changed:
            return "能力等级已达上限"
        return f"{target.name} {'、'.join(changed)} {delta:+d}"
    if kind in ("ailment", "status"):
        entry = rule["status"]
        add_status(target, kind, entry, turn, action is not None and action.second)
        return f"{target.name} 获得{entry['name']}，持续 {entry['turns']} 回合"
    raise ValueError(f"未知效果 {kind}")
