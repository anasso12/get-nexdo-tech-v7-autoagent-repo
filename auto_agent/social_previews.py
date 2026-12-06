"""Build crawler-ready NEXDO share cards for the final static deployment."""
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile
from functools import lru_cache
from pathlib import Path
from urllib.parse import quote, unquote, urljoin, urlsplit

from bs4 import BeautifulSoup
from incremental_cache import CACHE_DIR, StageCache, script_version, text_sha256

BASE = "https://nexdo.tech"
SIZE = (1200, 630)
SCREENS = Path(__file__).with_name("share_screens")
OUTPUT = "assets/social-previews"
COLORS = {
    "mobile": "#67cafa", "games": "#e998d4", "ai-tools": "#a6a1ff",
    "mcp": "#75e2cf", "tv-apps": "#e4a8fc", "wordpress-plugins": "#79b8ff",
    "browser-extensions": "#a2d895", "blog": "#e9b97f", "apps": "#eccc75",
}
FONTS = Path("/usr/share/fonts/truetype/dejavu")


@lru_cache(maxsize=64)
def font(size, bold=False):
    name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    return ImageFont.truetype(str(FONTS / name) if (FONTS / name).exists() else name, size)


def local_artwork(site, page, route, screenshot_key):
    screenshot = SCREENS / (screenshot_key + ".jpg")
    if screenshot.is_file():
        return screenshot
    selectors = (".blog-art-dark[src]", ".detail-artwork img[src]", "main img[fetchpriority=high][src]",
                 "main img[loading=eager][src]")
    urls = [image.get("src") for selector in selectors for image in page.select(selector, limit=4)]
    for url in urls:
        parsed = urlsplit(urljoin(BASE + route, url))
        if parsed.netloc != urlsplit(BASE).netloc or parsed.path.startswith("/" + OUTPUT + "/"):
            continue
        file = (site / unquote(parsed.path).lstrip("/")).resolve()
        if file.is_relative_to(site) and file.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp") and file.is_file():
            return file
    return None


def clean(text):
    return " ".join(text.split())


def wrapped(draw, value, width, max_lines, initial, minimum, bold=False):
    for size in range(initial, minimum - 1, -3):
        style = font(size, bold)
        lines = [""]
        for word in value.split():
            candidate = (lines[-1] + " " + word).strip()
            if lines[-1] and draw.textlength(candidate, font=style) > width:
                lines.append(word)
            else:
                lines[-1] = candidate
        if len(lines) <= max_lines and all(draw.textlength(line, font=style) <= width for line in lines):
            return lines, style, size
    lines = lines[:max_lines]
    for i, line in enumerate(lines):
        suffix = "…" if i == max_lines - 1 else ""
        while line and draw.textlength(line + suffix, font=style) > width:
            line = line[:-1].rstrip()
            suffix = "…"
        lines[i] = line + suffix
    return lines, style, size


def paint(destination, title, description, artwork, section, route, rtl):
    color = COLORS.get(section, "#efc16e")
    image = Image.new("RGB", SIZE, "#11141d")
    draw = ImageDraw.Draw(image)
    for inset in range(22):
        x = 1198 - inset * 19
        shade = 32 - inset // 2
        draw.rectangle((x, 0, 1199, 629), fill=(shade, shade + 2, shade + 12))
    draw.rounded_rectangle((26, 26, 1173, 605), radius=28, outline="#3d4350", width=2)
    draw.rounded_rectangle((66, 78, 110, 122), radius=11, fill="#efc16e")
    draw.text((88, 100), "N", font=font(28, True), fill="#10131d", anchor="mm")
    draw.text((126, 100), "NEXDO", font=font(29, True), fill="#f3f5f9", anchor="lm")
    art = None
    if artwork:
        try:
            with Image.open(artwork) as source:
                art = ImageOps.contain(source.convert("RGB"), (474, 326))
        except (OSError, ValueError):
            pass
    if art:
        draw.rounded_rectangle((624, 153, 1133, 508), radius=24, fill="#232735", outline="#454d60", width=2)
        draw.line((648, 185, 1109, 185), fill="#454d60")
        for x in (651, 666, 681):
            draw.ellipse((x, 169, x + 6, 175), fill=color)
        image.paste(art, (879 - art.width // 2, 349 - art.height // 2))
    else:
        for index in range(7):
            offset = index * 27
            draw.rounded_rectangle((851 + offset, 149 + offset, 1108 - offset // 3, 514 - offset // 3),
                                   radius=22, outline=("#333b50", "#465168")[index % 2], width=2)
        draw.arc((870, 172, 1111, 455), 24, 286, fill=color, width=3)
    left, right = (66, 584) if art else (66, 807)
    draw.rounded_rectangle((66, 156, 155, 162), radius=3, fill=color)
    anchor = "ra" if rtl else "la"
    text_x = right if rtl else left
    lines, style, size = wrapped(draw, title, right - left, 3, 64, 37, True)
    y = 188
    for line in lines:
        draw.text((text_x, y), line, font=style, fill="#f7f8fa", anchor=anchor)
        y += size + 9
    lines, style, size = wrapped(draw, description, right - left, 2, 29, 23)
    for line in lines:
        draw.text((text_x, y + 18), line, font=style, fill="#c4ccdb", anchor=anchor)
        y += size + 8
    label = "nexdo.tech" if section == "home" else "nexdo.tech   /   " + section.replace("-", " ")
    draw.text((66, 562), label, font=font(22, True), fill=color, anchor="lm")
    image.save(destination, "JPEG", quality=83, optimize=True, progressive=False)


def route_for(relative):
    if relative.name == "index.html":
        path = relative.parent.as_posix()
        return "/" if path == "." else "/" + path + "/"
    return "/" + relative.as_posix().removesuffix(".html")


def set_meta(page, key, value):
    attribute = "name" if key.startswith("twitter:") else "property"
    for tag in page.head.find_all("meta", attrs={attribute: key}):
        tag.decompose()
    page.head.append(page.new_tag("meta", attrs={attribute: key, "content": value}))


def prepare(site):
    global Image, ImageDraw, ImageFont, ImageOps
    from PIL import Image, ImageDraw, ImageFont, ImageOps

    site = site.resolve()
    output = site / OUTPUT
    output.mkdir(parents=True, exist_ok=True)
    cache_images = CACHE_DIR / "social-previews"
    if cache_images.is_dir():
        for cached_jpg in cache_images.glob("*.jpg"):
            dest_jpg = output / cached_jpg.name
            if not dest_jpg.exists():
                shutil.copy2(cached_jpg, dest_jpg)
    cache = StageCache("social_previews", script_version(Path(__file__), os.getenv("NEXDO_COMPACT_SOCIAL_PREVIEWS", "")))
    html_files = sorted(site.rglob("*.html"))
    compact_mode = os.getenv("NEXDO_COMPACT_SOCIAL_PREVIEWS", "").strip().lower() in ("1", "true", "yes") or (len(html_files) * 2 >= 14000)
    if compact_mode:
        print("SOCIAL PREVIEWS COMPACT MODE: sharing section cards for detail pages to stay under 20k static assets", flush=True)
    valid_keys = set()
    generated = set()
    captures = 0
    for file in html_files:
        relative = file.relative_to(site)
        if relative.parts[0] in ("assets", "404.html"):
            continue
        rel = relative.as_posix()
        valid_keys.add(rel)
        original = file.read_text(encoding="utf-8")
        in_digest = text_sha256(original)
        hit, cached = cache.match(rel, in_digest)
        if hit and isinstance(cached, dict):
            fn = cached.get("fn")
            if fn and (output / fn).is_file() and cached.get("url", "") in original:
                generated.add(fn)
                captures += int(cached.get("cap", 0))
                continue
        page = BeautifulSoup(original, "html.parser")
        if not page.head or not page.title or page.head.find("meta", attrs={"http-equiv": re.compile("^refresh$", re.I)}):
            cache.update(rel, in_digest, {})
            continue
        route = route_for(relative)
        parts = [part for part in route.strip("/").removesuffix(".html").split("/") if part]
        lang = parts.pop(0) if parts and parts[0] in ("ar", "fr") else "en"
        section = parts[0] if parts else "home"
        heading = page.find("h1")
        title = clean(heading.get_text(" ", strip=True) if heading else page.title.get_text(" ", strip=True))
        title = title or clean(page.title.get_text())
        if not title:
            cache.update(rel, in_digest, {})
            continue
        description_meta = page.head.find("meta", attrs={"name": "description"})
        description = clean(description_meta.get("content", "") if description_meta else "")
        key = "-".join(parts) or "home"
        screenshot_key = key if lang == "en" else lang + "-" + key
        custom = site / "assets" / "share" / "nexdo-ai-tools-share.jpg"
        # Override only category landing pages, never individual tool pages.
        # Keep all pixels and the native aspect ratio of the approved artwork.
        filename = ""
        cap_flag = 0
        if parts == ["ai-tools"] and custom.is_file():
            with Image.open(custom) as approved:
                if approved.format != "JPEG":
                    raise RuntimeError("AI Tools share override must be a JPEG")
                image_width, image_height = approved.size
                approved.verify()
            if image_width < 600 or image_height < 315:
                raise RuntimeError("AI Tools share override is too small")
            version = hashlib.sha256(custom.read_bytes()).hexdigest()[:12]
            image_url = BASE + "/assets/share/nexdo-ai-tools-share.jpg?v=" + version
            print("SOCIAL PREVIEW OVERRIDE", route, image_width, image_height)
        else:
            image_width, image_height = SIZE
            artwork = local_artwork(site, page, route, screenshot_key)
            has_capture = bool(artwork and artwork.parent == SCREENS)
            cap_flag = int(has_capture)
            captures += cap_flag
            art_digest = hashlib.sha256(artwork.read_bytes()).hexdigest() if artwork else ""
            is_detail = "/apps/" in route
            if compact_mode and is_detail and not has_capture:
                card_title = f"NEXDO {section.replace('-', ' ').title()}"
                card_desc = f"Explore verified {section.replace('-', ' ')} downloads and official publisher links on NEXDO."
                fingerprint = "\0".join((lang, section, "compact-v1"))
                filename = hashlib.sha256(fingerprint.encode()).hexdigest()[:24] + ".jpg"
                generated.add(filename)
                destination = output / filename
                if not destination.is_file():
                    paint(destination, card_title, card_desc, None, section, f"/{section}/", lang == "ar")
            else:
                fingerprint = "\0".join((route, title, description, section, lang, art_digest, "v1"))
                filename = hashlib.sha256(fingerprint.encode()).hexdigest()[:24] + ".jpg"
                generated.add(filename)
                destination = output / filename
                if not destination.is_file():
                    paint(destination, title, description, artwork, section, route, lang == "ar")
            image_url = BASE + "/" + OUTPUT + "/" + filename
        for tag in page.head.find_all("meta", property=re.compile(r"^og:image(?::|$)")):
            tag.decompose()
        for name, value in {
            "og:url": BASE + quote(route), "og:image": image_url, "og:image:type": "image/jpeg",
            "og:image:width": str(image_width), "og:image:height": str(image_height), "og:image:alt": title,
            "twitter:card": "summary_large_image", "twitter:image": image_url, "twitter:image:alt": title,
        }.items():
            set_meta(page, name, value)
        if not page.head.find("meta", property="og:title"):
            set_meta(page, "og:title", clean(page.title.get_text()))
        if description and not page.head.find("meta", property="og:description"):
            set_meta(page, "og:description", description)
        updated = str(page)
        if updated != original:
            file.write_text(updated, encoding="utf-8")
            out_digest = text_sha256(updated)
        else:
            out_digest = in_digest
        if filename:
            cache.update(rel, out_digest, {"fn": filename, "url": image_url, "cap": cap_flag})
    cache.prune(valid_keys)
    cache.save()
    if not generated:
        raise RuntimeError("No public HTML pages found for the share preview build")
    for stale in output.glob("*.jpg"):
        if stale.name not in generated:
            stale.unlink()
    cache_images.mkdir(parents=True, exist_ok=True)
    for fn in generated:
        src_jpg = output / fn
        dst_jpg = cache_images / fn
        if src_jpg.is_file() and not dst_jpg.exists():
            shutil.copy2(src_jpg, dst_jpg)
    for stale in cache_images.glob("*.jpg"):
        if stale.name not in generated:
            stale.unlink()
    print(f"SOCIAL PREVIEWS: {len(generated)} dedicated JPEG cards ({captures} using page captures)")


def run(site):
    try:
        import PIL
    except ModuleNotFoundError:
        # Existing publishing workflows invoke the same final staging step.
        # Keep their Python environments independent of the image build dependency.
        with tempfile.TemporaryDirectory(prefix="nexdo-share-") as deps:
            subprocess.run([sys.executable, "-m", "pip", "install", "--quiet", "--disable-pip-version-check",
                            "--target", deps, "Pillow==12.2.0"], check=True)
            sys.path.insert(0, deps)
            prepare(site)
    else:
        prepare(site)
