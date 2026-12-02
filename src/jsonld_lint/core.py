"""Extract JSON-LD blocks from HTML and lint them for common structured-data mistakes."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from html.parser import HTMLParser
from typing import Any
from urllib.parse import urlsplit

# Properties that search engines need for rich results. Conservative: only widely documented
# required/recommended fields, reported as "error" (required) or "warning" (recommended).
RULES: dict[str, dict[str, tuple[str, ...]]] = {
    "Article": {"required": ("headline",), "recommended": ("author", "datePublished", "image")},
    "BlogPosting": {"required": ("headline",), "recommended": ("author", "datePublished", "image")},
    "NewsArticle": {"required": ("headline",), "recommended": ("author", "datePublished", "image")},
    "Product": {"required": ("name",), "recommended": ("image", "offers", "description")},
    "Offer": {"required": ("price", "priceCurrency"), "recommended": ("availability", "url")},
    "Organization": {"required": ("name",), "recommended": ("url", "logo")},
    "LocalBusiness": {
        "required": ("name", "address"),
        "recommended": ("telephone", "url", "openingHoursSpecification"),
    },
    "Person": {"required": ("name",), "recommended": ("url",)},
    "WebSite": {"required": ("name", "url"), "recommended": ()},
    "WebPage": {"required": ("name",), "recommended": ("url",)},
    "BreadcrumbList": {"required": ("itemListElement",), "recommended": ()},
    "ListItem": {"required": ("position",), "recommended": ("name", "item")},
    "FAQPage": {"required": ("mainEntity",), "recommended": ()},
    "Question": {"required": ("name", "acceptedAnswer"), "recommended": ()},
    "Answer": {"required": ("text",), "recommended": ()},
    "HowTo": {"required": ("name", "step"), "recommended": ()},
    "Event": {"required": ("name", "startDate", "location"), "recommended": ("endDate", "image")},
    "Review": {"required": ("author", "reviewRating"), "recommended": ("itemReviewed",)},
    "AggregateRating": {
        "required": ("ratingValue",),
        "recommended": ("ratingCount", "reviewCount"),
    },
    "VideoObject": {
        "required": ("name", "thumbnailUrl", "uploadDate"),
        "recommended": ("description",),
    },
    "Service": {"required": ("name",), "recommended": ("provider", "areaServed")},
    "Recipe": {
        "required": ("name", "image"),
        "recommended": ("recipeIngredient", "recipeInstructions", "author"),
    },
    "JobPosting": {
        "required": ("title", "description", "datePosted", "hiringOrganization", "jobLocation"),
        "recommended": ("validThrough", "employmentType", "baseSalary"),
    },
    "Course": {"required": ("name", "description"), "recommended": ("provider",)},
}
DATE_KEYS = (
    "datePublished",
    "dateModified",
    "startDate",
    "endDate",
    "uploadDate",
    "validFrom",
    "datePosted",
    "validThrough",
)
URL_KEYS = ("url", "image", "logo", "item", "thumbnailUrl", "sameAs")
_ISO_DATE = re.compile(
    r"^\d{4}-\d{2}-\d{2}([T ]\d{2}:\d{2}(:\d{2}(\.\d+)?)?(Z|[+-]\d{2}:?\d{2})?)?$"
)
_CURRENCY = re.compile(r"^[A-Z]{3}$")


@dataclass
class Finding:
    level: str  # error | warning
    path: str
    message: str
    block: int = 0

    def __str__(self) -> str:
        return f"{self.level}: block {self.block} {self.path}: {self.message}"


@dataclass
class Result:
    blocks: int = 0
    types: list[str] = field(default_factory=list)
    findings: list[Finding] = field(default_factory=list)

    @property
    def errors(self) -> int:
        return sum(f.level == "error" for f in self.findings)

    @property
    def warnings(self) -> int:
        return sum(f.level == "warning" for f in self.findings)

    def as_dict(self) -> dict[str, Any]:
        return {
            "blocks": self.blocks,
            "types": self.types,
            "errors": self.errors,
            "warnings": self.warnings,
            "findings": [f.__dict__ for f in self.findings],
        }


class _Extractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.blocks: list[str] = []
        self._buf: list[str] | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "script":
            t = (dict(attrs).get("type") or "").split(";")[0].strip().lower()
            if t == "application/ld+json":
                self._buf = []

    def handle_data(self, data: str) -> None:
        if self._buf is not None:
            self._buf.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "script" and self._buf is not None:
            self.blocks.append("".join(self._buf))
            self._buf = None


def extract(html: str) -> list[str]:
    """Return the raw text of every ``<script type="application/ld+json">`` block."""
    p = _Extractor()
    p.feed(html)
    p.close()
    return p.blocks


def _types(node: dict[str, Any]) -> list[str]:
    t = node.get("@type")
    if isinstance(t, str):
        return [t]
    if isinstance(t, list):
        return [x for x in t if isinstance(x, str)]
    return []


def _empty(v: Any) -> bool:
    return (
        v is None
        or (isinstance(v, (str, list, dict)) and len(v) == 0)
        or (isinstance(v, str) and not v.strip())
    )


def _check_url(v: Any, path: str, out: list[Finding], b: int) -> None:
    vals = v if isinstance(v, list) else [v]
    for x in vals:
        if isinstance(x, dict):
            x = x.get("url") or x.get("@id")
        if isinstance(x, str) and x:
            parts = urlsplit(x)
            if parts.scheme not in ("http", "https") or not parts.netloc:
                out.append(Finding("warning", path, f"{x!r} is not an absolute http(s) URL", b))


def _walk(node: Any, path: str, res: Result, b: int, ids: dict[str, int]) -> None:
    if isinstance(node, list):
        for i, item in enumerate(node):
            _walk(item, f"{path}[{i}]", res, b, ids)
        return
    if not isinstance(node, dict):
        return
    types = _types(node)
    is_ref = set(node) <= {"@id"}
    if "@id" in node and not is_ref and isinstance(node["@id"], str):
        ids[node["@id"]] = ids.get(node["@id"], 0) + 1
    if not types and not is_ref and "@graph" not in node and path == "$":
        res.findings.append(Finding("error", path, "missing @type", b))
    for t in types:
        res.types.append(t)
        rule = RULES.get(t)
        if not rule:
            continue
        for k in rule["required"]:
            if _empty(node.get(k)):
                res.findings.append(Finding("error", f"{path}.{k}", f"{t} requires {k}", b))
        for k in rule["recommended"]:
            if k not in node:
                res.findings.append(Finding("warning", f"{path}.{k}", f"{t} should have {k}", b))
        if t == "FAQPage":
            me = node.get("mainEntity")
            if isinstance(me, dict):
                me = [me]
            if isinstance(me, list) and not any(
                isinstance(q, dict) and "Question" in _types(q) for q in me
            ):
                res.findings.append(
                    Finding("error", f"{path}.mainEntity", "FAQPage needs Question items", b)
                )
        if t == "BreadcrumbList":
            items = node.get("itemListElement")
            if isinstance(items, list):
                pos = [i.get("position") for i in items if isinstance(i, dict)]
                if pos and pos != list(range(1, len(pos) + 1)):
                    res.findings.append(
                        Finding(
                            "warning",
                            f"{path}.itemListElement",
                            f"positions {pos} should be 1..{len(pos)}",
                            b,
                        )
                    )
        if t == "Offer":
            cur = node.get("priceCurrency")
            if isinstance(cur, str) and not _CURRENCY.match(cur):
                res.findings.append(
                    Finding("error", f"{path}.priceCurrency", f"{cur!r} is not an ISO 4217 code", b)
                )
            price = node.get("price")
            if isinstance(price, str) and re.search(r"[^\d.]", price.strip()):
                res.findings.append(
                    Finding(
                        "error", f"{path}.price", f"{price!r} should be a number without symbols", b
                    )
                )
        if t == "AggregateRating":
            rv = node.get("ratingValue")
            try:
                val = float(rv) if rv is not None else None
            except (TypeError, ValueError):
                val = None
                res.findings.append(
                    Finding("error", f"{path}.ratingValue", f"{rv!r} is not a number", b)
                )
            best = float(node.get("bestRating", 5) or 5)
            if val is not None and not 0 <= val <= best:
                res.findings.append(
                    Finding("error", f"{path}.ratingValue", f"{val} is outside 0..{best:g}", b)
                )
    for k in DATE_KEYS:
        v = node.get(k)
        if isinstance(v, str) and v and not _ISO_DATE.match(v.strip()):
            res.findings.append(
                Finding("error", f"{path}.{k}", f"{v!r} is not an ISO 8601 date", b)
            )
    for k in URL_KEYS:
        if k in node:
            _check_url(node[k], f"{path}.{k}", res.findings, b)
    for k, v in node.items():
        if k.startswith("@") and k not in ("@graph",):
            continue
        if isinstance(v, (dict, list)):
            _walk(v, f"{path}.{k}" if k != "@graph" else f"{path}.@graph", res, b, ids)


def lint_blocks(blocks: list[str]) -> Result:
    res = Result(blocks=len(blocks))
    ids: dict[str, int] = {}
    for b, raw in enumerate(blocks, 1):
        text = raw.strip()
        if not text:
            res.findings.append(Finding("error", "$", "empty JSON-LD block", b))
            continue
        try:
            data = json.loads(text)
        except json.JSONDecodeError as exc:
            res.findings.append(
                Finding("error", "$", f"invalid JSON: {exc.msg} (line {exc.lineno})", b)
            )
            continue
        roots = data if isinstance(data, list) else [data]
        for r in roots:
            if isinstance(r, dict):
                ctx = r.get("@context")
                ctx_s = json.dumps(ctx) if ctx is not None else ""
                if "schema.org" not in ctx_s:
                    res.findings.append(
                        Finding("error", "$.@context", "missing or non-schema.org @context", b)
                    )
                elif "http://schema.org" in ctx_s:
                    res.findings.append(
                        Finding("warning", "$.@context", "use https://schema.org", b)
                    )
            _walk(r, "$", res, b, ids)
    for i, n in ids.items():
        if n > 1:
            res.findings.append(
                Finding("warning", "@id", f"{i!r} is defined {n} times with different data", 0)
            )
    return res


def lint_html(html: str) -> Result:
    """Extract and lint every JSON-LD block in an HTML document."""
    return lint_blocks(extract(html))
