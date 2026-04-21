from __future__ import annotations

import json
import re
from datetime import date, datetime
from typing import Any
from urllib.parse import parse_qs, quote, urljoin, urlparse

from bs4 import BeautifulSoup

from app.core.enums import ContactSourceEnum, ContentTypeEnum, StoreEnum
from app.schemas.api import ScanRequest
from app.services.scrapers.base import DiscoveryCandidate, ScrapedAppData, StoreScraperBase
from app.utils.phones import extract_contacts_from_html

GOOGLE_PLAY_BASE = "https://play.google.com"


class GooglePlayScraper(StoreScraperBase):
    store = StoreEnum.GOOGLE_PLAY

    def discover(self, request: ScanRequest) -> list[DiscoveryCandidate]:
        query = request.search_term or request.category or "productivity"
        buckets = ["games"] if request.content_type == "games" else ["apps"]
        if request.content_type == "both":
            buckets = ["apps", "games"]

        discovered: dict[str, DiscoveryCandidate] = {}
        for bucket in buckets:
            search_url = (
                f"{GOOGLE_PLAY_BASE}/store/search?q={quote(query)}&c={bucket}"
                f"&hl=en&gl={request.country.upper()}"
            )
            html, _snapshot_path = self.fetch_page_html(search_url)
            soup = BeautifulSoup(html, "lxml")
            for anchor in soup.select('a[href*="/store/apps/details?id="]'):
                href = anchor.get("href", "")
                details_url = urljoin(GOOGLE_PLAY_BASE, href)
                parsed = urlparse(details_url)
                app_id = parse_qs(parsed.query).get("id", [None])[0]
                if not app_id or app_id in discovered:
                    continue
                discovered[app_id] = DiscoveryCandidate(
                    app_id=app_id,
                    store_url=details_url,
                    country=request.country.lower(),
                    metadata={"bucket": bucket},
                )
                if len(discovered) >= request.limit:
                    return list(discovered.values())
        return list(discovered.values())

    def scrape(self, candidate: DiscoveryCandidate) -> ScrapedAppData:
        html, snapshot_path = self.fetch_page_html(candidate.store_url)
        soup = BeautifulSoup(html, "lxml")
        page_text = soup.get_text(" ", strip=True)

        metadata = self._extract_json_ld(soup)
        name = self._pick_text(
            metadata.get("name"),
            soup.select_one('meta[property="og:title"]'),
            fallback_attr="content",
        )
        icon_url = self._pick_text(
            metadata.get("image"),
            soup.select_one('meta[property="og:image"]'),
            fallback_attr="content",
        )
        genre = self._pick_text(metadata.get("applicationCategory"), default=None)
        developer_name = None
        author = metadata.get("author")
        if isinstance(author, dict):
            developer_name = author.get("name")

        last_update_date = self._extract_update_date(page_text)
        website = self._extract_external_link(soup, "website")
        email = self._extract_mailto(soup)
        contacts = extract_contacts_from_html(html, base_url=candidate.store_url)

        developer_address = self._extract_address(page_text)
        content_type = self._detect_content_type(
            explicit_bucket=candidate.metadata.get("bucket"),
            genre=genre,
            page_text=page_text,
        )

        developer_phone = contacts.phone
        developer_phone_raw = contacts.phone_raw
        contact_source = (
            ContactSourceEnum.GOOGLE_PLAY_LISTING
            if developer_phone or email or developer_address
            else ContactSourceEnum.NOT_FOUND
        )

        return ScrapedAppData(
            store=self.store,
            app_id=candidate.app_id,
            package_name=candidate.app_id,
            app_name=name or candidate.app_id,
            content_type=content_type,
            genre=genre,
            developer_name=developer_name,
            store_url=candidate.store_url,
            icon_url=icon_url,
            country=candidate.country,
            last_update_date=last_update_date,
            support_email=email,
            developer_website=website,
            developer_phone=developer_phone,
            developer_phone_raw=developer_phone_raw,
            developer_address=developer_address,
            support_url=None,
            privacy_url=None,
            contact_source=contact_source,
            raw_snapshot_path=snapshot_path,
        )

    def _extract_json_ld(self, soup: BeautifulSoup) -> dict[str, Any]:
        for script in soup.select('script[type="application/ld+json"]'):
            raw = script.string or script.get_text(strip=True)
            if not raw:
                continue
            try:
                payload = json.loads(raw)
            except json.JSONDecodeError:
                continue
            if isinstance(payload, list):
                for item in payload:
                    if isinstance(item, dict) and item.get("@type") == "SoftwareApplication":
                        return item
            if isinstance(payload, dict) and payload.get("@type") == "SoftwareApplication":
                return payload
        return {}

    def _pick_text(self, value, element=None, fallback_attr: str | None = None, default: str | None = None):
        if isinstance(value, str) and value.strip():
            return value.strip()
        if element is not None and fallback_attr:
            candidate = element.get(fallback_attr)
            if candidate:
                return candidate.strip()
        return default

    def _extract_update_date(self, text: str) -> date | None:
        patterns = [
            r"Updated on\s+([A-Z][a-z]+ \d{1,2}, \d{4})",
            r"Updated\s+([A-Z][a-z]+ \d{1,2}, \d{4})",
        ]
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                return datetime.strptime(match.group(1), "%B %d, %Y").date()
        return None

    def _extract_external_link(self, soup: BeautifulSoup, label_keyword: str) -> str | None:
        for anchor in soup.select("a[href]"):
            label = anchor.get_text(" ", strip=True).lower()
            href = anchor.get("href", "").strip()
            if href.startswith("mailto:") or not href:
                continue
            if label_keyword in label and "play.google.com" not in href:
                return href
        return None

    def _extract_mailto(self, soup: BeautifulSoup) -> str | None:
        for anchor in soup.select('a[href^="mailto:"]'):
            href = anchor.get("href", "").strip()
            if href:
                return href.removeprefix("mailto:").lower()
        return None

    def _extract_address(self, text: str) -> str | None:
        match = re.search(r"Address\s+([^|]+?)\s+(?:Privacy Policy|Website|Email|Phone|Updated on)", text)
        if match:
            return match.group(1).strip()
        return None

    def _detect_content_type(
        self, *, explicit_bucket: str | None, genre: str | None, page_text: str
    ) -> ContentTypeEnum | None:
        if explicit_bucket == "games":
            return ContentTypeEnum.GAME
        if explicit_bucket == "apps":
            return ContentTypeEnum.APP
        if genre and "game" in genre.lower():
            return ContentTypeEnum.GAME
        if " games " in f" {page_text.lower()} ":
            return ContentTypeEnum.GAME
        return ContentTypeEnum.APP
