#!/usr/bin/env python3
"""Publish content/posts/master post.md to a Telegraph page.

Wiki links ([[Review]] / [[path/Review|alias]]) are resolved to the review's
`externalUrl` (the Telegram post). Reviews without an externalUrl (not yet
published) are rendered as plain text with a ⏳ marker.

Markdown images (![alt](https://...)) are embedded as-is. Obsidian image
embeds (![[image.png]] / ![[folder/image.png|alias]]) are resolved inside
`content/assets` and published with the raw GitHub URL (override with
TELEGRAPH_ASSET_BASE_URL).

Usage:
  telegraph_master_post.py VAULT_ROOT --dry-run [--out preview.html]
      Build the page and print stats; nothing is sent.
  telegraph_master_post.py VAULT_ROOT --create
      Create a new page once and print its path (store it as TELEGRAPH_PATH).
  telegraph_master_post.py VAULT_ROOT
      Update the existing page (editPage). Needs TELEGRAPH_TOKEN and
      TELEGRAPH_PATH; without a token it exits 0 and does nothing.

Environment: TELEGRAPH_TOKEN, TELEGRAPH_PATH, TELEGRAPH_TITLE (optional),
TELEGRAPH_AUTHOR_NAME, TELEGRAPH_AUTHOR_URL (optional),
TELEGRAPH_ASSET_BASE_URL (optional).
"""
import argparse
import html
import json
import os
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

MASTER_POST = Path("content/posts/master post.md")
REVIEWS_DIR = Path("content/reviews")
ASSETS_DIR = Path("content/assets")
DEFAULT_ASSET_BASE_URL = (
    "https://raw.githubusercontent.com/pepethelis/can-drink-this/main/content/assets"
)
MAX_CONTENT_BYTES = 64 * 1024  # Telegraph limit for `content`
PENDING = " ⏳"
BRAND_MARK = "◾️"

WIKILINK = re.compile(r"\[\[([^\]|]+)(?:\|([^\]]*))?\]\]")
MDLINK = re.compile(r"\[([^\]]+)\]\((https?://[^)\s]+)\)")
WIKI_EMBED = re.compile(r"!\[\[([^\]|]+)(?:\|([^\]]*))?\]\]")
IMAGE_MD = re.compile(r"!\[([^\]]*)\]\((https?://[^)\s]+)\)")
INLINE = re.compile(
    r"(?P<embed>!\[\[[^\]]+\]\])"
    r"|(?P<img>!\[[^\]]*\]\(https?://[^)\s]+\))"
    r"|(?P<wiki>\[\[[^\]]+\]\])"
    r"|(?P<md>\[[^\]]+\]\(https?://[^)\s]+\))"
    r"|`(?P<code>[^`]+)`"
    r"|\*\*\*(?P<bi>[^*]+)\*\*\*"
    r"|\*\*(?P<b>[^*]+)\*\*"
    r"|(?<![*\w])\*(?P<i>[^*\s][^*]*)\*(?![*\w])"
)


def norm(name: str) -> str:
    name = name.strip().replace("\\", "/").split("/")[-1]
    if name.lower().endswith(".md"):
        name = name[:-3]
    return name.replace("’", "'").replace("ʼ", "'").strip().lower()


def split_frontmatter(text: str) -> tuple[str, str]:
    if text.startswith("---"):
        end = text.find("\n---", 3)
        if end != -1:
            return text[3:end], text[end + 4 :].lstrip("\r\n")
    return "", text


def norm_path(name: str) -> str:
    name = name.strip().replace("\\", "/").lower()
    return name[:-3] if name.endswith(".md") else name


def load_targets(root: Path) -> dict[str, str | None]:
    """Map link keys -> externalUrl (None if not published).

    Keys are both the full vault-relative path ("content/reviews/own/x") and the
    bare name ("x"). Reviews are indexed before posts, so on a bare-name clash
    (e.g. a review and a post both called "Nonstop zoom") the review wins.
    """
    urls: dict[str, str | None] = {}
    for folder in (REVIEWS_DIR, MASTER_POST.parent):
        for path in sorted((root / folder).rglob("*.md")):
            fm, _ = split_frontmatter(path.read_text(encoding="utf-8"))
            m = re.search(r"^externalUrl:\s*[\"']?(https?://[^\s\"']+)", fm, re.M)
            url = m.group(1) if m else None
            urls[norm_path(path.relative_to(root).as_posix())] = url
            key = norm(path.name)
            # Same bare name in several folders: keep the first one that has a URL.
            if key not in urls or (urls[key] is None and url and folder == REVIEWS_DIR):
                urls[key] = url
    return urls


def load_asset_index(root: Path) -> dict[str, list[str]]:
    """Map asset basenames to paths relative to content/assets."""
    assets_root = root / ASSETS_DIR
    index: dict[str, list[str]] = {}
    if not assets_root.is_dir():
        return index
    for path in sorted(assets_root.rglob("*")):
        if path.is_file():
            index.setdefault(path.name, []).append(
                path.relative_to(assets_root).as_posix()
            )
    return index


class Converter:
    def __init__(
        self,
        urls: dict[str, str | None],
        assets_root: Path,
        asset_index: dict[str, list[str]],
    ):
        self.urls = urls
        self.assets_root = assets_root
        self.asset_index = asset_index
        self.asset_base_url = os.environ.get(
            "TELEGRAPH_ASSET_BASE_URL", DEFAULT_ASSET_BASE_URL
        ).rstrip("/")
        self.linked = 0
        self.pending = 0
        self.missing: list[str] = []
        self.images = 0
        self.local_images = 0
        self.missing_images: list[str] = []

    def local_image_url(self, target: str) -> str | None:
        trimmed = target.strip().replace("\\", "/")
        if trimmed.startswith(("http://", "https://")):
            return trimmed
        if trimmed.startswith("content/assets/"):
            trimmed = trimmed[len("content/assets/") :]
        trimmed = trimmed.lstrip("/")
        if not trimmed:
            return None
        if "/" in trimmed:
            direct = self.assets_root / trimmed
            try:
                relative = (
                    direct.resolve().relative_to(self.assets_root.resolve()).as_posix()
                )
            except ValueError:
                return None
            if direct.is_file():
                return f"{self.asset_base_url}/{urllib.parse.quote(relative, safe='/')}"
        else:
            matches = self.asset_index.get(trimmed, [])
            if len(matches) == 1:
                return f"{self.asset_base_url}/{urllib.parse.quote(matches[0], safe='/')}"
        return None

    def image(self, raw: str):
        if raw.startswith("![["):
            m = WIKI_EMBED.fullmatch(raw)
            target, alias = m.group(1), m.group(2)
            label = (
                alias.strip()
                if alias and alias.strip()
                else target.strip().replace("\\", "/").split("/")[-1]
            )
            url = self.local_image_url(target)
            if not url:
                self.missing_images.append(target)
                return label
            self.images += 1
            if not target.strip().startswith(("http://", "https://")):
                self.local_images += 1
            return {"tag": "img", "attrs": {"src": url}}
        m = IMAGE_MD.fullmatch(raw)
        self.images += 1
        return {"tag": "img", "attrs": {"src": m.group(2)}}

    def wiki(self, raw: str):
        m = WIKILINK.fullmatch(raw)
        target, alias = m.group(1), m.group(2)
        label = alias.strip() if alias and alias.strip() else target.split("/")[-1]
        key = norm_path(target) if "/" in target and norm_path(target) in self.urls else norm(target)
        if key not in self.urls:
            self.missing.append(target)
            return label
        url = self.urls[key]
        if url is None:
            self.pending += 1
            return label + PENDING
        self.linked += 1
        return {"tag": "a", "attrs": {"href": url}, "children": [label]}

    def inline(self, text: str) -> list:
        out: list = []
        pos = 0
        for m in INLINE.finditer(text):
            if m.start() > pos:
                out.append(text[pos : m.start()])
            if m.group("embed") or m.group("img"):
                out.append(self.image(m.group(0)))
            elif m.group("wiki"):
                out.append(self.wiki(m.group("wiki")))
            elif m.group("md"):
                mm = MDLINK.fullmatch(m.group("md"))
                out.append({"tag": "a", "attrs": {"href": mm.group(2)}, "children": [mm.group(1)]})
            elif m.group("code"):
                out.append({"tag": "code", "children": [m.group("code")]})
            elif m.group("bi"):
                out.append({"tag": "b", "children": [{"tag": "i", "children": [m.group("bi")]}]})
            elif m.group("b"):
                out.append({"tag": "b", "children": [m.group("b")]})
            elif m.group("i"):
                out.append({"tag": "i", "children": [m.group("i")]})
            pos = m.end()
        if pos < len(text):
            out.append(text[pos:])
        # merge adjacent strings
        merged: list = []
        for node in out:
            if isinstance(node, str) and merged and isinstance(merged[-1], str):
                merged[-1] += node
            elif node != "":
                merged.append(node)
        return merged

    def convert(self, body: str) -> list:
        lines = [l.rstrip() for l in body.replace("\r\n", "\n").split("\n")]
        nodes: list = []
        para: list = []
        items: list = []
        prev_kind = "blank"  # blank | text | list | heading | hr

        def flush():
            nonlocal para, items
            if para:
                children: list = []
                for i, line in enumerate(para):
                    if i:
                        children.append({"tag": "br"})
                    children.extend(self.inline(line))
                nodes.append({"tag": "p", "children": children})
                para = []
            if items:
                nodes.append({"tag": "ul", "children": items})
                items = []

        for line in lines:
            s = line.strip()
            if not s:
                flush()
                prev_kind = "blank"
                continue
            if s == "---":
                flush()
                nodes.append({"tag": "hr"})
                prev_kind = "hr"
                continue
            if WIKI_EMBED.fullmatch(s) or IMAGE_MD.fullmatch(s):
                flush()
                image = self.image(s)
                if isinstance(image, dict):
                    nodes.append({"tag": "figure", "children": [image]})
                else:
                    nodes.append({"tag": "p", "children": [image]})
                prev_kind = "figure"
                continue
            if s.startswith("- "):
                if para:
                    flush()
                items.append({"tag": "li", "children": self.inline(s[2:])})
                prev_kind = "list"
                continue
            md_heading = re.match(r"^(#{1,6})\s+(.+?)\s*#*$", s)
            if md_heading:
                # Telegraph has only h3/h4: #/## -> h3, ### -> h4, deeper -> bold line.
                flush()
                level = len(md_heading.group(1))
                title = md_heading.group(2).lstrip("◾️").strip()
                if level <= 2:
                    nodes.append({"tag": "h3", "children": self.inline(title)})
                elif level == 3:
                    nodes.append({"tag": "h4", "children": self.inline(title)})
                else:
                    para.append(title if title.startswith("*") else f"**{title}**")
                    flush()
                prev_kind = "heading"
                continue
            if s.startswith(BRAND_MARK) or s.startswith("◾"):
                flush()
                title = s.lstrip("◾️").strip()
                nodes.append({"tag": "h4", "children": self.inline(title)})
                prev_kind = "heading"
                continue
            if s.endswith(":") and prev_kind in ("blank", "hr") and "[[" not in s:
                flush()
                nodes.append({"tag": "h3", "children": self.inline(s)})
                prev_kind = "heading"
                continue
            if s.endswith(":") and prev_kind == "list":
                # sub-line inside a brand block, e.g. "Monster juiced:"
                flush()
                para.append(s if s.startswith("*") else f"**{s}**")
                flush()
                prev_kind = "heading"
                continue
            if items:
                flush()
            para.append(s)
            prev_kind = "text"
        flush()
        return nodes


def to_html(nodes: list) -> str:
    def render(n) -> str:
        if isinstance(n, str):
            return html.escape(n)
        attrs = "".join(f' {k}="{html.escape(v)}"' for k, v in n.get("attrs", {}).items())
        if n["tag"] in ("br", "hr"):
            return f"<{n['tag']}>"
        inner = "".join(render(c) for c in n.get("children", []))
        return f"<{n['tag']}{attrs}>{inner}</{n['tag']}>"

    return "".join(render(n) for n in nodes)


def api(method: str, params: dict) -> dict:
    data = urllib.parse.urlencode(params).encode()
    req = urllib.request.Request(f"https://api.telegra.ph/{method}", data=data)
    with urllib.request.urlopen(req, timeout=60) as resp:
        result = json.load(resp)
    if not result.get("ok"):
        raise SystemExit(f"Telegraph {method} failed: {result.get('error')}")
    return result["result"]


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("root", type=Path)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--create", action="store_true")
    ap.add_argument("--out", type=Path, help="write an HTML preview (with --dry-run)")
    args = ap.parse_args()

    fm, body = split_frontmatter((args.root / MASTER_POST).read_text(encoding="utf-8"))
    alias = re.search(r"^aliases:\s*\n\s*-\s*(.+)$", fm, re.M)
    title = os.environ.get("TELEGRAPH_TITLE") or (alias.group(1).strip() if alias else "Майстер-пост")

    conv = Converter(
        load_targets(args.root),
        args.root / ASSETS_DIR,
        load_asset_index(args.root),
    )
    nodes = conv.convert(body)
    content = json.dumps(nodes, ensure_ascii=False, separators=(",", ":"))
    size = len(content.encode("utf-8"))

    print(f"title: {title}")
    print(
        f"links: {conv.linked}, pending ⏳: {conv.pending}, unresolved: {len(conv.missing)}, "
        f"images: {conv.images} (local: {conv.local_images}), "
        f"unresolved images: {len(conv.missing_images)}"
    )
    print(f"content size: {size} / {MAX_CONTENT_BYTES} bytes ({size * 100 // MAX_CONTENT_BYTES}%)")
    for target in conv.missing:
        print(f"::warning::unresolved wiki link [[{target}]] (rendered as plain text)")
    for target in conv.missing_images:
        print(f"::warning::unresolved local image [[{target}]] (rendered as plain text)")
    if size > MAX_CONTENT_BYTES:
        raise SystemExit("content exceeds the Telegraph 64 KB limit; split the page")

    if args.dry_run:
        if args.out:
            args.out.write_text(
                f'<!doctype html><meta charset="utf-8"><title>{html.escape(title)}</title>'
                f"<h1>{html.escape(title)}</h1>{to_html(nodes)}",
                encoding="utf-8",
            )
            print(f"preview: {args.out}")
        return 0

    token = os.environ.get("TELEGRAPH_TOKEN")
    if not token:
        print("TELEGRAPH_TOKEN is not set; skipping Telegraph publish.")
        return 0

    common = {
        "access_token": token,
        "title": title,
        "content": content,
        "return_content": "false",
    }
    for key, env in (("author_name", "TELEGRAPH_AUTHOR_NAME"), ("author_url", "TELEGRAPH_AUTHOR_URL")):
        if os.environ.get(env):
            common[key] = os.environ[env]

    if args.create:
        page = api("createPage", common)
        print(f"created: {page['url']}")
        print(f"set TELEGRAPH_PATH={page['path']}")
        return 0

    path = os.environ.get("TELEGRAPH_PATH")
    if not path:
        raise SystemExit("TELEGRAPH_PATH is not set; run with --create first")
    page = api("editPage", {**common, "path": path})
    print(f"updated: {page['url']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
