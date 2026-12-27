def merge_settings(defaults, custom):
    result = dict(defaults)
    for name, value in custom.items():
        if isinstance(value, dict) and isinstance(result.get(name), dict):
            value = merge_settings(result[name], value)
        result[name] = value
    return result
