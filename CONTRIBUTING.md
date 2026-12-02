# Contributing to jsonld-lint

Thanks for helping out.

## Development setup

```bash
python -m venv .venv && . .venv/bin/activate
pip install -e ".[dev]"
ruff check . && ruff format --check . && mypy && pytest
```

All four must pass; CI runs them on Python 3.11, 3.12 and 3.13. Tests never touch the network.

## Pull requests

- One change per PR, with a test.
- Update `CHANGELOG.md` under *Unreleased*.
- Keep the library dependency-free.

## Good first issues

- Add rules for Recipe, JobPosting and Course
- Support Microdata and RDFa extraction
- Glob directories recursively (`--dir`)
- Add a SARIF output for GitHub code scanning
- Check that `@id` references resolve inside the page
- Add a pre-commit hook config
- Warn when FAQPage appears on more than one URL
- Bangla translations of messages
