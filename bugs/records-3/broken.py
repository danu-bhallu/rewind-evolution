def merge_settings(defaults, custom):
    result = dict(defaults)
    for name, value in custom.items():
        result[name] = value
    return result
