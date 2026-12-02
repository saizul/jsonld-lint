# Changelog

All notable changes to this project are documented here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- Directories are scanned recursively for .html, .htm, .json and .jsonld files
- Rules for Recipe, JobPosting and Course; `datePosted` and `validThrough` date checks

## [0.1.0] - 2026-12-02

### Added

- JSON-LD extraction from HTML, arrays and @graph
- Rules for 20+ schema.org types plus date, URL, price, currency and rating checks
- Text/JSON output, --strict and --require-block
