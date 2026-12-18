#!/usr/bin/env python3
"""Add a plain-language "What is ...?" answer to the top of every product page
complete the Product structured data (image, sku, url), and rebuild the FAQ
structured data from the FAQ shown on the page.

The answer sits above "What's inside" so a person or an AI assistant gets what
the product is, who it is for, the price and the guarantee in one short block.
Price and guarantee are read from the page itself so they cannot drift.

Safe to re-run: the answer block is replaced between its sentinels.

USAGE:  python3 scripts/add_product_answers.py
"""
from __future__ import annotations
import html
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
BASE = "https://aigatecrashers.com"
START, END = "<!-- ANSWER:START -->", "<!-- ANSWER:END -->"

# slug -> one or two plain sentences: what it is and who it is for.
ANSWERS = {
    "1-page-funnel-copy-generator": "The 1-Page Funnel Copy Generator is a single ChatGPT prompt that writes the copy for a one-page sales funnel: the intro, bullet points, value justification, urgency and guarantee. You give it your product details and it drafts the page. It is for course creators, solopreneurs and funnel builders.",
    "228-phrases-that-sell": "228 Phrases That Sell is a list of 228 attention-grabbing phrases you can copy into headlines, ads, emails and social posts. It is for copywriters, marketers, online sellers and content creators.",
    "300-ways-make-money-chatgpt": "300+ Ways To Make Money With ChatGPT is a PDF eBook of more than 300 ways to earn with ChatGPT, covering freelancing, content creation, e-commerce, consulting and more. It is for side hustlers, freelancers and people starting a first business.",
    "7-figure-ai-roadmap": "The 7-Figure AI Business Roadmap is a 10-module course on building and selling digital products with AI. It walks you from nothing to a first sale in 30 days, without an existing audience and with a starting budget of $50 or less. It is for first-time entrepreneurs, professionals adding an income stream and sellers who want to grow.",
    "75-hard-notion-tracker": "The 75 Hard Notion Tracker is a Notion template for the 75 Hard challenge. It has daily habit tracking, a workout log, a meal planner, book notes, before and after photos and a progress dashboard. It is for anyone doing 75 Hard who already uses Notion or wants to.",
    "ai-for-coaches-and-therapists": "AI for Coaches &amp; Therapists is an AI prompt kit for running a coaching or therapy practice. It covers intake forms, session notes, newsletters and marketing copy written with liability-safe language. It is for life and career coaches, executive coaches and therapists in private practice.",
    "ai-for-etsy-shopify-shops": "AI for Etsy &amp; Shopify Shop Owners is an AI prompt kit for small online shops. It covers product listings, tags, ad copy and customer-service replies. It is for Etsy sellers, solo Shopify operators and print-on-demand sellers.",
    "ai-for-local-service-businesses": "AI for Local Service Businesses is an AI prompt kit for the trades. It covers quotes, review replies, Google Business posts and follow-up emails. It is for plumbers, electricians, contractors, cleaners and other local service owners.",
    "ai-marketing-os": "The AI Marketing OS is a marketing system built in Notion. It includes a Notion database, 10 linked SOPs, prompt workflows and a 20-minute setup walkthrough. It is for solo marketers, agency owners and founders who do their own marketing.",
    "ai-mega-collection": "The AI Mega Collection is a bundle of 16 AI Gatecrashers products in one purchase: more than 11,000 prompts, 20 course modules and 500+ templates and resources. It is for people who want the whole catalog instead of buying packs one at a time.",
    "ai-megaprompt-vault": "The AI Business Megaprompt Vault is a set of 10 megaprompt bundles containing 50 expert personas for ChatGPT. The personas cover e-commerce, copywriting, sales funnels, product launches, SEO, social media, affiliate marketing and more. It is for business owners, marketers and experienced ChatGPT users.",
    "ai-side-hustle-starter-kit": "The AI Side Hustle Starter Kit is a set of resources for picking and starting a side business with AI. It includes 101 business ideas, 487 niche markets, a ChatGPT guide and a 7-day action plan. It is for career changers, students and anyone who has been meaning to start.",
    "ai-starter-pack": "The AI Starter Pack for Small Business is a beginner kit for people who have never used AI at work. It includes 50 copy-paste prompts, a 1-page quick-start and a 7-day plan, and it works with the free versions of ChatGPT, Claude and Gemini. It is for small business owners, non-profit staff and first-time AI users.",
    "ai-tool-directory": "The AI Tool Directory is a searchable Notion database of more than 1,500 AI tools sorted by category, including writing, design, coding and marketing. It is for business owners, developers, creators and anyone trying to find the right AI tool for a task.",
    "chatgpt-academy": "The ChatGPT Academy is a beginner course that teaches you to use ChatGPT with confidence. It has 15 lessons in two stages, 2 certification badges and 3 AI tools, with lifetime access. It is for people who are new to AI or feel behind.",
    "chatgpt-accelerator-challenge": "The ChatGPT Accelerator Challenge is a 10-day program with one challenge per day. Each challenge is a real project, so you finish as a capable ChatGPT user with work to show for it. It is for beginners, working professionals, educators and trainers.",
    "chatgpt-prompts-act-as": "150+ Act As Role-Play Prompts is a pack of more than 150 prompts that tell ChatGPT to respond as a specific expert, such as a CEO, consultant, coach, developer or designer. It is for regular ChatGPT users, entrepreneurs and students.",
    "chatgpt-prompts-b2b-sales": "500 ChatGPT Prompts for B2B Sales is a pack of 500 copy-paste prompts for account-based selling, LinkedIn prospecting, cold outreach, pipeline management and closing deals. It is for sales development reps, account executives and sales leaders.",
    "chatgpt-prompts-business": "500 ChatGPT Prompts for Business &amp; Strategy is a pack of 500 copy-paste prompts for business strategy, operations, market research and sales. It is for startup founders, marketing managers and freelancers.",
    "chatgpt-prompts-creators": "500 ChatGPT Prompts for Creators &amp; Writers is a pack of 500 copy-paste prompts for creative writing, YouTube, podcasting, graphic design and blogging. It is for writers, YouTubers, podcasters and designers.",
    "chatgpt-prompts-crypto": "500 ChatGPT Prompts for Crypto &amp; DeFi is a pack of 500 copy-paste prompts for researching protocols, yield strategies, trading analysis, portfolio management and security. It is for crypto investors, traders and DeFi users. The prompts help with research and are not financial advice.",
    "chatgpt-prompts-ecommerce": "500 ChatGPT Prompts for E-Commerce is a pack of 500 copy-paste prompts for store setup, product listings, traffic, customer retention and scaling. It is for online store owners, Amazon and Etsy sellers, dropshippers and direct-to-consumer brands.",
    "chatgpt-prompts-email-marketing": "500 ChatGPT Prompts for Email Marketing is a pack of 500 copy-paste prompts for list building, email copywriting, automation, segmentation and revenue. It is for email marketers, online business owners and agency staff.",
    "chatgpt-prompts-marketing": "500 ChatGPT Prompts for Marketing &amp; Growth is a pack of 500 copy-paste prompts for SEO, social media, email marketing, content creation and copywriting. It is for solo marketers, agency owners and content creators.",
    "chatgpt-prompts-productivity": "500 ChatGPT Prompts for Productivity &amp; Career is a pack of 500 copy-paste prompts for time management, goal setting, resume building, interview prep and career growth. It is for busy professionals, job seekers and managers.",
    "chatgpt-prompts-saas-tech": "500 ChatGPT Prompts for SaaS &amp; Tech is a pack of 500 copy-paste prompts for product development, growth, pricing, onboarding, retention and technical operations. It is for SaaS founders, product managers and growth marketers.",
    "chatgpt-prompts-sales-funnels": "500 ChatGPT Prompts for Sales &amp; Funnels is a pack of 500 copy-paste prompts for funnel planning, landing pages, sales copy, upsells and conversion optimization. It is for funnel builders, course creators and agency owners.",
    "chatgpt-prompts-seo": "500 ChatGPT Prompts for SEO &amp; Google Rankings is a pack of 500 copy-paste prompts for keyword research, on-page optimization, link building, technical SEO, local SEO and content strategy. It is for SEO professionals, content marketers and business owners.",
    "chatgpt-prompts-side-hustles": "500 ChatGPT Prompts for Side Hustles &amp; E-Commerce is a pack of 500 copy-paste prompts for validating business ideas, writing product listings and launching an online business. It is for side hustlers and new online sellers.",
    "chatgpt-prompts-social-media": "500 ChatGPT Prompts for Social Media is a pack of 500 copy-paste prompts for content strategy, short-form video, community building, paid ads and growth. It is for content creators, social media managers and brand owners.",
    "chatgpt-secrets-bundle": "ChatGPT Secrets is a bundle of 18 reports drawn from 18 months of ChatGPT research. The reports cover advanced prompt writing, business automation, content workflows and more. It is for experienced ChatGPT users, business owners and teams deciding how to use ChatGPT.",
    "content-repurposing-machine": "The Content Repurposing Machine is a prompt chain and workflow that turns one blog post or video into 12 social posts, 3 emails, a newsletter and more in a single session. It comes with 2 worked examples. It is for writers, podcasters, YouTubers and founders building a personal brand.",
    "copywriting-command-center": "The Copywriting Command Center is a library of 1,051 copywriting prompts in 6 categories (headlines, calls to action, storytelling, frameworks, sales pages and optimization) plus a 4.5-hour video course on copywriting with ChatGPT. It is for freelance copywriters, agency owners, course creators and marketers.",
    "freelancer-ai-client-kit": "The Freelancer's AI Client Kit is a bundle of business prompts, copywriting prompts and the 228 Phrases That Sell list, put together for freelancers who use AI to win clients and deliver work faster. It is for freelance writers, designers, marketers and consultants.",
    "grant-writing-with-ai": "Grant Writing with AI is a set of 80 prompts and 3 fillable templates for drafting grant applications. It covers letters of inquiry, case statements, budget narratives and impact reports. It is for executive directors, development staff and volunteer grant writers at non-profits with 1 to 10 people.",
    "instagram-automation-workshop": "The Instagram Automation Workshop is a 45-minute video workshop with templates and a blueprint. It teaches a copy-and-paste AI method for planning and scheduling a year of Instagram posts. It is for business owners and creators who want to post consistently without spending hours each week.",
    "marketing-sops-pack": "55 Digital Marketing SOPs is a pack of 55 ready-to-use standard operating procedures for social media, content, email, SEO, paid ads and general marketing operations. It is for marketing managers, agency owners and solo marketers who want repeatable processes.",
    "midjourney-prompts-cyberpunk": "200 Midjourney Prompts: Cyberpunk &amp; Digital Art is a pack of 200 tested Midjourney prompts for cyberpunk scenes, neon art, digital art, street art and abstract compositions. Each prompt includes lighting, mood and style parameters. It is for digital artists, designers and content creators.",
    "midjourney-prompts-fantasy": "200 Midjourney Prompts: Fantasy &amp; Sci-Fi Edition is a pack of 200 tested Midjourney prompts for fantasy worlds, sci-fi landscapes, characters, steampunk and medieval art. Each prompt includes recommended --ar, --stylize and --v parameters. It is for digital artists, game developers and content creators.",
    "midjourney-prompts-photography": "200 Midjourney Prompts: Photography &amp; Realism is a pack of 200 tested Midjourney prompts for photorealistic landscapes, portraits, action shots, macro shots and nature. Each prompt includes camera settings, lens types and lighting. It is for photographers, designers and content creators.",
    "mini-course-blueprint": "The Mini Course Blueprint is a step-by-step system for creating and launching a small paid course or eBook in a weekend. It includes title formulas, a 1-page sales copy template and a launch checklist. It is for coaches, consultants and creators who want to sell what they know.",
    "no-code-empire-prompts": "The No-Code Empire Prompt Pack is a set of 978 prompts in 6 categories: applications, websites, scaling, automation, databases and Notion. The prompts help you build and automate without writing code. It is for non-technical founders, solopreneurs and Notion users.",
    "nonprofit-ai-playbook": "AI for Mission-Led Orgs: The Full Playbook is an AI bundle for non-profits with 1 to 10 staff. It combines grant writing, donor communications and board reporting materials with a 30-day team rollout plan. It is for executive directors, operations managers and board members.",
    "nonprofit-communications-pack": "The Non-Profit Communications Pack is a set of more than 60 templates for donor thank-yous, volunteer recruitment, newsletters and board reports. It is for development staff, volunteer coordinators and executive directors at non-profits with 1 to 10 people.",
    "solo-marketers-toolkit": "The Solo Marketer's Toolkit is a bundle of more than 1,500 prompts for marketing, social media and email. It is for one-person marketing teams, founders who do their own marketing and freelance marketers.",
    "stop-guessing-prompt-builder": "The Stop Guessing Prompt Builder is one master prompt that writes prompts for you. You describe what you want and it returns a working prompt. It works with ChatGPT, Claude and Gemini, and it is for anyone who is unsure what to type into an AI chat.",
    "ultra-ai-builder-kit": "The Ultra AI Business Starter Kit is a bundle of The 7-Figure AI Business Roadmap course and a Digital Product Kit with more than 500 resources for putting it into practice. You work through it on your own, at your own pace. It is for entrepreneurs, teams and agencies who want the strategy and the tools together.",
    "viral-content-toolkit": "The Viral Content Toolkit is a content system with 31 post prompts, 16 hook frameworks and a prompt for adapting each post to several platforms. It is built to plan a month of social content in one sitting. It is for content creators, social media managers, entrepreneurs and coaches.",
}


def text_of(fragment: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", fragment))).strip()


def page_facts(t: str) -> tuple[str, str, str]:
    """(display name, price like '9', guarantee days) read from the page."""
    name = text_of(re.search(r"<h1[^>]*>(.*?)</h1>", t, re.S).group(1))
    m = re.search(r'class="(?:purchase-price-main|price-tag)">\$([\d,.]+)', t)
    price = m.group(1)
    g = re.search(r'class="purchase-guarantee">.*?(\d+)-[Dd]ay', t, re.S).group(1)
    return name, price, g


def answer_block(slug: str, t: str, indent: str, styled: bool) -> str:
    name, price, days = page_facts(t)
    body = (f"{ANSWERS[slug]} It costs ${price} as a one-time payment, you get access "
            f"right after checkout, and it comes with a {days}-day money-back guarantee.")
    cls = "content-section quick-answer" if styled else "quick-answer"
    return (f"{START}\n{indent}<section class=\"{cls}\">\n"
            f"{indent}  <h2>What is {html.escape(name, quote=False)}?</h2>\n"
            f"{indent}  <p>{body}</p>\n"
            f"{indent}</section>\n{indent}{END}")


def fix_product_ld(slug: str, t: str) -> str:
    """Add image, sku and url to the Product (or Course) JSON-LD block."""
    def repl(m: re.Match) -> str:
        try:
            d = json.loads(m.group(2))
        except ValueError:
            return m.group(0)
        types = d.get("@type")
        types = types if isinstance(types, list) else [types]
        if not ({"Product", "Course"} & set(types)):
            return m.group(0)
        if "Product" not in types:           # course pages are products too
            d["@type"] = ["Product"] + types
        out = {}
        for k, v in d.items():               # keep order; add after description
            out[k] = v
            if k == "description":
                out["image"] = f"{BASE}/assets/og/{slug}.png"
                out["sku"] = slug
                out["url"] = f"{BASE}/products/{slug}.html"
        out.setdefault("brand", {"@type": "Brand", "name": "AI Gatecrashers"})
        if isinstance(out.get("offers"), dict):
            out["offers"].setdefault("url", out["url"])
        return m.group(1) + "\n" + json.dumps(out, indent=2) + "\n  " + m.group(3)
    return re.sub(r'(<script type="application/ld\+json">)(.*?)(</script>)', repl, t, flags=re.S)


def sync_faq_ld(t: str) -> str:
    """Rebuild the FAQPage JSON-LD from the FAQ a visitor can read on the page,
    so the structured data always says exactly what the page says."""
    pairs = re.findall(r"<details[^>]*>\s*<summary[^>]*>(.*?)</summary>(.*?)</details>", t, re.S)
    if not pairs:
        return t
    faq = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": text_of(q),
         "acceptedAnswer": {"@type": "Answer", "text": text_of(a)}} for q, a in pairs]}

    def repl(m: re.Match) -> str:
        try:
            if json.loads(m.group(2)).get("@type") != "FAQPage":
                return m.group(0)
        except ValueError:
            return m.group(0)
        return m.group(1) + "\n" + json.dumps(faq, indent=2) + "\n  " + m.group(3)
    return re.sub(r'(<script type="application/ld\+json">)(.*?)(</script>)', repl, t, flags=re.S)


def main() -> int:
    pages = sorted((ROOT / "products").glob("*.html"))
    missing = [p.stem for p in pages if p.stem not in ANSWERS]
    if missing:
        print("No answer written for:", ", ".join(missing))
        return 1
    for p in pages:
        slug, t = p.stem, p.read_text()
        if not (ROOT / "assets" / "og" / f"{slug}.png").exists():
            print(f"{slug}: no social image, skipped")
            continue
        t = re.sub(rf"[ \t]*{re.escape(START)}.*?{re.escape(END)}\n\n?", "", t, flags=re.S)
        new_tpl = '<div class="product-content">\n'
        old_tpl = "          <!-- What's Inside -->"
        if new_tpl in t:
            ind = "        "
            t = t.replace(new_tpl, new_tpl + "\n" + ind + answer_block(slug, t, ind, True) + "\n", 1)
        elif '<div class="product-main-content">' in t and old_tpl in t:
            ind = "          "
            t = t.replace(old_tpl, ind + answer_block(slug, t, ind, False) + "\n\n" + old_tpl, 1)
        else:
            print(f"{slug}: layout not recognised, skipped")
            continue
        p.write_text(sync_faq_ld(fix_product_ld(slug, t)))
    print(f"Updated {len(pages)} product pages")
    return 0


if __name__ == "__main__":
    sys.exit(main())
