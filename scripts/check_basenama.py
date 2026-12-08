#!/usr/bin/env python3
"""Dependency-free smoke checks for the static BaseNama site."""
from __future__ import annotations

import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
INDEX = SITE / "index.html"


class AuditParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ids: list[str] = []
        self.fragments: list[str] = []
        self.external_blank: list[tuple[str, str]] = []
        self.images_without_alt: list[str] = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if attrs.get("id"):
            self.ids.append(attrs["id"])
        if tag == "a":
            href = attrs.get("href", "")
            if href.startswith("#") and len(href) > 1:
                self.fragments.append(href[1:])
            if attrs.get("target") == "_blank":
                self.external_blank.append((href, attrs.get("rel", "")))
        if tag == "img" and "alt" not in attrs:
            self.images_without_alt.append(attrs.get("src", "(dynamic image)"))


def relative_luminance(hex_color: str) -> float:
    value = hex_color.lstrip("#")
    channels = [int(value[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    linear = [channel / 12.92 if channel <= 0.04045 else ((channel + 0.055) / 1.055) ** 2.4 for channel in channels]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def contrast_ratio(foreground: str, background: str) -> float:
    first, second = relative_luminance(foreground), relative_luminance(background)
    return (max(first, second) + 0.05) / (min(first, second) + 0.05)


def fail(message: str):
    print(f"FAIL: {message}")
    return 1


def main() -> int:
    errors: list[str] = []
    if not INDEX.is_file():
        return fail("site/index.html is missing")
    html = INDEX.read_text(encoding="utf-8")
    parser = AuditParser()
    parser.feed(html)
    parser.close()

    duplicates = sorted({item for item in parser.ids if parser.ids.count(item) > 1})
    if duplicates:
        errors.append("duplicate HTML IDs: " + ", ".join(duplicates))
    missing = sorted(set(parser.fragments) - set(parser.ids))
    if missing:
        errors.append("broken in-page links: " + ", ".join("#" + item for item in missing))
    unsafe = [href for href, rel in parser.external_blank if "noopener" not in rel.split()]
    if unsafe:
        errors.append('target="_blank" links missing rel="noopener": ' + ", ".join(unsafe))
    if parser.images_without_alt:
        errors.append("images missing alt attributes: " + ", ".join(parser.images_without_alt))
    if 'name="google-site-verification"' not in html:
        errors.append("Google Search Console verification meta tag is missing")
    if "https://wa.me/6285876832230" not in html:
        errors.append("expected WhatsApp order destination is missing")
    if "prefers-reduced-motion" not in html:
        errors.append("reduced-motion handling is missing")

    def tokens(block: str) -> dict[str, str]:
        return dict(re.findall(r"(--[a-z0-9-]+)\s*:\s*(#[0-9a-fA-F]{6})\b", block))

    dark_block = re.search(r"\n:root\{(.*?)\n\}", html, re.S)
    light_block = re.search(r':root\[data-theme="light"\]\{(.*?)\n\}', html, re.S)
    auto_block = re.search(r':root:not\(\[data-theme="dark"\]\):not\(\[data-theme="light"\]\)\{(.*?)\n  \}', html, re.S)
    if not (dark_block and light_block and auto_block):
        errors.append("theme token blocks (dark, light, auto-light) could not be found")
    else:
        dark = tokens(dark_block.group(1))
        light = {**dark, **tokens(light_block.group(1))}
        auto = {**dark, **tokens(auto_block.group(1))}
        for key in ("--bg", "--bg2", "--text", "--text2", "--muted", "--solid", "--on-solid"):
            if light.get(key) != auto.get(key):
                errors.append(f"auto-light theme differs from manual light theme for {key}")
        for name, theme in (("dark", dark), ("light", light)):
            for fg in ("--text", "--text2", "--muted"):
                for bg in ("--bg", "--bg2"):
                    ratio = contrast_ratio(theme[fg], theme[bg])
                    if ratio < 4.5:
                        errors.append(f"{name}-theme text contrast fails WCAG AA: {fg} on {bg} = {ratio:.2f}:1")
            for fg, bg in (("--on-solid", "--solid"), ("--on-wa", "--wa")):
                ratio = contrast_ratio(theme[fg], theme[bg])
                if ratio < 4.5:
                    errors.append(f"{name}-theme button contrast fails WCAG AA: {fg} on {bg} = {ratio:.2f}:1")

    for pattern, what in (
        (r"\.dock button\{[^}]*min-width:44px;min-height:44px", ".dock tab touch target"),
        (r"\.icon-btn\{[^}]*width:44px;height:44px", ".icon-btn touch target"),
        (r"\.chip\{[^}]*min-height:44px", ".chip touch target"),
        (r"\.btn-sm\{[^}]*min-height:44px", ".btn-sm touch target"),
    ):
        if not re.search(pattern, html):
            errors.append(f"touch-target rule missing: {what}")

    dock = re.search(r'<nav class="dock[^"]*"[^>]*>(.*?)</nav>', html, re.S)
    if not dock:
        errors.append("bottom navigation (.dock) is missing")
    else:
        tabs = re.findall(r'<button [^>]*role="tab"[^>]*>', dock.group(1))
        if len(tabs) != 3 or not all("aria-controls=" in t and "aria-selected=" in t for t in tabs):
            errors.append("bottom navigation must have exactly 3 role=tab buttons with aria-controls/aria-selected")
        for tid in ("tab-home", "tab-harga", "tab-tentang"):
            if f'id="{tid}"' not in html:
                errors.append(f"tab panel #{tid} is missing")
    if '<h1>Jasa Desain Base Nama</h1>' not in html:
        errors.append('main title must be exactly "Jasa Desain Base Nama"')
    if 'by: <a href="https://www.tiktok.com/@mujib_syarif"' not in html:
        errors.append('subtitle "by: Mujib, S.Coc." must link to the TikTok profile')

    if errors:
        for error in errors:
            print("FAIL:", error)
        return 1
    print(
        "PASS: HTML IDs and in-page links, external-link safety, image alt attributes, "
        "required metadata, reduced-motion support, theme contrast, touch targets, bottom navigation, and site identity."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
