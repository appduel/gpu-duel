#!/usr/bin/env python3
"""Refresh only direct product offers with exact model/VRAM, price and currency evidence.
Unverified offers keep their previous amount and checkedAt. No FX conversion is performed.
"""
from __future__ import annotations

import concurrent.futures
import html
import ipaddress
import json
import re
import time
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
FEED_PATH = ROOT / "prices.json"
AUDIT_PATH = ROOT / "price-audit.json"
BANNED_STORES = re.compile(r"softline|ace\s*advance", re.I)
COUNTRY_CURRENCIES = {"PE": "PEN", "MX": "MXN", "AR": "ARS", "BR": "BRL", "CL": "CLP"}
MAX_BYTES = 3_000_000
TIMEOUT = 18


class ProductHTML(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.meta = {}
        self.jsonld = []
        self.title_parts = []
        self.in_title = False
        self.in_jsonld = False
        self.script_parts = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "meta":
            key = attrs.get("property") or attrs.get("name") or attrs.get("itemprop")
            if key and attrs.get("content"):
                self.meta[key.strip().lower()] = attrs["content"].strip()
        elif tag == "title":
            self.in_title = True
        elif tag == "script" and "ld+json" in attrs.get("type", "").lower():
            self.in_jsonld = True
            self.script_parts = []

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False
        elif tag == "script" and self.in_jsonld:
            self.jsonld.append("".join(self.script_parts))
            self.in_jsonld = False
            self.script_parts = []

    def handle_data(self, data):
        if self.in_title:
            self.title_parts.append(data)
        if self.in_jsonld:
            self.script_parts.append(data)


def normalize(value: str) -> str:
    value = html.unescape(value).lower()
    value = re.sub(r"(?<=\d)(?=gb\b)", " ", value)
    value = value.replace("geforce", " ").replace("radeon", " ")
    value = re.sub(r"[^a-z0-9]+", " ", value)
    return re.sub(r"\s+", " ", value).strip()


def expected_model(gpu_id: str) -> str:
    value = gpu_id.lower()
    value = re.sub(r"^geforce-", "", value)
    value = re.sub(r"^rx-(\d{4})(xtx|xt|gre)(?=-|$)", r"rx-\1-\2", value)
    value = re.sub(r"-(?:\d+)-?gb$", "", value)
    value = re.sub(r"-(\d+)gb$", "", value)
    return normalize(value.replace("-", " "))


def expected_vram(gpu_id: str, offer: dict) -> int | None:
    match = re.search(r"(?:^|[- ])(\d{1,2})-?gb(?:$|[- ])", gpu_id.lower())
    if match:
        return int(match.group(1))
    source = f"{offer.get('product', '')} {offer.get('url', '')}"
    match = re.search(r"(?<!\d)(8|10|12|16|20|24|32)\s*(?:gb|g\b)", source.lower())
    return int(match.group(1)) if match else None


def variant_matches(gpu_id: str, offer: dict, title: str, url: str) -> bool:
    actual = normalize(f"{title} {urlparse(url).path}")
    model = expected_model(gpu_id)
    if not model or model not in actual:
        return False
    vram = expected_vram(gpu_id, offer)
    if vram is not None and not re.search(rf"(?<!\d){vram}\s*(?:gb|g\b)", actual):
        return False
    return True


def walk(value):
    if isinstance(value, dict):
        yield value
        for child in value.values():
            yield from walk(child)
    elif isinstance(value, list):
        for child in value:
            yield from walk(child)


def parse_price(value):
    if isinstance(value, (int, float)):
        number = float(value)
    else:
        text = re.sub(r"[^0-9,.-]", "", str(value))
        if not text:
            return None
        if "," in text and "." in text:
            text = text.replace(",", "") if text.rfind(",") < text.rfind(".") else text.replace(".", "").replace(",", ".")
        elif "," in text:
            tail = text.rsplit(",", 1)[1]
            text = text.replace(",", ".") if len(tail) in (1, 2) else text.replace(",", "")
        try:
            number = float(text)
        except ValueError:
            return None
    return number if 0 < number < 1_000_000_000 else None


def public_https_url(url: str) -> bool:
    try:
        parsed = urlparse(url)
        if parsed.scheme != "https" or not parsed.hostname:
            return False
        host = parsed.hostname.lower()
        if host in ("localhost", "localhost.localdomain") or host.endswith((".local", ".internal")):
            return False
        try:
            if not ipaddress.ip_address(host).is_global:
                return False
        except ValueError:
            pass
        return True
    except Exception:
        return False


def extract_offer(page: ProductHTML, requested_currency: str, gpu_id: str, offer: dict, final_url: str):
    title = page.meta.get("og:title") or page.meta.get("twitter:title") or " ".join(page.title_parts).strip()
    products = []
    for raw in page.jsonld:
        try:
            products.extend(x for x in walk(json.loads(raw)) if str(x.get("@type", "")).lower().endswith("product"))
        except (json.JSONDecodeError, TypeError):
            continue
    for product in products:
        product_title = str(product.get("name") or title)
        if not variant_matches(gpu_id, offer, product_title, final_url):
            continue
        offers = product.get("offers") or []
        if isinstance(offers, dict):
            offers = [offers]
        for item in offers:
            if not isinstance(item, dict):
                continue
            amount = parse_price(item.get("price"))
            currency = str(item.get("priceCurrency") or "").upper()
            if amount is not None and currency in (requested_currency, "USD"):
                return amount, currency, str(item.get("availability") or ""), product_title
    meta_amount = (page.meta.get("product:price:amount") or page.meta.get("og:price:amount") or
                   page.meta.get("price") or page.meta.get("itemprop:price"))
    meta_currency = (page.meta.get("product:price:currency") or page.meta.get("og:price:currency") or
                     page.meta.get("pricecurrency") or "").upper()
    if title and variant_matches(gpu_id, offer, title, final_url):
        amount = parse_price(meta_amount)
        if amount is not None and meta_currency in (requested_currency, "USD"):
            return amount, meta_currency, "", title
    return None


def check_one(code: str, gpu_id: str, offer: dict):
    url = str(offer.get("url", ""))
    store = str(offer.get("store", ""))
    if BANNED_STORES.search(store):
        return None, "excluded store"
    if not public_https_url(url):
        return None, "invalid or non-public HTTPS product URL"
    request = Request(url, headers={"User-Agent": "GPU-Duel-price-check/1.0 (+informational project)",
                                   "Accept": "text/html,application/xhtml+xml"})
    try:
        with urlopen(request, timeout=TIMEOUT) as response:
            content_type = response.headers.get("Content-Type", "").lower()
            if response.status != 200:
                return None, f"HTTP {response.status}"
            if "html" not in content_type:
                return None, "product URL did not return HTML"
            body = response.read(MAX_BYTES + 1)
            if len(body) > MAX_BYTES:
                return None, "product page exceeded read limit"
            final_url = response.geturl()
    except HTTPError as exc:
        return None, f"HTTP {exc.code}"
    except (URLError, TimeoutError, OSError) as exc:
        return None, f"unavailable: {type(exc).__name__}"
    page = ProductHTML()
    try:
        page.feed(body.decode("utf-8", errors="replace"))
    except Exception:
        return None, "could not parse product page"
    extracted = extract_offer(page, COUNTRY_CURRENCIES[code], gpu_id, offer, final_url)
    if not extracted:
        return None, "exact model/VRAM, structured price, or currency not confirmed on product page"
    amount, currency, availability, _title = extracted
    if availability.lower().endswith(("instock", "limitedavailability", "onlineonly")):
        condition = "Disponible según ficha · modalidad de pago no confirmada automáticamente"
    elif availability.lower().endswith(("outofstock", "soldout", "discontinued")):
        condition = "Sin stock según ficha · modalidad de pago no confirmada automáticamente"
    else:
        condition = "Precio publicado en ficha · disponibilidad y modalidad de pago no confirmadas automáticamente"
    updated = dict(offer)
    updated.update({"amount": amount, "currency": "USD" if currency == "USD" else "LOCAL",
                    "condition": condition,
                    "checkedAt": datetime.now(timezone.utc).date().isoformat()})
    updated.pop("localAmount", None)
    return updated, None


def main():
    feed = json.loads(FEED_PATH.read_text(encoding="utf-8"))
    if feed.get("schema") != 1 or not isinstance(feed.get("countries"), dict):
        raise SystemExit("prices.json has an unsupported schema")
    pending = []
    stats = {}
    tasks = []
    for code, market in feed["countries"].items():
        if code not in COUNTRY_CURRENCIES or market.get("currency") != COUNTRY_CURRENCIES[code]:
            continue
        for offer in market.get("offers", []):
            if not isinstance(offer, dict):
                continue
            tasks.append((code, offer.get("gpu", ""), offer))
    now = datetime.now(timezone.utc)
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        futures = {pool.submit(check_one, code, gpu, offer): (code, gpu, offer) for code, gpu, offer in tasks}
        for future in concurrent.futures.as_completed(futures):
            code, gpu, old = futures[future]
            try:
                updated, reason = future.result()
            except Exception as exc:
                updated, reason = None, f"checker error: {type(exc).__name__}"
            if updated:
                old.clear()
                old.update(updated)
                stats[code] = stats.get(code, 0) + 1
            else:
                pending.append({"country": code, "gpu": gpu, "store": old.get("store"),
                                "url": old.get("url"), "keptCheckedAt": old.get("checkedAt"),
                                "reason": reason or "not verified"})
    feed["generatedAt"] = now.isoformat(timespec="seconds")
    feed["countries"] = {code: market for code, market in feed["countries"].items() if code in COUNTRY_CURRENCIES}
    FEED_PATH.write_text(json.dumps(feed, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    audit = {"checkedAt": now.isoformat(timespec="seconds"), "checkedOffers": len(tasks),
             "updatedOffers": sum(stats.values()), "updatedByCountry": stats,
             "pendingOffers": len(pending), "pending": pending}
    AUDIT_PATH.write_text(json.dumps(audit, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: audit[k] for k in ("checkedOffers", "updatedOffers", "updatedByCountry", "pendingOffers")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
