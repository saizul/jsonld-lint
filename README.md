# jsonld-lint

[![CI](https://github.com/saizul/jsonld-lint/actions/workflows/ci.yml/badge.svg)](https://github.com/saizul/jsonld-lint/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/saizul/jsonld-lint?sort=semver)](https://github.com/saizul/jsonld-lint/releases)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Stars](https://img.shields.io/github/stars/saizul/jsonld-lint?style=social)](https://github.com/saizul/jsonld-lint/stargazers)

**Catch broken structured data before Google does: lint every JSON-LD block in your HTML offline, in CI.**

Structured data breaks quietly: a trailing comma, a relative image URL, a price written as `Tk 1,500`, a FAQ without Questions. Search engines then drop the rich result without telling you. `jsonld-lint` reads built HTML (or `.jsonld` files), extracts every `<script type="application/ld+json">` block and checks it.

## Features

- Parses all JSON-LD blocks, top-level arrays and `@graph`
- Errors: invalid JSON, empty blocks, missing schema.org `@context` or `@type`, missing required properties for 20+ types (Article, Product, Offer, Organization, LocalBusiness, FAQPage, BreadcrumbList, Event, VideoObject, Service and more), non-ISO dates, non-numeric prices, invalid currency codes, ratings out of range, FAQPage without Question items
- Warnings: missing recommended properties, relative URLs in `url`/`image`/`logo`/`sameAs`, `http://schema.org`, breadcrumb positions out of order, the same `@id` defined twice
- Text or JSON output, `--strict`, `--require-block`, exit codes for CI

## Quick start

```bash
jsonld-lint dist/**/*.html
jsonld-lint page.html --json
curl -s https://example.com/ | jsonld-lint -
```

```python
from jsonld_lint import lint_html

result = lint_html(html)
print(result.errors, result.types)
```

## What it does not do

It does not fetch pages or call Google's Rich Results Test, and it checks a documented subset of each type's properties, not the full vocabulary. Use it as a fast offline gate, then confirm important pages with the official tools.

## Exit codes

`0` clean, `1` errors (or warnings with `--strict`), `2` unreadable input.

## Install

```bash
pip install git+https://github.com/saizul/jsonld-lint@v0.1.0
```

Python 3.11+, no runtime dependencies. Wheels and an sdist are attached to each [GitHub release](https://github.com/saizul/jsonld-lint/releases).

## Roadmap and good first issues

- Add rules for Recipe, JobPosting and Course
- Support Microdata and RDFa extraction
- Glob directories recursively (`--dir`)
- Add a SARIF output for GitHub code scanning
- Check that `@id` references resolve inside the page
- Add a pre-commit hook config
- Warn when FAQPage appears on more than one URL
- Bangla translations of messages

## Contributing

Issues and pull requests are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md). Security reports: [SECURITY.md](SECURITY.md).

## License

MIT, Saizul Amin.
