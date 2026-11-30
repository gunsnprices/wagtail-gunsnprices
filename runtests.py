#!/usr/bin/env python
"""Run the test suite against the minimal Wagtail project in tests/.

    python runtests.py                 # everything
    python runtests.py tests.test_blocks
    python runtests.py -v 2 tests.test_admin.AdminTests.test_can_create_page_with_all_blocks
"""
import os
import sys


def main(argv):
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "tests.settings")
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

    import django
    from django.conf import settings
    from django.test.utils import get_runner

    django.setup()

    verbosity = 1
    labels = []
    args = list(argv)
    while args:
        arg = args.pop(0)
        if arg in ("-v", "--verbosity"):
            verbosity = int(args.pop(0))
        elif arg.startswith("-v"):
            verbosity = int(arg[2:])
        else:
            labels.append(arg)

    runner = get_runner(settings)(verbosity=verbosity)
    failures = runner.run_tests(labels or ["tests"])
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
