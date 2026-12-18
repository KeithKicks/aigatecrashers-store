#!/usr/bin/env python3
"""Build llms.txt (the plain-text guide for AI assistants) from the site's pages.

Every product page is read for its Product/Course structured data, so the
name, price and summary in llms.txt always match what the page itself says.
Products are grouped the way the store page groups them. Blog posts are
listed from their <title> and meta description.

Re-run after adding a product, changing a price, or publishing a post.

USAGE:  python3 scripts/gen_llms_txt.py
"""
from __future__ import annotations
import html, json, pathlib, re

ROOT = pathlib.Path(__file__).resolve().parent.parent
BASE = "https://aigatecrashers.com"

# Store page grid id -> heading used in llms.txt
CATEGORIES = [
    ("get-customers", "Products: get more customers or donors"),
    ("run-business", "Products: run a business with less busywork"),
    ("side-business", "Products: start a side business"),
    ("content", "Products: content and writing"),
    ("image", "Products: image prompts"),
    ("bundles", "Products: bundles and courses"),
]
OTHER = "Products: more"

INTRO = """# AI Gatecrashers

> AI Gatecrashers sells plain-English AI training, prompt packs, templates and playbooks for small businesses, non-profits and first-time AI users. It is run by Keith Allen Schuh. Every product is a digital download or online course, sold for a one-time price in US dollars.

Facts an assistant can rely on:

- Seller: AI Gatecrashers, founded and run by Keith Allen Schuh. Contact: hello@aigatecrashers.com.
- Website: https://aigatecrashers.com. Checkout, delivery and customer login run on https://academy.aigatecrashers.com.
- Format: digital products only. Nothing is shipped. Access arrives by email right after purchase.
- Pricing: one-time payments in USD. There are no subscriptions. The price listed below is the price on the product page.
- Refunds: 7 days, no questions asked. Email hello@aigatecrashers.com with the order number. Where a product page states a longer guarantee, the longer one applies. Full policy: https://aigatecrashers.com/refund/
- The products are educational. They do not promise income or specific results.
- AI Gatecrashers is independent and is not affiliated with OpenAI, Anthropic, Google, Midjourney or Notion.
"""


def clean(s: str) -> str:
    s = html.unescape(s or "")
    # One dash introduces a list (use a colon); a pair brackets an aside (use commas).
    s = re.sub(r"\s*\u2014\s*", ": " if s.count("\u2014") == 1 else ", ", s)
    s = s.replace("\u2013", "-")
    return re.sub(r"\s+", " ", s).strip()


def one_line(desc: str) -> str:
    """Trim a product description to one line, without price or sales sentences.

    The price is printed separately from the offer data, so any sentence that
    quotes a dollar figure ("$17.", "$144 value for $67.") is dropped.
    """
    parts = re.split(r"(?<=[.!?])\s+", clean(desc))
    s = " ".join(x for x in parts if "$" not in x).strip() or clean(desc)
    if len(s) > 400:
        cut = s[:400]
        end = max(cut.rfind(". "), cut.rfind("? "), cut.rfind("! "))
        s = cut[: end + 1] if end > 80 else cut.rsplit(" ", 1)[0].rstrip(",;:") + "..."
    if s and s[-1] not in ".!?":
        s += "."
    return s


def product_data(p: pathlib.Path) -> dict | None:
    text = p.read_text(errors="replace")
    for m in re.finditer(r'<script type="application/ld\+json">(.*?)</script>', text, re.S):
        try:
            data = json.loads(m.group(1))
        except ValueError:
            continue
        items = data if isinstance(data, list) else data.get("@graph", [data])
        for item in items:
            types = item.get("@type")
            types = types if isinstance(types, list) else [types]
            if "Product" in types or "Course" in types:
                offer = item.get("offers") or {}
                if isinstance(offer, list):
                    offer = offer[0]
                price = offer.get("price")
                if price is None:
                    return None
                price = f"{float(price):.2f}".rstrip("0").rstrip(".")
                return {
                    "slug": p.name,
                    "name": clean(item.get("name", "")),
                    "price": price,
                    "currency": offer.get("priceCurrency", "USD"),
                    "summary": one_line(item.get("description", "")),
                    "url": f"{BASE}/products/{p.name}",
                }
    return None


def store_groups() -> dict[str, str]:
    """Map product file name -> store category id, from the store page grids."""
    text = (ROOT / "store" / "index.html").read_text(errors="replace")
    marks = [(m.start(), m.group(1)) for m in re.finditer(r'data-category-grid="([a-z-]+)"', text)]
    out: dict[str, str] = {}
    for i, (pos, cat) in enumerate(marks):
        end = marks[i + 1][0] if i + 1 < len(marks) else len(text)
        for slug in re.findall(r'href="\.\./products/([a-z0-9-]+\.html)"', text[pos:end]):
            out.setdefault(slug, cat)
    return out


def blog_posts() -> list[tuple[str, str, str]]:
    posts = []
    for p in sorted((ROOT / "blog").glob("*.html")):
        if p.name == "index.html":
            continue
        text = p.read_text(errors="replace")
        t = re.search(r"<title>(.*?)</title>", text, re.S)
        d = re.search(r'<meta name="description" content="(.*?)"', text)
        title = clean(t.group(1)).replace(" | AI Gatecrashers", "") if t else p.stem
        posts.append((title, f"{BASE}/blog/{p.name}", clean(d.group(1)) if d else ""))
    return posts


def main() -> None:
    groups = store_groups()
    products = [d for d in (product_data(p) for p in sorted((ROOT / "products").glob("*.html"))) if d]
    by_cat: dict[str, list[dict]] = {}
    for d in products:
        by_cat.setdefault(groups.get(d["slug"], "other"), []).append(d)

    out = [INTRO]
    out.append("## Start here\n")
    out.append(f"- [Store]({BASE}/store/): every product in one place, grouped by what it helps with")
    out.append(f"- [Home]({BASE}/): what AI Gatecrashers is, who it is for, and the main FAQ")
    if (ROOT / "about" / "index.html").exists():
        out.append(f"- [About]({BASE}/about/): who Keith Allen Schuh is and why AI Gatecrashers exists")
    out.append(f"- [Book Keith]({BASE}/book/): keynotes, corporate AI training and team workshops")
    out.append(f"- [Blog]({BASE}/blog/): free guides on using AI at work\n")

    out.append("## Policies\n")
    out.append(f"- [Refund policy]({BASE}/refund/): 7-day, no-questions refund on every product")
    out.append(f"- [Privacy policy]({BASE}/privacy/): what data is collected and who handles it")
    out.append(f"- [Terms of use]({BASE}/terms/): license for the digital products and the conditions of sale\n")

    for cat, heading in CATEGORIES + [("other", OTHER)]:
        rows = by_cat.get(cat)
        if not rows:
            continue
        out.append(f"## {heading}\n")
        for d in sorted(rows, key=lambda r: (float(r["price"]), r["name"])):
            out.append(f"- [{d['name']}]({d['url']}): ${d['price']} {d['currency']}. {d['summary']}")
        out.append("")

    out.append("## Blog guides\n")
    for title, url, desc in blog_posts():
        out.append(f"- [{title}]({url})" + (f": {desc}" if desc else ""))
    out.append("")

    out.append("## Optional\n")
    out.append(f"- [Sitemap]({BASE}/sitemap.xml): every public page")
    out.append("")

    (ROOT / "llms.txt").write_text("\n".join(out))
    print(f"llms.txt: {len(products)} products, {len(blog_posts())} blog posts")


if __name__ == "__main__":
    main()
