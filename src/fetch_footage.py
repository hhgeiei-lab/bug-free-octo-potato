from __future__ import annotations

import argparse
from html.parser import HTMLParser
import json
import os
import re
from pathlib import Path
from urllib.parse import quote, urlsplit

import requests
from dotenv import load_dotenv


ROOT = Path(__file__).resolve().parents[1]
MAX_DOWNLOAD_BYTES = 100 * 1024 * 1024
TIMEOUT_SECONDS = 40
COMMONS_API = "https://commons.wikimedia.org/w/api.php"
COMMONS_USER_AGENT = "YouTubeAutoStudio/1.0 (licensed-video workflow)"
NASA_SEARCH_API = "https://images-api.nasa.gov/search"
NASA_ASSET_API = "https://images-api.nasa.gov/asset"
NASA_MEDIA_GUIDELINES = "https://www.nasa.gov/nasa-brand-center/images-and-media/"
VIDEO_EXTENSIONS = {".mp4", ".mov", ".mkv", ".webm", ".ogv"}


class _TextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []

    def handle_data(self, data: str) -> None:
        self.parts.append(data)


def _plain_text(value: str) -> str:
    extractor = _TextExtractor()
    extractor.feed(value or "")
    return " ".join(" ".join(extractor.parts).split())


def _commons_license(metadata: dict) -> tuple[str, str] | None:
    short_name = _plain_text(metadata.get("LicenseShortName", {}).get("value", ""))
    license_url = _plain_text(metadata.get("LicenseUrl", {}).get("value", ""))
    normalized = short_name.upper()
    if normalized == "PUBLIC DOMAIN":
        return "Public domain", license_url
    if normalized == "CC0":
        if "creativecommons.org/publicdomain/zero/" in license_url.lower():
            return "CC0", license_url
        return None

    match = re.fullmatch(r"CC BY(-SA)? ([1-4]\.0|2\.0|2\.5|3\.0)", short_name, re.IGNORECASE)
    if not match:
        return None
    path = "by-sa" if match.group(1) else "by"
    version = match.group(2)
    expected_prefix = f"https://creativecommons.org/licenses/{path}/{version}/"
    if not license_url.lower().startswith(expected_prefix.lower()):
        return None
    return short_name, license_url


def _safe_name(value: str) -> str:
    return re.sub(r"[^a-zA-Z0-9_-]+", "-", value).strip("-").lower()[:60] or "clip"


def _download(url: str, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    completed = False
    try:
        with requests.get(
            url,
            stream=True,
            timeout=TIMEOUT_SECONDS,
            headers={"User-Agent": COMMONS_USER_AGENT},
        ) as response:
            if response.status_code == 429:
                retry_after = response.headers.get("Retry-After", "not provided")
                raise RuntimeError(
                    f"The media host rate-limited the download (HTTP 429); no retry was attempted. "
                    f"Retry-After: {retry_after}."
                )
            response.raise_for_status()
            length = int(response.headers.get("content-length", "0"))
            if length > MAX_DOWNLOAD_BYTES:
                raise ValueError(f"Asset exceeds the {MAX_DOWNLOAD_BYTES // (1024 * 1024)} MB download limit.")
            total = 0
            with destination.open("wb") as target:
                for chunk in response.iter_content(chunk_size=1024 * 1024):
                    if not chunk:
                        continue
                    total += len(chunk)
                    if total > MAX_DOWNLOAD_BYTES:
                        raise ValueError("Asset exceeded the download limit.")
                    target.write(chunk)
        completed = True
    finally:
        if not completed:
            destination.unlink(missing_ok=True)


def _commons(query: str, existing_assets: set[str]) -> list[dict]:
    response = requests.get(
        COMMONS_API,
        params={
            "action": "query",
            "generator": "search",
            "gsrsearch": f"filetype:video {query}",
            "gsrnamespace": 6,
            "gsrlimit": 30,
            "prop": "imageinfo",
            "iiprop": "url|size|mime|extmetadata",
            "format": "json",
        },
        headers={"User-Agent": COMMONS_USER_AGENT},
        timeout=TIMEOUT_SECONDS,
    )
    response.raise_for_status()
    pages = response.json().get("query", {}).get("pages", {}).values()
    candidates = []
    query_tokens = set(re.findall(r"[a-z0-9]+", query.lower()))
    generic_terms = {"real", "video", "footage", "exterior"}
    query_tokens -= generic_terms
    for page in pages:
        image_info = (page.get("imageinfo") or [{}])[0]
        title = page.get("title", "")
        asset_id = str(page.get("pageid", ""))
        url = image_info.get("url", "")
        parsed_url = urlsplit(url)
        extension = Path(parsed_url.path).suffix.lower()
        width = image_info.get("width", 0)
        height = image_info.get("height", 0)
        size = image_info.get("size", 0)
        mime = image_info.get("mime", "")
        if (
            not asset_id
            or asset_id in existing_assets
            or parsed_url.hostname != "upload.wikimedia.org"
            or extension not in VIDEO_EXTENSIONS
            or not (mime.startswith("video/") or (extension == ".ogv" and mime == "application/ogg"))
            or width < 1280
            or height < 720
            or width < height
            or not size
            or size > MAX_DOWNLOAD_BYTES
        ):
            continue
        if re.search(r"\b(animation|cartoon|slideshow|powerpoint|unreal engine|presentation|tutorial)\b", title, re.I):
            continue

        metadata = image_info.get("extmetadata", {})
        license_details = _commons_license(metadata)
        creator = _plain_text(metadata.get("Artist", {}).get("value", ""))
        if not license_details or (license_details[0] != "CC0" and not creator):
            continue
        description = _plain_text(metadata.get("ImageDescription", {}).get("value", ""))
        searchable_text = f"{title} {description}".lower()
        if re.search(
            r"\b(child|children|kids|toy|nursery|cartoon|animation|rendered|cgi|"
            r"unreal engine|slideshow|powerpoint|presentation|tutorial|arrest|crime|"
            r"weapon|injury|accident|medical|cancer|drug|war|terror|murder|shoot)\b",
            searchable_text,
            re.I,
        ):
            continue
        matching_terms = set()
        for token in query_tokens:
            variants = {token, f"{token}s", f"{token}es"}
            if token.endswith("y"):
                variants.add(f"{token[:-1]}ies")
            pattern = r"\b(?:" + "|".join(re.escape(item) for item in variants) + r")\b"
            if re.search(pattern, searchable_text):
                matching_terms.add(token)
        if not matching_terms:
            continue
        license_name, license_url = license_details
        source_url = f"https://commons.wikimedia.org/wiki/{quote(title.replace(' ', '_'))}"
        candidates.append({
            "url": url,
            "provider": "Wikimedia Commons",
            "asset_id": asset_id,
            "title": title[5:] if title.startswith("File:") else title,
            "page_url": source_url,
            "license": license_name,
            "license_url": license_url,
            "creator": creator or "Creator not specified (CC0)",
            "width": width,
            "height": height,
            "size": size,
            "relevance": len(matching_terms),
        })
    return sorted(
        candidates,
        key=lambda item: (-item["relevance"], -item["width"] * item["height"], item["size"]),
    )


def _nasa(existing_assets: set[str]) -> list[dict]:
    response = requests.get(
        NASA_SEARCH_API,
        params={
            "q": "Las Vegas Landsat urban growth",
            "media_type": "video",
            "page_size": 20,
        },
        headers={"User-Agent": COMMONS_USER_AGENT},
        timeout=TIMEOUT_SECONDS,
    )
    response.raise_for_status()
    candidates = []
    for item in response.json().get("collection", {}).get("items", []):
        data = (item.get("data") or [{}])[0]
        nasa_id = data.get("nasa_id", "")
        title = data.get("title", "")
        description = _plain_text(data.get("description", ""))
        center = data.get("center", "")
        searchable_text = f"{title} {description}".lower()
        if (
            not nasa_id
            or nasa_id in existing_assets
            or center != "GSFC"
            or "landsat" not in nasa_id.lower()
            or "las vegas" not in searchable_text
            or not any(term in searchable_text for term in ("urban growth", "city", "timelapse"))
        ):
            continue

        asset_response = requests.get(
            f"{NASA_ASSET_API}/{nasa_id}",
            headers={"User-Agent": COMMONS_USER_AGENT},
            timeout=TIMEOUT_SECONDS,
        )
        asset_response.raise_for_status()
        asset_urls = [
            media.get("href", "")
            for media in asset_response.json().get("collection", {}).get("items", [])
        ]
        video_urls = [
            url.replace("http://", "https://", 1)
            for url in asset_urls
            if url.endswith("~orig.mp4") or url.endswith("~large.mp4")
        ]
        if not video_urls:
            continue
        url = video_urls[0]
        if url.endswith("~large.mp4"):
            original = next((candidate for candidate in video_urls if candidate.endswith("~orig.mp4")), None)
            if original:
                url = original

        parsed_url = urlsplit(url)
        if parsed_url.hostname != "images-assets.nasa.gov":
            continue
        head = requests.head(
            url,
            headers={"User-Agent": COMMONS_USER_AGENT},
            timeout=TIMEOUT_SECONDS,
            allow_redirects=True,
        )
        head.raise_for_status()
        size = int(head.headers.get("content-length", "0"))
        if (
            size <= 0
            or size > MAX_DOWNLOAD_BYTES
            or head.headers.get("content-type", "").split(";")[0] != "video/mp4"
        ):
            continue

        metadata_response = requests.get(
            url.rsplit("/", 1)[0] + "/metadata.json",
            headers={"User-Agent": COMMONS_USER_AGENT},
            timeout=TIMEOUT_SECONDS,
        )
        metadata_response.raise_for_status()
        metadata = metadata_response.json()
        copyright_notice = next(
            (
                str(value).strip()
                for key, value in metadata.items()
                if "copyright" in key.lower() and value
            ),
            "",
        )
        if copyright_notice:
            continue

        candidates.append({
            "url": url,
            "provider": "NASA",
            "asset_id": nasa_id,
            "title": title,
            "page_url": f"https://images.nasa.gov/details/{nasa_id}",
            "license": "NASA media guidelines (third-party exceptions apply)",
            "license_url": NASA_MEDIA_GUIDELINES,
            "creator": f"NASA {center}; Landsat data jointly managed by NASA and USGS",
            "description": description,
            "width": metadata.get("QuickTime:SourceImageWidth", 0),
            "height": metadata.get("QuickTime:SourceImageHeight", 0),
            "size": size,
        })
    return candidates


def _pexels(query: str, key: str) -> list[dict]:
    response = requests.get(
        "https://api.pexels.com/videos/search",
        headers={"Authorization": key},
        params={"query": query, "per_page": 5, "orientation": "landscape"},
        timeout=TIMEOUT_SECONDS,
    )
    response.raise_for_status()
    results = []
    for video in response.json().get("videos", []):
        files = [f for f in video.get("video_files", []) if f.get("link") and f.get("width", 0) >= 1280]
        if not files:
            continue
        asset = max(files, key=lambda f: f.get("width", 0) * f.get("height", 0))
        results.append({
            "url": asset["link"],
            "provider": "Pexels",
            "asset_id": str(video["id"]),
            "page_url": video.get("url", ""),
            "license_url": "https://www.pexels.com/license/",
            "creator": video.get("user", {}).get("name", ""),
        })
    return results


def _pixabay(query: str, key: str) -> list[dict]:
    response = requests.get(
        "https://pixabay.com/api/videos/",
        params={"key": key, "q": query, "per_page": 5, "safesearch": "true"},
        timeout=TIMEOUT_SECONDS,
    )
    response.raise_for_status()
    results = []
    for hit in response.json().get("hits", []):
        videos = hit.get("videos", {})
        choices = [item for item in videos.values() if item.get("url") and item.get("width", 0) >= 1280]
        if not choices:
            continue
        asset = max(choices, key=lambda f: f.get("width", 0) * f.get("height", 0))
        results.append({
            "url": asset["url"],
            "provider": "Pixabay",
            "asset_id": str(hit["id"]),
            "page_url": hit.get("pageURL", ""),
            "license_url": "https://pixabay.com/service/license-summary/",
            "creator": hit.get("user", ""),
        })
    return results


def fetch_one(
    query: str,
    content_mode: str = "documentary",
    content_id: str | None = None,
) -> dict:
    if content_mode not in {"documentary", "fiction-film"}:
        raise ValueError(f"Unsupported footage content mode: {content_mode}")
    load_dotenv(ROOT / ".env")
    manifest_path = ROOT / "footage" / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else {"clips": []}
    existing_assets = {
        str(item.get("asset_id"))
        for item in manifest.get("clips", [])
        if item.get("provider") in {"Wikimedia Commons", "NASA"} and item.get("asset_id")
    }
    commons_error = None
    try:
        candidates = _commons(query, existing_assets)
    except requests.RequestException as error:
        candidates = []
        commons_error = error
    nasa_error = None
    if not candidates and content_mode == "documentary":
        try:
            candidates = _nasa(existing_assets)
        except requests.RequestException as error:
            nasa_error = error
    pexels_key = os.getenv("PEXELS_API_KEY", "").strip()
    pixabay_key = os.getenv("PIXABAY_API_KEY", "").strip()
    fallback_errors = []
    if not candidates and pexels_key:
        try:
            candidates.extend(_pexels(query, pexels_key))
        except requests.HTTPError as error:
            if error.response is not None and error.response.status_code == 429:
                raise RuntimeError("Pexels quota is exhausted; stopping rather than switching providers.") from error
            fallback_errors.append(f"Pexels: {error}")
        except requests.RequestException as error:
            fallback_errors.append(f"Pexels: {error}")
    if not candidates and pixabay_key:
        try:
            candidates.extend(_pixabay(query, pixabay_key))
        except requests.HTTPError as error:
            if error.response is not None and error.response.status_code == 429:
                raise RuntimeError("Pixabay quota is exhausted; stopping rather than switching providers.") from error
            fallback_errors.append(f"Pixabay: {error}")
        except requests.RequestException as error:
            fallback_errors.append(f"Pixabay: {error}")
    if not candidates:
        details = [str(commons_error)] if commons_error else []
        if nasa_error:
            details.append(f"NASA: {nasa_error}")
        details.extend(fallback_errors)
        if not pexels_key and not pixabay_key:
            details.append("Optional Pexels/Pixabay fallback keys are not configured.")
        raise RuntimeError("No reusable video source was available. " + " ".join(details))

    asset = candidates[0]
    extension = Path(urlsplit(asset["url"]).path).suffix.lower()
    name = f"{_safe_name(query)}-{_safe_name(asset['provider'])}-{asset['asset_id']}{extension}"
    destination = ROOT / "footage" / "clips" / name
    if asset["provider"] == "Wikimedia Commons":
        rights_confirmed = True
        rights_basis = "licensed"
        license_reference = f' ({asset["license_url"]})' if asset["license_url"] else ""
        attribution = (
            f'{asset["title"]} — {asset["creator"]} — {asset["license"]}{license_reference} — {asset["page_url"]}'
        )
    elif asset["provider"] == "NASA":
        rights_confirmed = True
        rights_basis = "public-domain"
        attribution = (
            f'{asset["title"]} — {asset["creator"]} — NASA media guidelines: '
            f'{asset["license_url"]} — {asset["page_url"]}'
        )
    else:
        rights_confirmed = False
        rights_basis = "licensed"
        attribution = ""
    _download(asset["url"], destination)

    relative = destination.relative_to(ROOT).as_posix()
    if not any(item.get("path") == relative for item in manifest["clips"]):
        manifest["clips"].append({
            "path": relative,
            "rights_basis": rights_basis,
            "rights_confirmed": rights_confirmed,
            "attribution": attribution,
            "provider": asset["provider"],
            "asset_id": asset["asset_id"],
            "creator": asset["creator"],
            "title": asset.get("title", ""),
            "description": asset.get("description", ""),
            "source_url": asset["page_url"],
            "license": asset.get("license"),
            "license_url": asset.get("license_url", ""),
            "width": asset.get("width"),
            "height": asset.get("height"),
            "size": asset.get("size"),
            "content_mode": content_mode,
            "content_id": content_id,
            "query": query,
            "review_note": (
                "License metadata matches the supported Commons allowlist. Check uploader/source provenance before public reuse."
                if asset["provider"] == "Wikimedia Commons" else
                "NASA media is generally not subject to U.S. copyright; third-party exceptions apply. Original source audio is removed."
                if asset["provider"] == "NASA" else
                "Review the source and license and fill attribution/rights confirmation before production."
            ),
        })
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return {
        "status": "downloaded_license_metadata_verified" if rights_confirmed else "downloaded_pending_license_review",
        "path": str(destination),
        "provider": asset["provider"],
        "source_url": asset["page_url"],
        "license": asset.get("license"),
        "license_url": asset.get("license_url"),
        "attribution": attribution,
        "production_allowed": rights_confirmed,
        "content_mode": content_mode,
        "content_id": content_id,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Find and download landscape stock footage for rights review.")
    parser.add_argument("--query", required=True)
    parser.add_argument("--content-mode", choices=("documentary", "fiction-film"), default="documentary")
    parser.add_argument("--content-id")
    args = parser.parse_args()
    print(json.dumps(
        fetch_one(args.query, content_mode=args.content_mode, content_id=args.content_id),
        ensure_ascii=False,
        indent=2,
    ))
