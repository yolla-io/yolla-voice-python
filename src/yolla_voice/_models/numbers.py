from typing import Any


def strip_plus(value: Any) -> Any:
    """Drop one leading ``+``: the API takes numbers as digits only."""
    if isinstance(value, str) and value.startswith("+"):
        return value[1:]
    return value
