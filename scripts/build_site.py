"""Build the approved static site from local JSON content, without network access."""
from pathlib import Path
from html import escape
from urllib.parse import urlsplit
from xml.etree.ElementTree import Element, SubElement, ElementTree
import argparse
import json
import re
import shutil

from build_preview import render as render_homepage
from structured_data import entity_graph
from components import platform_links, paragraphs, tiktok_link, contact_section

ROOT = Path(__file__).resolve().parents[1]
PUBLIC_PDFS = ("writing sample.pdf", "linkedin samples.pdf")


def load(name):
    return json.loads((ROOT / "content" / f"{name}.json").read_text(encoding="utf-8"))


def html(value):
    return escape(str(value), quote=True)


def he(value):
    """Isolate embedded English while preserving the approved visible wording."""
    result = html(value)
    for name in ("Journal of the Learning Sciences", "European Journal of Teacher Education", "Studies in Philosophy and Education", "ICLS"):
        result = result.replace(name, '<bdi lang="en" dir="ltr">' + name + '</bdi>')
    return re.sub(r"\bAI\b", '<bdi lang="en" dir="ltr">AI</bdi>', result)


def topics(lectures, language):
    formatter = he if language == "he" else html
    return '<ul class="page-lecture-list">' + ''.join(
        '<li>' + formatter(item[language]) + '</li>' for item in lectures
    ) + '</ul>'


def header(profile, links, prefix="", current=""):
    destinations = (
        ("index.html#field", "על התחום"),
        ("about.html", "אודות"),
        ("lectures.html", "הרצאות"),
        ("index.html#podcast", "הפודקאסט"),
        ("index.html#tiktok", "טיקטוק"),
    )
    navigation = ''.join(
        '<a href="' + prefix + target + '"' + (' aria-current="page"' if target == current else '') + '>' + html(label) + '</a>'
        for target, label in destinations
    )
    return (
        '<header class="site-header"><div class="container header-inner">'
        '<a class="wordmark" href="' + prefix + 'index.html">' + html(profile["brand"]) + '</a>'
        '<nav aria-label="ניווט ראשי">' + navigation + '</nav>'
        '<a class="header-contact" href="' + ('#contact' if current in ('index.html','intimacy.html','lectures.html') or current.startswith('lecture-') else prefix + 'index.html#contact') + '">יצירת קשר</a>'
        '</div></header>'
    )


def footer(profile, prefix=""):
    return (
        '<footer class="site-footer"><div class="container footer-inner">'
        '<span>' + html(profile["brand"]) + '</span>'
        '<div class="footer-links"><a href="' + prefix + 'cv.html">קורות חיים</a>'
        '<a href="' + prefix + 'publications.html">פרסומים ומחקר</a>'
        '<a href="' + prefix + 'docs/">מסמכים</a><a href="#main">לראש הדף</a></div>'
        '</div></footer>'
    )


def structured_data(profile, links, base):
    return '<script type="application/ld+json">' + json.dumps(
        {"@context": "https://schema.org", "@graph": entity_graph(profile, links, base)}, ensure_ascii=False
    ).replace("<", "\\u003c") + '</script>'


def about_content(profile, links, lectures):
    return (
        '<div class="container page-content">'
        '<section class="profile-intro" aria-labelledby="profile-name">'
        '<img class="profile-photo" src="images/uri-gavish.png" width="1024" height="1536" alt="' + html(profile["name_he"]) + '">'
        '<div><h2 id="profile-name">' + html(profile["name_he"]) + '</h2><p class="page-lead">' + he(profile["short_he"]) + '</p>'
        '<a href="#english" lang="en" dir="ltr">Read in English</a></div></section>'
        '<div class="page-prose"><p>' + he(profile["about_intro_he"]) + '</p><p>' + he(profile["lecture_leadin_he"]) + '</p>' + topics(lectures, "he") +
        '<p>' + he(profile["about_outro_he"]) + '</p>'
        '<details class="full-biography"><summary>עוד על הרקע שלי</summary>' + paragraphs(profile["extended_he"], he) + '</details>'
        '<div class="text-links"><a href="cv.html">לקורות החיים</a><a href="publications.html">לפרסומים ולמחקר</a>'
        '<a href="' + html(links["linkedin"]) + '" lang="en" dir="ltr">LinkedIn</a></div>'
        '<section class="english-profile" id="english" lang="en" dir="ltr" aria-labelledby="english-title">'
        '<h2 id="english-title">About me</h2>'
        '<p class="page-lead">' + html(profile["short_en"]) + '</p>'
        '<p>' + html(profile["about_intro_en"]) + '</p><p>' + html(profile["lecture_leadin_en"]) + '</p>' + topics(lectures, "en") +
        '<p>' + html(profile["about_outro_en"]) + '</p>'
        '<details class="full-biography"><summary>More about my background</summary>' + paragraphs(profile["extended_en"]) + '</details></section></div></div>'
    )


def artificial_intimacy_content(field):
    section_titles = {2: "מה משתנה בנו?", 5: "מה המרחב הזה מאפשר?"}
    parts = ['<article class="container page-content page-prose field-article" aria-label="' + html(field["heading"]) + '">']
    for i, paragraph in enumerate(field["paragraphs"]):
        if i in section_titles:
            parts.append('<h2>' + html(section_titles[i]) + '</h2>')
        formatted = he(paragraph)
        formatted = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", formatted)
        formatted = re.sub(r"\*([^*]+)\*", r'<cite lang="en" dir="ltr">\1</cite>', formatted)
        parts.append('<p>' + formatted + '</p>')
    parts.append('<p class="field-article-contact"><a href="index.html#contact">ליצירת קשר</a></p></article>')
    return "\n".join(parts)


def lecture_path(item):
    return "lecture-" + item["slug"] + ".html"


def lecture_contact(links):
    email = html(links["email"])
    return (
        '<section class="talk-contact" id="contact"><h2>לתיאום הרצאה</h2>'
        '<p><a href="mailto:' + email + '" dir="ltr">' + email + '</a></p>'
        '<a href="index.html#contact">לטופס יצירת קשר</a></section>'
    )


def lectures_content(lectures, links):
    entries = "".join(
        '<section class="talk-entry"><h2><a href="' + html(lecture_path(item)) + '">' + he(item["he"])
        + '</a></h2><p>' + he(item["summary_he"]) + '</p></section>'
        for item in lectures
    )
    return (
        '<div class="container page-content talk-catalog"><p class="page-lead talk-question">'
        'מי אנחנו נהיים כשאנחנו מדברים עם <bdi lang="en" dir="ltr">AI</bdi>?</p>'
        '<div class="talk-list">' + entries + '</div>' + lecture_contact(links) + '</div>'
    )


def lecture_content(item, lectures, links):
    other_talks = "".join(
        '<li><a href="' + html(lecture_path(other)) + '">' + he(other["he"]) + '</a></li>'
        for other in lectures if other["slug"] != item["slug"]
    )
    return (
        '<div class="container page-content talk-catalog">'
        '<p class="page-lead">' + he(item["summary_he"]) + '</p>'
        + lecture_contact(links)
        + '<section class="talk-contact"><h2><a href="lectures.html">לכל ההרצאות</a></h2>'
        '<ul class="page-lecture-list">' + other_talks + '</ul>'
        '<a href="index.html">לדף הבית</a></section></div>'
    )


def episode_content(episodes):
    approved = [episode for episode in episodes if episode.get("approved") is True]
    if not approved:
        return ""
    rows = []
    for episode in approved:
        if urlsplit(episode["url"]).scheme != "https":
            raise ValueError("Approved episode URLs must use https")
        rows.append('<li><a href="' + html(episode["url"]) + '">' + html(episode["title"]) + '</a></li>')
    return '<section class="episode-list"><h2>פרקי הפודקאסט</h2><ul>' + ''.join(rows) + '</ul></section>'


def intimacy_content(profile, links, episodes, contact, base):
    listening_links = platform_links(links)
    return (
        '<div class="container page-content"><section class="intimacy-intro" aria-labelledby="intimacy-description">'
        '<div><h2 id="intimacy-description" class="visually-hidden">תחום העיסוק</h2>'
        '<p class="page-lead">' + he(profile["tagline"]) + '</p></div>'
        '<img class="intimacy-art" src="images/artificial-intimacy.png" width="1254" height="1254" alt="" aria-hidden="true"></section>'
        '<section id="podcast" class="page-listening" aria-labelledby="listen-title"><h2 id="listen-title">להאזנה לפודקאסט</h2>'
        '<div class="listen-panel"><h3>איפה נוח לך להאזין?</h3>' + listening_links + '</div></section>' + episode_content(episodes) +
        '<section class="page-tiktok" aria-labelledby="tiktok-title"><p class="eyebrow">ערוץ הטיקטוק</p>'
        '<h2 id="tiktok-title">' + html(profile["brand"]) + '</h2>'
        '<p>שיחות אישיות עם <bdi lang="en" dir="ltr">AI</bdi></p>'
        + tiktok_link(links) + '</section>'
        '<!-- TODO: להוסיף כאן שאלות ותשובות מאושרות (FAQ) לאחר אישור אורי -->'
        + contact_section(links, contact, base, inner=True) + '</div>'
    )


def cv_content(profile):
    return (
        '<div class="container page-content page-prose"><p class="page-lead">' + he(profile["short_he"]) + '</p>'
        '<p><a class="button button-brown" href="assets/documents/cv-public.pdf">לקורות החיים המלאים (PDF)</a></p>'
        '<div class="text-links"><a href="about.html">לביוגרפיה המלאה</a><a href="publications.html">לפרסומים ולמחקר</a></div></div>'
    )


def publications_content(publications):
    sections = []
    for section in publications["sections"]:
        items = []
        for item in section["items"]:
            if item["kind"] == "publication":
                identifier = ('<p class="doi">DOI: <a href="' + html(item["url"]) + '">' + html(item["doi"]) + '</a></p>') if item.get("doi") and item.get("url") else ''
                items.append(
                    '<article class="paper" lang="en" dir="ltr"><h3>' + html(item["title"]) + '</h3>'
                    '<p class="journal">' + html(item["journal"]) + '</p><p>' + html(item["authors"]) + '</p>'
                    + identifier + '</article>'
                )
            else:
                title = he(item["title"])
                # Existing research titles contain approved English phrases, kept intact.
                if item["title"].startswith("עבודת דוקטורט: "):
                    title = 'עבודת דוקטורט: <bdi lang="en" dir="ltr">' + html(item["title"].split(": ", 1)[1]) + '</bdi>'
                elif re.match(r"^[A-Za-z]", item["title"]):
                    title = '<bdi lang="en" dir="ltr">' + html(item["title"]) + '</bdi>'
                items.append(
                    '<article class="research"><p class="research-date"><bdi dir="ltr">' + html(item["date"]) + '</bdi></p>'
                    '<h3>' + title + '</h3><p>' + he(item["description"]) + '</p></article>'
                )
        sections.append('<section class="publication-section"><h2>' + html(section["title"]) + '</h2>' + ''.join(items) + '</section>')
    return '<div class="container page-content page-prose">' + ''.join(sections) + '</div>'


def documents_content():
    return (
        '<div class="container page-content page-prose"><ul class="document-list">'
        '<li><a href="../assets/documents/cv-public.pdf">קורות חיים (PDF)</a></li>'
        '<li><a href="writing%20sample.pdf">דוגמת כתיבה (PDF)</a></li>'
        '<li><a href="linkedin%20samples.pdf">דוגמאות מפרסומים בלינקדאין (PDF)</a></li>'
        '</ul></div>'
    )


def build(output, preview=False):
    output = output.resolve()
    if output == ROOT or output in ROOT.parents:
        raise ValueError("Build output must be a dedicated directory, never the source repository or its ancestors")
    profile, links, lectures, settings, episodes, publications, contact = [load(name) for name in (
        "profile", "links", "lectures", "settings", "episodes", "publications", "contact"
    )]
    field = load("artificial-intimacy")
    base = settings["base_url"].rstrip("/") + "/"
    parsed_base = urlsplit(base)
    if parsed_base.scheme != "https" or not parsed_base.netloc or parsed_base.query or parsed_base.fragment:
        raise ValueError("content/settings.json base_url must be an absolute HTTPS URL without query or fragment")
    source_pdfs = [ROOT / "docs" / name for name in PUBLIC_PDFS] + [ROOT / "assets" / "documents" / "cv-public.pdf"]
    for path in source_pdfs:
        if not path.is_file():
            raise FileNotFoundError("Required public document is missing: " + str(path))
    # A strict allowlist prevents stale or private documents from entering a deployment.
    allowed = {"index.html", "what-is-artificial-intimacy.html", "about.html", "lectures.html", "intimacy.html", "cv.html", "publications.html", "docs/index.html", "404.html", "thanks.html",
               "theme.css", "pages.css", "sitemap.xml", "robots.txt", "assets/documents/cv-public.pdf"}
    slugs = [item["slug"] for item in lectures]
    if len(slugs) != len(set(slugs)) or not all(re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug) for slug in slugs):
        raise ValueError("Lecture slugs must be unique and URL-safe")
    allowed.add("mandate/index.html")
    allowed.update(lecture_path(item) for item in lectures)
    allowed.update("docs/" + name for name in PUBLIC_PDFS)
    allowed.update("images/" + image.name for image in (ROOT / "assets/images").glob("*.png"))
    allowed.update({"images/organization-haifa.svg", "images/organization-hotam.svg", "images/ai-va-chaverim-132.jpg"})
    allowed.update("icons/" + icon.name for icon in (ROOT / "assets/icons").glob("*.svg"))
    if preview:
        allowed.add("review.html")  # Existing local review controls are never part of production.
    if output.exists():
        unexpected = [str(path.relative_to(output)) for path in output.rglob("*")
                      if path.is_file() and path.relative_to(output).as_posix() not in allowed]
        if unexpected:
            raise ValueError("Unexpected files in build output; use a fresh output directory: " + ", ".join(unexpected))
    render_homepage(output)
    (output / "mandate").mkdir(parents=True, exist_ok=True)
    shutil.copyfile(ROOT / "mandate/index.html", output / "mandate/index.html")
    shutil.copyfile(ROOT / "assets/pages.css", output / "pages.css")
    (output / "assets/documents").mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source_pdfs[-1], output / "assets/documents/cv-public.pdf")
    (output / "docs").mkdir(exist_ok=True)
    for name in PUBLIC_PDFS:
        shutil.copyfile(ROOT / "docs" / name, output / "docs" / name)

    home_path = output / "index.html"
    homepage = home_path.read_text(encoding="utf-8")
    if not preview:
        homepage = re.sub(r'\s*<meta name="robots" content="noindex, nofollow">', '', homepage)
    homepage = homepage.replace('<link rel="stylesheet" href="theme.css">', '<link rel="stylesheet" href="theme.css">\n  <link rel="stylesheet" href="pages.css">')
    homepage = re.sub(r'<header class="site-header">.*?</header>', header(profile, links, current="index.html"), homepage, flags=re.DOTALL)
    homepage = re.sub(r'<footer class="site-footer">.*?</footer>', footer(profile), homepage, flags=re.DOTALL)
    homepage = homepage.replace('<div class="text-links">', '<div class="text-links"><a href="about.html">לאודות המלא</a>', 1)
    home_path.write_text(homepage, encoding="utf-8")

    template = (ROOT / "templates/page.html").read_text(encoding="utf-8")
    schema = structured_data(profile, links, base)
    pages = [
        ("about.html", "אודות", profile["short_he"], about_content(profile, links, lectures), schema),
        ("what-is-artificial-intimacy.html", field["heading"], field["intro"], artificial_intimacy_content(field), ""),
        ("lectures.html", "הרצאות", "הרצאות של אורי גביש על בינה מלאכותית, קשרים אנושיים, הורות וחינוך.", lectures_content(lectures, links), ""),
        ("intimacy.html", profile["brand"], profile["tagline"], intimacy_content(profile, links, episodes, contact, base), schema),
        ("cv.html", "קורות חיים", profile["short_he"], cv_content(profile), ""),
        ("publications.html", publications["page_title"], publications["meta_description"], publications_content(publications), ""),
        ("docs/index.html", "מסמכים", "קורות החיים שלי ומסמכים מקוריים.", documents_content(), ""),
        ("thanks.html", "תודה על הפנייה", "תודה שיצרתם קשר.",
         '<div class="container page-content page-prose"><p>אשמח להיות בקשר.</p><p><a class="button button-brown" href="index.html">בחזרה לדף הבית</a></p></div>', ""),
        ("404.html", "העמוד לא נמצא", "הכתובת המבוקשת אינה קיימת באתר " + profile["brand"] + ".",
         '<div class="container page-content page-prose"><p>העמוד המבוקש אינו קיים.</p><p><a href="' + html(parsed_base.path) + '">לדף הבית</a></p></div>', ""),
    ]
    pages.extend(
        (lecture_path(item), item["he"], item["summary_he"], lecture_content(item, lectures, links), "")
        for item in lectures
    )
    public_paths = [""]
    for path, heading, description, content, graph in pages:
        is_not_found = path == "404.html"
        noindex = path in ("404.html", "thanks.html")
        prefix = parsed_base.path if is_not_found else ("../" if path.startswith("docs/") else "")
        canonical_path = "docs/" if path == "docs/index.html" else path
        title = heading + " | " + profile["brand"]
        if heading == profile["brand"]:
            title = heading + " — הפודקאסט וערוץ הטיקטוק"
        values = {
            "title": html(title), "description": html(description), "canonical": html(base + canonical_path),
            "heading": html(heading), "brand": html(profile["brand"]), "prefix": html(prefix),
            "site_header": header(profile, links, prefix, canonical_path), "site_footer": footer(profile, prefix),
            "content": content, "structured_data": graph,
            "robots": '<meta name="robots" content="noindex, nofollow">' if preview else ('<meta name="robots" content="noindex, follow">' if noindex else ""),
        }
        rendered = re.sub(r"\{\{(\w+)\}\}", lambda match: values[match[1]], template)
        if "{{" in rendered:
            raise ValueError("Unresolved template variable in " + path)
        (output / path).write_text(rendered, encoding="utf-8")
        if not noindex:
            public_paths.append(canonical_path)

    sitemap = Element("urlset", xmlns="http://www.sitemaps.org/schemas/sitemap/0.9")
    for path in public_paths:
        SubElement(SubElement(sitemap, "url"), "loc").text = base + path
    ElementTree(sitemap).write(output / "sitemap.xml", encoding="utf-8", xml_declaration=True)
    (output / "robots.txt").write_text("User-agent: *\nAllow: /\n\nSitemap: " + base + "sitemap.xml\n", encoding="utf-8")
    print("Static site built:", output)
    print("Public pages:", len(public_paths), "plus noindex 404 and thanks pages; public PDF files:", len(source_pdfs))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "_site")
    parser.add_argument("--preview", action="store_true", help="Mark every HTML page noindex while preserving production canonical URLs")
    args = parser.parse_args()
    build(args.output, preview=args.preview)
