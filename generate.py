import sys

from calendar_workflow import generate as _generate


if __name__ == "__main__":
    raise SystemExit(_generate.main())

sys.modules[__name__] = _generate
