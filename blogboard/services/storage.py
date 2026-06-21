"""
Local filesystem storage service.

This replaces the original project's Cloudflare R2 (S3-compatible) storage
with a simple local-disk implementation, so the app needs zero cloud
credentials beyond the Groq API key. All generated articles and their
metadata registries (`articles.json`) are written under:

    blogboard/data/blogs/<domain>/

This mirrors the original repo's folder layout (`blogs/<domain>/...`), so
if you ever want to publish the generated markdown to a static frontend,
you can copy the `blogboard/data/blogs/` folder directly into a website's
`blogs/` directory.
"""
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from blogboard.config.settings import app_settings


class LocalStorageService:
    """
    A unified, OOP-driven storage service backed by the local filesystem.
    Drop-in replacement for the original R2StorageService, with the same
    public method names/signatures used by the agents.
    """

    def __init__(self, base_dir: Optional[Path] = None):
        self.base_dir = Path(base_dir) if base_dir else app_settings.data_dir
        self.base_dir.mkdir(parents=True, exist_ok=True)

    # ── Low-level helpers ────────────────────────────────────────────────
    def _domain_dir(self, domain: str) -> Path:
        d = self.base_dir / domain
        d.mkdir(parents=True, exist_ok=True)
        return d

    def get_object(self, key: str) -> Optional[str]:
        """Fetches raw string data given a relative key like 'ml/articles.json'."""
        path = self.base_dir / key
        if not path.exists():
            return None
        try:
            return path.read_text(encoding="utf-8")
        except Exception as e:
            print(f"[ERROR] Unexpected error reading {key}: {e}")
            return None

    def put_object(self, key: str, data: str, content_type: str = "text/plain") -> bool:
        """Writes string data to disk given a relative key like 'ml/my-post.md'."""
        path = self.base_dir / key
        path.parent.mkdir(parents=True, exist_ok=True)
        try:
            path.write_text(data, encoding="utf-8")
            print(f"  Saved locally: {path}")
            return True
        except Exception as e:
            print(f"[ERROR] Failed to write {key}: {e}")
            return False

    def get_json(self, key: str) -> Optional[List[Dict[str, Any]]]:
        data = self.get_object(key)
        if data:
            try:
                return json.loads(data)
            except json.JSONDecodeError:
                print(f"[WARN] Failed to decode JSON from {key}. Starting fresh.")
                return []
        return []

    # ── Article registry helpers (same API as the original R2 service) ──
    def get_articles_json(self, domain: str) -> List[Dict[str, Any]]:
        return self.get_json(f"{domain}/articles.json") or []

    def save_articles_json(self, domain: str, articles: List[Dict[str, Any]]) -> bool:
        json_str = json.dumps(articles, indent=2, ensure_ascii=False)
        return self.put_object(f"{domain}/articles.json", json_str, content_type="application/json")

    def get_recent_history(self, domain: str, limit: int = 3) -> List[Dict[str, Any]]:
        articles = self.get_articles_json(domain)
        sorted_articles = sorted(articles, key=lambda x: x.get("date", ""), reverse=True)
        recent = sorted_articles[:limit]
        return [{
            "title": a.get("title"),
            "topic": a.get("topic"),
            "subtopics": a.get("subtopics", "")
        } for a in recent]

    def get_all_domains_last_updated(self) -> Dict[str, str]:
        """Scans all configured domains and returns each one's latest update date."""
        latest_dates: Dict[str, str] = {}
        for domain_slug in app_settings.tags.model_dump().keys():
            articles = self.get_articles_json(domain_slug)
            if not articles:
                latest_dates[domain_slug] = "Never"
            else:
                sorted_articles = sorted(articles, key=lambda x: x.get("date", ""), reverse=True)
                latest_dates[domain_slug] = sorted_articles[0].get("date", "Unknown")
        return latest_dates

    def list_all_articles(self) -> List[Dict[str, Any]]:
        """Convenience helper for the Streamlit UI: flatten every domain's articles."""
        all_articles: List[Dict[str, Any]] = []
        for domain_slug in app_settings.tags.model_dump().keys():
            all_articles.extend(self.get_articles_json(domain_slug))
        return sorted(all_articles, key=lambda x: x.get("date", ""), reverse=True)
