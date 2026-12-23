def triggers(source, phase):
    """旧版字符串触发项仅用于说明，可执行触发项需同时声明节点和效果。"""
    for rule in source.get("triggers", []):
        if isinstance(rule, dict) and rule["phase"] == phase:
            yield rule
