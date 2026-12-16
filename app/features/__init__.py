"""Feature plug-ins built by individual team members.

Contract for a feature module (one file per feature):

    FEATURE = {
        "command": "mycommand",          # CLI sub-command name
        "title": "Short description",
        "author": "Full name",           # who built it (shown by `features`)
        "sprint": 2,
    }

    def register(subparsers):
        parser = subparsers.add_parser(FEATURE["command"], help=FEATURE["title"])
        ...
        parser.set_defaults(func=run)

    def run(args) -> int:
        ...

Each feature ships with its own tests in tests/test_<module>.py.
"""
