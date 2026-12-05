from __future__ import annotations
import asyncio
import re
from urllib.parse import urljoin
import requests
from apify import Actor
from bs4 import BeautifulSoup

TECH_SIGNATURES = {
    "Shopify": "cdn.shopify.com",
    "WordPress": "wp-content",
    "Webflow": "webflow.com",
    "Next.js": "_next/static",
    "Stripe": "js.stripe.com",
    "HubSpot": "hs-scripts.com",
    "Intercom": "widget.intercom.io",
    "Google Tag Manager": "googletagmanager.com",
    "Meta Pixel": "connect.facebook.net",
    "Cloudflare": "cloudflare",
}


async def main() -> None:
    async with Actor:
        inp = await Actor.get_input() or {}
        urls = inp.get("startUrls") or ["https://edgeandpower-alt.github.io/smart-calc-hub/"]
        headers = {"User-Agent": "SmartCalcB2BEnricherBot/1.0"}

        for item in urls:
            url = item["url"] if isinstance(item, dict) else str(item)
            try:
                r = requests.get(url, headers=headers, timeout=15)
                html_raw = r.text
                soup = BeautifulSoup(html_raw, "html.parser")
                title = (soup.title.string or "").strip() if soup.title else ""

                emails = sorted(set(re.findall(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", html_raw)))
                emails = [e for e in emails if not e.lower().endswith((".png", ".jpg", ".jpeg", ".webp", ".svg", ".gif"))]

                socials = []
                contact_pages = []
                for a in soup.find_all("a", href=True):
                    full = urljoin(url, a["href"])
                    low = full.lower()
                    if any(s in low for s in ("linkedin.com/", "twitter.com/", "x.com/", "instagram.com/", "youtube.com/", "github.com/")):
                        socials.append(full)
                    if any(k in low for k in ("/contact", "/about", "/pricing", "/careers", "/jobs")):
                        contact_pages.append(full)

                tech_found = [name for name, sig in TECH_SIGNATURES.items() if sig.lower() in html_raw.lower()]

                await Actor.push_data({
                    "domain_url": url,
                    "company_title": title,
                    "http_status": r.status_code,
                    "public_emails": emails[:15],
                    "social_profiles": sorted(set(socials))[:15],
                    "detected_tech_stack": tech_found,
                    "key_company_pages": sorted(set(contact_pages))[:10],
                    "lead_readiness_score": min(100, 30 + len(emails) * 20 + len(socials) * 10 + len(tech_found) * 10),
                })
            except Exception as exc:
                await Actor.push_data({"domain_url": url, "error": str(exc)})


if __name__ == "__main__":
    asyncio.run(main())
