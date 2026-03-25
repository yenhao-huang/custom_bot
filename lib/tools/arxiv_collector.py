import logging
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any, Dict, List, Optional

import requests
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)

NS = {
    "atom": "http://www.w3.org/2005/Atom",
    "arxiv": "http://arxiv.org/schemas/atom",
}
CC4_LICENSE = "creativecommons.org/licenses/by/4.0"
BASE_URL = "http://export.arxiv.org/api/query?search_query={}&start={}&max_results={}&sortBy=submittedDate&sortOrder=descending"
PDF_URL = "https://arxiv.org/pdf/{arxiv_id}.pdf"


def _get_license_from_html(arxiv_id: str) -> Optional[str]:
    """Fallback: scrape license from the arXiv abstract HTML page."""
    url = f"https://arxiv.org/abs/{arxiv_id}"
    try:
        resp = requests.get(url, timeout=10)
        resp.raise_for_status()
    except Exception as exc:
        logger.warning("HTML license fetch failed for %s: %s", arxiv_id, exc)
        return None
    soup = BeautifulSoup(resp.text, "html.parser")
    tag = soup.find("a", href=lambda h: h and "creativecommons.org" in h)
    return tag["href"] if tag else None


def _get_license(entry: Any, arxiv_id: str) -> Optional[str]:
    """Return license URL: try API metadata first, fall back to HTML scraping."""
    license_el = entry.find("arxiv:license", NS)
    if license_el is not None and license_el.text:
        return license_el.text
    return _get_license_from_html(arxiv_id)


def _download_pdf(arxiv_id: str, download_dir: Path) -> Dict[str, Any]:
    """Download a single PDF. Returns a dict with success/path/error."""
    pdf_url = PDF_URL.format(arxiv_id=arxiv_id)
    safe_name = arxiv_id.replace("/", "_") + ".pdf"
    dest = download_dir / safe_name

    if dest.exists():
        return {"success": True, "path": str(dest), "skipped": True}

    try:
        urllib.request.urlretrieve(pdf_url, dest)
        return {"success": True, "path": str(dest), "skipped": False}
    except Exception as exc:
        logger.warning("Failed to download %s: %s", pdf_url, exc)
        return {"success": False, "path": None, "error": str(exc)}


def fetch_cc4_data(
    search_query: str,
    max_results: int = 20,
    start: int = 0,
    download_dir: Optional[str] = None,
) -> Dict[str, Any]:
    """Fetch arXiv entries matching search_query that carry a CC-BY-4.0 license,
    and optionally download their PDFs.

    Args:
        search_query: arXiv query string, e.g. ``cat:cs.CL``, ``ti:transformer``,
                      ``au:Vaswani``, or combined ``cat:cs.LG+AND+ti:diffusion``.
        max_results:  Maximum number of results to fetch from arXiv (default 20).
        download_dir: Directory to save PDFs. If None, PDFs are not downloaded.

    Returns:
        Dict with keys:
            ``papers``        – list of dicts, each with:
                                  title, abstract, authors, arxiv_id, link, published,
                                  download (present only when download_dir is set):
                                    success (bool), path (str|None), error (str, on failure),
                                    skipped (bool, True if file already existed)
            ``count``         – number of CC-BY-4.0 papers found
            ``fetched``       – total entries returned by arXiv before filtering
            ``download_dir``  – resolved download directory (when download_dir is set)
            ``downloaded``    – number of successfully downloaded PDFs (when download_dir is set)
            ``failed``        – number of failed downloads (when download_dir is set)
    """
    url = BASE_URL.format(urllib.request.quote(search_query, safe=":+"), start, max_results)
    try:
        response = urllib.request.urlopen(url, timeout=15)
        tree = ET.parse(response)
    except Exception as exc:
        logger.warning("arXiv request failed: %s", exc)
        return {"error": str(exc)}

    root = tree.getroot()
    entries = root.findall("atom:entry", NS)
    papers: List[Dict[str, Any]] = []

    dl_dir: Optional[Path] = None
    if download_dir is not None:
        dl_dir = Path(download_dir)
        dl_dir.mkdir(parents=True, exist_ok=True)

    for entry in entries:
        id_el = entry.find("atom:id", NS)
        arxiv_url = id_el.text.strip() if id_el is not None else ""
        arxiv_id = arxiv_url.split("/abs/")[-1] if "/abs/" in arxiv_url else arxiv_url

        license_text = _get_license(entry, arxiv_id)
        if not license_text or CC4_LICENSE not in license_text:
            continue

        title_el = entry.find("atom:title", NS)
        summary_el = entry.find("atom:summary", NS)
        published_el = entry.find("atom:published", NS)

        authors = [
            a.find("atom:name", NS).text
            for a in entry.findall("atom:author", NS)
            if a.find("atom:name", NS) is not None
        ]

        paper: Dict[str, Any] = {
            "arxiv_id": arxiv_id,
            "title": (title_el.text or "").strip() if title_el is not None else "",
            "abstract": (summary_el.text or "").strip() if summary_el is not None else "",
            "authors": authors,
            "published": (published_el.text or "").strip() if published_el is not None else "",
            "link": arxiv_url,
        }

        if dl_dir is not None:
            paper["download"] = _download_pdf(arxiv_id, dl_dir)

        papers.append(paper)

    result: Dict[str, Any] = {
        "papers": papers,
        "count": len(papers),
        "fetched": len(entries),
    }

    if dl_dir is not None:
        dl_results = [p["download"] for p in papers]
        result["download_dir"] = str(dl_dir)
        result["downloaded"] = sum(1 for d in dl_results if d["success"])
        result["failed"] = sum(1 for d in dl_results if not d["success"])

    return result
