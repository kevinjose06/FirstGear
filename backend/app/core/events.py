import logging
from collections import defaultdict

log = logging.getLogger("events")
_handlers = defaultdict(list)

def on(event: str):
    def deco(fn):
        if fn not in _handlers[event]:
            _handlers[event].append(fn)
        return fn
    return deco

def publish(event: str, **payload):
    for fn in list(_handlers[event]):
        try:
            fn(**payload)
        except Exception:
            log.exception("handler %s failed for %s", fn.__name__, event)
