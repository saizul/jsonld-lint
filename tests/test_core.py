import json

import pytest

from jsonld_lint import extract, lint_blocks, lint_html

CTX = "https://schema.org"


def page(*objs, raw=None):
    blocks = [raw] if raw is not None else [json.dumps(o) for o in objs]
    s = "".join(f'<script type="application/ld+json">{b}</script>' for b in blocks)
    return f"<html><head>{s}</head><body></body></html>"


def msgs(res):
    return [f.message for f in res.findings]


def test_extract_ignores_other_scripts():
    html = (
        '<script>var a=1</script><script type="application/ld+json; charset=utf-8">{"a":1}</script>'
    )
    assert extract(html) == ['{"a":1}']


def test_extract_none():
    assert extract("<p>hello</p>") == []


def test_clean_article():
    art = {
        "@context": CTX,
        "@type": "Article",
        "headline": "H",
        "author": {"@type": "Person", "name": "A", "url": "https://example.com/a"},
        "datePublished": "2026-12-01",
        "image": "https://example.com/i.jpg",
    }
    r = lint_html(page(art))
    assert r.errors == 0 and r.warnings == 0
    assert r.types == ["Article", "Person"]


def test_invalid_json():
    r = lint_html(page(raw='{"@type": "Article",}'))
    assert r.errors == 1 and "invalid JSON" in msgs(r)[0]


def test_empty_block():
    assert "empty JSON-LD block" in msgs(lint_html(page(raw="  ")))


def test_missing_context_and_type():
    r = lint_blocks([json.dumps({"name": "x"})])
    m = " ".join(msgs(r))
    assert "@context" in m and "missing @type" in m


def test_http_context_warning():
    r = lint_blocks(
        [
            json.dumps(
                {
                    "@context": "http://schema.org",
                    "@type": "WebSite",
                    "name": "a",
                    "url": "https://e.com",
                }
            )
        ]
    )
    assert r.errors == 0 and r.warnings == 1


def test_required_missing():
    r = lint_blocks([json.dumps({"@context": CTX, "@type": "Product"})])
    assert any("requires name" in m for m in msgs(r))


def test_empty_string_counts_as_missing():
    r = lint_blocks([json.dumps({"@context": CTX, "@type": "Organization", "name": "  "})])
    assert any("requires name" in m for m in msgs(r))


def test_faq_valid_and_invalid():
    ok = {
        "@context": CTX,
        "@type": "FAQPage",
        "mainEntity": [
            {"@type": "Question", "name": "Q?", "acceptedAnswer": {"@type": "Answer", "text": "A"}}
        ],
    }
    assert lint_blocks([json.dumps(ok)]).errors == 0
    bad = {"@context": CTX, "@type": "FAQPage", "mainEntity": [{"name": "Q?"}]}
    assert any("Question items" in m for m in msgs(lint_blocks([json.dumps(bad)])))


def test_question_needs_answer():
    bad = {"@context": CTX, "@type": "FAQPage", "mainEntity": {"@type": "Question", "name": "Q"}}
    assert any("acceptedAnswer" in m for m in msgs(lint_blocks([json.dumps(bad)])))


def test_breadcrumb_positions():
    bc = {
        "@context": CTX,
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": "https://e.com/"},
            {"@type": "ListItem", "position": 3, "name": "Blog", "item": "https://e.com/blog/"},
        ],
    }
    assert any("positions" in m for m in msgs(lint_blocks([json.dumps(bc)])))


def test_relative_url_warning():
    org = {
        "@context": CTX,
        "@type": "Organization",
        "name": "A",
        "url": "/about",
        "logo": "https://e.com/l.png",
    }
    assert any("absolute" in m for m in msgs(lint_blocks([json.dumps(org)])))


def test_same_as_list_urls():
    p = {
        "@context": CTX,
        "@type": "Person",
        "name": "A",
        "url": "https://e.com",
        "sameAs": ["https://x.com/a", "x.com/b"],
    }
    r = lint_blocks([json.dumps(p)])
    assert sum("absolute" in m for m in msgs(r)) == 1


@pytest.mark.parametrize("date", ["01/12/2026", "Dec 1 2026", "2026-13"])
def test_bad_dates(date):
    a = {"@context": CTX, "@type": "Article", "headline": "h", "datePublished": date}
    assert any("ISO 8601" in m for m in msgs(lint_blocks([json.dumps(a)])))


@pytest.mark.parametrize("date", ["2026-12-01", "2026-12-01T10:00:00+06:00", "2026-12-01T10:00Z"])
def test_good_dates(date):
    a = {"@context": CTX, "@type": "Article", "headline": "h", "datePublished": date}
    assert not any("ISO 8601" in m for m in msgs(lint_blocks([json.dumps(a)])))


def test_offer_currency_and_price():
    o = {
        "@context": CTX,
        "@type": "Product",
        "name": "P",
        "offers": {"@type": "Offer", "price": "Tk 1,500", "priceCurrency": "taka"},
    }
    m = " ".join(msgs(lint_blocks([json.dumps(o)])))
    assert "ISO 4217" in m and "without symbols" in m


def test_offer_numeric_ok():
    o = {"@context": CTX, "@type": "Offer", "price": "1500.00", "priceCurrency": "BDT"}
    assert lint_blocks([json.dumps(o)]).errors == 0


def test_rating_range_and_type():
    r1 = {"@context": CTX, "@type": "AggregateRating", "ratingValue": "6", "ratingCount": 3}
    assert any("outside" in m for m in msgs(lint_blocks([json.dumps(r1)])))
    r2 = {"@context": CTX, "@type": "AggregateRating", "ratingValue": "great", "ratingCount": 3}
    assert any("not a number" in m for m in msgs(lint_blocks([json.dumps(r2)])))


def test_graph_and_duplicate_ids():
    g = {
        "@context": CTX,
        "@graph": [
            {"@type": "Person", "@id": "#me", "name": "A", "url": "https://e.com"},
            {"@type": "Person", "@id": "#me", "name": "B", "url": "https://e.com"},
            {"@type": "WebSite", "name": "S", "url": "https://e.com", "publisher": {"@id": "#me"}},
        ],
    }
    r = lint_blocks([json.dumps(g)])
    assert r.types.count("Person") == 2
    assert any("defined 2 times" in m for m in msgs(r))


def test_type_list_and_unknown_type():
    t = {"@context": CTX, "@type": ["LocalBusiness", "Thing"], "name": "Shop"}
    r = lint_blocks([json.dumps(t)])
    assert any("requires address" in m for m in msgs(r))


def test_top_level_array():
    arr = [
        {"@context": CTX, "@type": "WebSite", "name": "a", "url": "https://e.com"},
        {
            "@context": CTX,
            "@type": "Organization",
            "name": "o",
            "url": "https://e.com",
            "logo": "https://e.com/l.png",
        },
    ]
    r = lint_blocks([json.dumps(arr)])
    assert r.errors == 0 and len(r.types) == 2


def test_as_dict():
    d = lint_html(page({"@context": CTX, "@type": "Product"})).as_dict()
    assert d["blocks"] == 1 and d["errors"] >= 1


def test_job_posting_rules():
    job = {"@context": CTX, "@type": "JobPosting", "title": "Dev", "datePosted": "01-12-2026"}
    m = " ".join(msgs(lint_blocks([json.dumps(job)])))
    assert "requires description" in m and "requires hiringOrganization" in m and "ISO 8601" in m


def test_recipe_and_course_rules():
    r = lint_blocks([json.dumps({"@context": CTX, "@type": "Recipe", "name": "Khichuri"})])
    assert any("requires image" in m for m in msgs(r))
    c = lint_blocks(
        [json.dumps({"@context": CTX, "@type": "Course", "name": "n8n basics", "description": "d"})]
    )
    assert c.errors == 0
