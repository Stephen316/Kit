from collections import Counter
from collections.abc import Mapping


def inventory(value):
    counts = Counter()
    active = set()

    def visit(item, path):
        if hasattr(item, "FieldsValue") and hasattr(item, "ClassValue"):
            key = path + "/node:" + item.ClassValue.NameValue
            counts[key] += 1
            if id(item) in active:
                counts[key + "/cycle"] += 1
                return
            active.add(id(item))
            visit(item.FieldsValue, key)
            active.remove(id(item))
        elif isinstance(item, Mapping):
            for name in sorted(item):
                visit(item[name], path + "/" + name)
        elif isinstance(item, (list, tuple)):
            counts[path + "/items"] += len(item)
            for entry in item:
                visit(entry, path + "/*")
        else:
            counts[path + "/type:" + type(item).__name__] += 1

    visit(value, "sketch")
    return dict(sorted(counts.items()))
