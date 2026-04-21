from __future__ import annotations

import json
from datetime import datetime
from typing import Any
from urllib.parse import quote

from bs4 import BeautifulSoup

from app.core.enums import ContactSourceEnum, ContentTypeEnum, StoreEnum
from app.schemas.api import ScanRequest
from app.services.scrapers.base import DiscoveryCandidate, ScrapedAppData, StoreScraperBase
from app.utils.phones import extract_contacts_from_html

APPLE_SEARCH_URL = "https://itunes.apple.com/search"
APPLE_LOOKUP_URL = "https://itunes.apple.com/lookup"


class AppleAppStoreScraper(StoreScraperBase):
    store = StoreEnum.APP_STORE

    def discover(self, request: ScanRequest) -> list[DiscoveryCandidate]:
        query = request.search_term or request.category or "productivity"
        url = (
            f"{APPLE_SEARCH_URL}?term={quote(query)}&country={request.country.lower()}"
            f"&media=software&entity=software&limit={request.limit}"
        )
        payload = self.fetch_json(url)
        results = payload.get("results", [])

        discovered: list[DiscoveryCandidate] = []
        for result in results:
            if not isinstance(result, dict):
                continue
            content_type = self._detect_content_type(result)
            if request.content_type == "apps" and content_type != ContentTypeEnum.APP:
                continue
            if request.content_type == "games" and content_type != ContentTypeEnum.GAME:
                continue

            app_id = str(result.get("trackId", ""))
            store_url = result.get("trackViewUrl")
            if not app_id or not store_url:
                continue
            discovered.append(
                DiscoveryCandidate(
                    app_id=app_id,
                    store_url=store_url,
                    country=request.country.lower(),
                    metadata=result,
                )
            )
        return discovered[: request.limit]

    def scrape(self, candidate: DiscoveryCandidate) -> ScrapedAppData:
        metadata = dict(candidate.metadata)
        if not metadata:
            lookup = self.fetch_json(
                f"{APPLE_LOOKUP_URL}?id={candidate.app_id}&country={candidate.country.lower()}"
            )
            metadata = lookup.get("results", [{}])[0]

        html, snapshot_path = self.fetch_page_html(candidate.store_url)
        soup = BeautifulSoup(html, "lxml")
        page_data = self._extract_json_ld(soup)

        support_url = self._extract_link(soup, ("app support", "support"))
        developer_website = metadata.get("sellerUrl") or self._extract_link(
            soup, ("developer website", "website")
        )
        privacy_url = self._extract_link(soup, ("privacy policy",))

        phone, phone_raw, email, contact_source = self._scan_public_contact_pages(
            support_url=support_url, developer_website=developer_website
        )

        last_update_date = self._parse_release_date(
            metadata.get("currentVersionReleaseDate") or metadata.get("releaseDate")
        )
        primary_genre = metadata.get("primaryGenreName")
        genres = metadata.get("genres") or []
        genre = ", ".join(genres) if genres else primary_genre
        content_type = self._detect_content_type(metadata)

        return ScrapedAppData(
            store=self.store,
            app_id=candidate.app_id,
            package_name=None,
            app_name=metadata.get("trackName") or page_data.get("name") or candidate.app_id,
            content_type=content_type,
            genre=genre,
            developer_name=metadata.get("sellerName") or metadata.get("artistName"),
            store_url=candidate.store_url,
            icon_url=metadata.get("artworkUrl512") or page_data.get("image"),
            country=candidate.country,
            last_update_date=last_update_date,
            support_email=email,
            developer_website=developer_website,
            developer_phone=phone,
            developer_phone_raw=phone_raw,
            developer_address=None,
            support_url=support_url,
            privacy_url=privacy_url,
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
            if isinstance(payload, dict):
                return payload
        return {}

    def _extract_link(self, soup: BeautifulSoup, label_keywords: tuple[str, ...]) -> str | None:
        for anchor in soup.select("a[href]"):
            label = anchor.get_text(" ", strip=True).lower()
            href = anchor.get("href", "").strip()
            if not href:
                continue
            if any(keyword in label for keyword in label_keywords):
                return href
        return None

    def _parse_release_date(self, value: str | None):
        if not value:
            return None
        return datetime.fromisoformat(value.replace("Z", "+00:00")).date()

    def _scan_public_contact_pages(
        self, *, support_url: str | None, developer_website: str | None
    ) -> tuple[str | None, str | None, str | None, ContactSourceEnum]:
        sources = [
            (ContactSourceEnum.APP_STORE_SUPPORT_PAGE, support_url),
            (ContactSourceEnum.APP_STORE_DEVELOPER_WEBSITE, developer_website),
        ]
        for source_label, url in sources:
            if not url:
                continue
            try:
                html = self.fetch_text(url)
            except Exception:
                continue
            contacts = extract_contacts_from_html(html, base_url=url)
            if contacts.phone or contacts.email:
                return contacts.phone, contacts.phone_raw, contacts.email, source_label
            for linked_url in contacts.contact_links[:2]:
                try:
                    linked_html = self.fetch_text(linked_url)
                except Exception:
                    continue
                nested = extract_contacts_from_html(linked_html, base_url=linked_url)
                if nested.phone or nested.email:
                    return nested.phone, nested.phone_raw, nested.email, source_label
        return None, None, None, ContactSourceEnum.NOT_FOUND

    def _detect_content_type(self, metadata: dict[str, Any]) -> ContentTypeEnum:
        genres = metadata.get("genres") or []
        primary = (metadata.get("primaryGenreName") or "").lower()
        if primary == "games" or any("games" in str(item).lower() for item in genres):
            return ContentTypeEnum.GAME
        return ContentTypeEnum.APP

