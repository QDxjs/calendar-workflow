import sys

from calendar_workflow import launcher as _launcher


if __name__ == "__main__":
    raise SystemExit(_launcher.entrypoint())

sys.modules[__name__] = _launcher
