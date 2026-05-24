from services.audit import audit_html, calculate_score


GOOD_HTML = """
<!doctype html>
<html>
  <head>
    <title>Local SEO Services for Small Business Websites</title>
    <meta name="description" content="Get practical local SEO services for small business websites, including homepage optimization and lead-focused improvements.">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <meta name="robots" content="index,follow">
    <link rel="canonical" href="https://example.com/">
  </head>
  <body>
    <h1>Local SEO Services</h1>
    <img src="/team.jpg" alt="SEO consultant reviewing a website">
  </body>
</html>
"""


BAD_HTML = """
<html>
  <head><title>Short</title></head>
  <body>
    <h1>One</h1>
    <h1>Two</h1>
    <img src="/one.jpg">
    <img src="/two.jpg" alt="">
  </body>
</html>
"""


def test_audit_html_extracts_core_seo_signals():
    result = audit_html(GOOD_HTML, "https://example.com/")

    assert result.title == "Local SEO Services for Small Business Websites"
    assert result.meta_description_length > 70
    assert result.h1_count == 1
    assert result.images_total == 1
    assert result.images_missing_alt == 0
    assert result.has_viewport is True
    assert result.has_canonical is True
    assert result.has_robots_meta is True
    assert result.score == 100


def test_audit_html_reports_missing_and_weak_signals():
    result = audit_html(BAD_HTML, "https://example.com/")

    assert result.title_length == 5
    assert result.meta_description == ""
    assert result.h1_count == 2
    assert result.images_missing_alt == 2
    assert result.has_viewport is False
    assert result.has_canonical is False
    assert result.has_robots_meta is False
    assert "Missing meta description." in result.issues
    assert result.score < 50


def test_calculate_score_never_drops_below_zero():
    result = audit_html("<html><body><img src='x.jpg'></body></html>", "https://example.com/")
    result.images_total = 100
    result.images_missing_alt = 100

    assert calculate_score(result) == 10

