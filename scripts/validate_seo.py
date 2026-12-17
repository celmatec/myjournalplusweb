#!/usr/bin/env python3
"""
MyJournal+ SEO validation script
--------------------------------
Checks the five public pages and supporting SEO files for:
  - Unique titles and meta descriptions
  - Canonical URLs
  - Open Graph and Twitter metadata
  - H1 presence
  - robots directives
  - JSON-LD parseability
  - Image alt attributes (missing count)
  - Broken internal links (relative paths that don't resolve)
  - sitemap.xml entries
  - robots.txt presence and sitemap reference
  - Placeholder metadata detection

Usage (from repository root):
  python scripts/validate_seo.py
  python3 scripts/validate_seo.py --root .

Exit code 0 = no errors (warnings allowed).
Exit code 1 = one or more errors.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple
from urllib.parse import urlparse

PUBLIC_PAGES = [
    ("index.html", "https://myjournalplus.com/", "/"),
    ("about.html", "https://myjournalplus.com/about", "/about"),
    ("updates.html", "https://myjournalplus.com/updates", "/updates"),
    ("privacy.html", "https://myjournalplus.com/privacy", "/privacy"),
    ("terms.html", "https://myjournalplus.com/terms", "/terms"),
]

REQUIRED_META = [
    ("name", "description"),
    ("property", "og:title"),
    ("property", "og:description"),
    ("property", "og:url"),
    ("property", "og:image"),
    ("name", "twitter:card"),
    ("name", "twitter:title"),
    ("name", "twitter:description"),
]


class PageParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.title_parts: List[str] = []
        self.in_title = False
        self.metas: List[Dict[str, str]] = []
        self.canonical: Optional[str] = None
        self.h1_count = 0
        self.h1_texts: List[str] = []
        self.in_h1 = False
        self.h1_buf: List[str] = []
        self.images_missing_alt = 0
        self.images_total = 0
        self.internal_links: List[str] = []
        self.json_ld: List[str] = []
        self.in_ld = False
        self.ld_buf: List[str] = []
        self.scripts_type: Optional[str] = None

    def handle_starttag(self, tag: str, attrs: List[Tuple[str, Optional[str]]]) -> None:
        ad = {k: (v or "") for k, v in attrs}
        if tag == "title":
            self.in_title = True
            self.title_parts = []
        elif tag == "meta":
            self.metas.append(ad)
        elif tag == "link" and ad.get("rel", "").lower() == "canonical":
            self.canonical = ad.get("href") or None
        elif tag == "h1":
            self.in_h1 = True
            self.h1_buf = []
            self.h1_count += 1
        elif tag == "img":
            self.images_total += 1
            if "alt" not in ad:
                self.images_missing_alt += 1
        elif tag == "a":
            href = ad.get("href") or ""
            if href and not href.startswith(("http://", "https://", "mailto:", "tel:", "#", "javascript:")):
                self.internal_links.append(href)
            elif href.startswith("https://myjournalplus.com/"):
                path = urlparse(href).path or "/"
                self.internal_links.append(path)
        elif tag == "script":
            self.scripts_type = ad.get("type")
            if self.scripts_type == "application/ld+json":
                self.in_ld = True
                self.ld_buf = []

    def handle_endtag(self, tag: str) -> None:
        if tag == "title":
            self.in_title = False
        elif tag == "h1":
            self.in_h1 = False
            self.h1_texts.append("".join(self.h1_buf).strip())
        elif tag == "script" and self.in_ld:
            self.in_ld = False
            self.json_ld.append("".join(self.ld_buf).strip())
            self.scripts_type = None

    def handle_data(self, data: str) -> None:
        if self.in_title:
            self.title_parts.append(data)
        if self.in_h1:
            self.h1_buf.append(data)
        if self.in_ld:
            self.ld_buf.append(data)

    @property
    def title(self) -> str:
        return "".join(self.title_parts).strip()

    def meta_content(self, *, name: Optional[str] = None, prop: Optional[str] = None) -> Optional[str]:
        for m in self.metas:
            if name and m.get("name", "").lower() == name.lower():
                return m.get("content")
            if prop and m.get("property", "").lower() == prop.lower():
                return m.get("content")
        return None


def is_placeholder(value: Optional[str]) -> bool:
    if not value:
        return True
    v = value.strip().lower()
    if not v:
        return True
    markers = ["todo", "placeholder", "lorem ipsum", "xxx", "[insert", "tbd"]
    return any(m in v for m in markers)


def resolve_local(root: Path, href: str) -> Optional[Path]:
    href = href.split("?")[0].split("#")[0]
    if not href or href.startswith(("http://", "https://", "mailto:", "tel:")):
        return None
    if href.startswith("/"):
        href = href[1:]
    if href == "" or href.endswith("/"):
        candidates = [root / "index.html"]
    else:
        candidates = [
            root / href,
            root / f"{href}.html",
            root / href / "index.html",
        ]
    for c in candidates:
        if c.exists() and c.is_file():
            return c
    return None


def validate(root: Path) -> Tuple[List[str], List[str]]:
    errors: List[str] = []
    warnings: List[str] = []

    titles: Dict[str, str] = {}
    descriptions: Dict[str, str] = {}

    for filename, expected_canonical, path_label in PUBLIC_PAGES:
        fp = root / filename
        if not fp.exists():
            errors.append(f"[missing] {filename} not found")
            continue

        html = fp.read_text(encoding="utf-8", errors="replace")
        parser = PageParser()
        try:
            parser.feed(html)
        except Exception as e:
            errors.append(f"[{filename}] HTML parse error: {e}")
            continue

        # Title
        if not parser.title:
            errors.append(f"[{filename}] Missing <title>")
        else:
            if is_placeholder(parser.title):
                errors.append(f"[{filename}] Placeholder title: {parser.title!r}")
            if parser.title in titles.values():
                dup = [k for k, v in titles.items() if v == parser.title]
                errors.append(f"[{filename}] Duplicate title with {dup}: {parser.title!r}")
            titles[filename] = parser.title
            if len(parser.title) > 70:
                warnings.append(f"[{filename}] Title longer than 70 chars ({len(parser.title)})")

        # Description
        desc = parser.meta_content(name="description")
        if not desc:
            errors.append(f"[{filename}] Missing meta description")
        else:
            if is_placeholder(desc):
                errors.append(f"[{filename}] Placeholder description")
            if desc in descriptions.values():
                dup = [k for k, v in descriptions.items() if v == desc]
                errors.append(f"[{filename}] Duplicate description with {dup}")
            descriptions[filename] = desc
            if len(desc) < 50:
                warnings.append(f"[{filename}] Description short ({len(desc)} chars)")
            if len(desc) > 170:
                warnings.append(f"[{filename}] Description long ({len(desc)} chars)")

        # Canonical
        if not parser.canonical:
            errors.append(f"[{filename}] Missing canonical link")
        else:
            can = parser.canonical.rstrip("/")
            exp = expected_canonical.rstrip("/")
            if can != exp and parser.canonical != expected_canonical:
                # allow trailing slash only on home
                if not (path_label == "/" and parser.canonical in (expected_canonical, expected_canonical.rstrip("/"))):
                    warnings.append(
                        f"[{filename}] Canonical {parser.canonical!r} differs from expected {expected_canonical!r}"
                    )

        # OG / Twitter
        for key, val in REQUIRED_META:
            content = parser.meta_content(name=val if key == "name" else None, prop=val if key == "property" else None)
            if not content:
                errors.append(f"[{filename}] Missing {key}={val}")
            elif is_placeholder(content):
                errors.append(f"[{filename}] Placeholder in {val}")

        # H1
        if parser.h1_count == 0:
            errors.append(f"[{filename}] Missing H1")
        elif parser.h1_count > 1:
            warnings.append(f"[{filename}] Multiple H1 tags ({parser.h1_count})")

        # robots
        robots = parser.meta_content(name="robots")
        if robots and "noindex" in robots.lower():
            errors.append(f"[{filename}] Public page has noindex: {robots}")

        # JSON-LD
        for i, block in enumerate(parser.json_ld):
            try:
                json.loads(block)
            except json.JSONDecodeError as e:
                errors.append(f"[{filename}] Invalid JSON-LD #{i+1}: {e}")

        # Images alt
        if parser.images_missing_alt:
            warnings.append(
                f"[{filename}] {parser.images_missing_alt}/{parser.images_total} images missing alt"
            )

        # Internal links
        for href in parser.internal_links:
            if href.startswith("api/") or href.startswith("/api/"):
                continue
            resolved = resolve_local(root, href)
            if resolved is None:
                # allow common app routes that are real pages but may not be in public set
                known = {
                    "login", "signup", "payment", "home", "settings", "updates",
                    "about", "privacy", "terms", "offline", "pin", "mood",
                    "ai-insights", "confirm", "reset-password",
                }
                clean = href.lstrip("/").split("/")[0].split(".")[0]
                if clean in known or href in ("/", ""):
                    continue
                warnings.append(f"[{filename}] Unresolved internal link: {href}")

    # robots.txt
    robots_path = root / "robots.txt"
    if not robots_path.exists():
        errors.append("[robots.txt] Missing")
    else:
        robots_txt = robots_path.read_text(encoding="utf-8", errors="replace")
        if "Sitemap:" not in robots_txt and "sitemap:" not in robots_txt.lower():
            warnings.append("[robots.txt] No Sitemap directive")
        if "llms.txt" not in robots_txt:
            warnings.append("[robots.txt] Does not explicitly allow llms.txt (optional)")

    # sitemap
    sm_path = root / "sitemap.xml"
    if not sm_path.exists():
        errors.append("[sitemap.xml] Missing")
    else:
        sm = sm_path.read_text(encoding="utf-8", errors="replace")
        for _, url, _ in PUBLIC_PAGES:
            if url not in sm and url.rstrip("/") not in sm:
                errors.append(f"[sitemap.xml] Missing {url}")
        # private paths should not be listed
        for bad in ["/home", "/edit", "/payment", "/login", "/dashboard"]:
            if f"myjournalplus.com{bad}" in sm:
                errors.append(f"[sitemap.xml] Private path listed: {bad}")

    # llms.txt
    if not (root / "llms.txt").exists():
        warnings.append("[llms.txt] Missing (recommended for AI discoverability)")

    return errors, warnings


def main() -> int:
    ap = argparse.ArgumentParser(description="Validate MyJournal+ public SEO")
    ap.add_argument("--root", default=".", help="Repository root (default: .)")
    args = ap.parse_args()
    root = Path(args.root).resolve()

    print(f"MyJournal+ SEO validation — root: {root}\n")
    errors, warnings = validate(root)

    if warnings:
        print("Warnings:")
        for w in warnings:
            print(f"  ⚠  {w}")
        print()

    if errors:
        print("Errors:")
        for e in errors:
            print(f"  ✖  {e}")
        print(f"\nResult: FAIL ({len(errors)} error(s), {len(warnings)} warning(s))")
        return 1

    print(f"Result: PASS ({len(warnings)} warning(s))")
    return 0


if __name__ == "__main__":
    sys.exit(main())
