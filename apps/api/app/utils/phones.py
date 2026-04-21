from __future__ import annotations

import re
from typing import NamedTuple
from urllib.parse import urljoin

import phonenumbers
from bs4 import BeautifulSoup

PHONE_PATTERN = re.compile(r"(?<!\w)(?:\+?\d[\d().\-\s]{6,}\d)(?!\w)")
EMAIL_PATTERN = re.compile(r"[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}", re.IGNORECASE)


class ContactExtraction(NamedTuple):
    phone: str | None
    phone_raw: str | None
    email: str | None
    contact_links: list[str]


def _normalize_phone(raw_phone: str) -> str | None:
    cleaned = raw_phone.strip()
    for region in ("US", None):
        try:
            parsed = phonenumbers.parse(cleaned, region)
        except phonenumbers.NumberParseException:
            continue
        if phonenumbers.is_possible_number(parsed):
            return phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.E164)
    return None


def extract_contacts_from_html(html: str, *, base_url: str | None = None) -> ContactExtraction:
    soup = BeautifulSoup(html, "lxml")

    tel_links = []
    for anchor in soup.select('a[href^="tel:"]'):
        href = anchor.get("href", "").strip()
        if href:
            tel_links.append(href.removeprefix("tel:"))

    text = soup.get_text(" ", strip=True)
    raw_phone = tel_links[0] if tel_links else None
    if raw_phone is None:
        match = PHONE_PATTERN.search(text)
        raw_phone = match.group(0).strip() if match else None

    normalized = _normalize_phone(raw_phone) if raw_phone else None

    email_match = EMAIL_PATTERN.search(text)
    email = email_match.group(0).lower() if email_match else None

    contact_links = []
    if base_url:
        for anchor in soup.select("a[href]"):
            href = anchor.get("href", "").strip()
            label = anchor.get_text(" ", strip=True).lower()
            if href and any(keyword in label for keyword in ("contact", "support", "help")):
                contact_links.append(urljoin(base_url, href))

    deduped_links = list(dict.fromkeys(contact_links))
    return ContactExtraction(phone=normalized, phone_raw=raw_phone, email=email, contact_links=deduped_links)

