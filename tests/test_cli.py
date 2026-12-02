import json

from jsonld_lint.cli import main

GOOD = '<script type="application/ld+json">{"@context":"https://schema.org","@type":"WebSite","name":"a","url":"https://e.com"}</script>'


def test_ok(tmp_path, capsys):
    f = tmp_path / "a.html"
    f.write_text(GOOD)
    assert main([str(f)]) == 0
    assert "0 error(s)" in capsys.readouterr().out


def test_fail_json(tmp_path, capsys):
    f = tmp_path / "b.jsonld"
    f.write_text('{"@context":"https://schema.org","@type":"Product"}')
    assert main([str(f), "--json"]) == 1
    data = json.loads(capsys.readouterr().out)
    assert data[str(f)]["errors"] >= 1


def test_require_block(tmp_path):
    f = tmp_path / "c.html"
    f.write_text("<p>no data</p>")
    assert main([str(f)]) == 0
    assert main([str(f), "--require-block"]) == 1


def test_strict(tmp_path):
    f = tmp_path / "d.html"
    f.write_text(GOOD.replace("https://schema.org", "http://schema.org"))
    assert main([str(f)]) == 0
    assert main([str(f), "--strict"]) == 1


def test_missing_file(capsys):
    assert main(["/nonexistent/x.html"]) == 2


def test_directory(tmp_path, capsys):
    (tmp_path / "blog").mkdir()
    (tmp_path / "index.html").write_text(GOOD)
    (tmp_path / "blog" / "post.html").write_text(
        '<script type="application/ld+json">{"@type":"Article"}</script>'
    )
    (tmp_path / "notes.txt").write_text("ignored")
    assert main([str(tmp_path)]) == 1
    out = capsys.readouterr().out
    assert "post.html" in out and "index.html" in out and "notes.txt" not in out
