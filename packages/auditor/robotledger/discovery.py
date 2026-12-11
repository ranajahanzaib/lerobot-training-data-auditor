from __future__ import annotations

from huggingface_hub import HfApi

from .models import DatasetSnapshot

QUERY = {"filter": "lerobot", "sort": "downloads", "direction": -1, "limit": 50}


def discover_top(limit: int = 50, token: str | None = None) -> list[DatasetSnapshot]:
    """Discover by Hub's LeRobot tag filter and current 30-day downloads ranking."""
    api = HfApi(token=token)
    rows = api.list_datasets(
        filter="lerobot",
        sort="downloads",
        limit=limit,
        expand=[
            "downloads",
            "downloadsAllTime",
            "likes",
            "tags",
            "gated",
            "sha",
            "siblings",
            "cardData",
            "createdAt",
            "lastModified",
        ],
    )
    result = []
    for item in rows:
        siblings = getattr(item, "siblings", None) or []
        result.append(
            DatasetSnapshot(
                repo_id=item.id,
                revision=getattr(item, "sha", None),
                publisher=getattr(item, "author", None),
                created_at=getattr(item, "created_at", None),
                modified_at=getattr(item, "last_modified", None),
                downloads_30d=getattr(item, "downloads", None),
                downloads_all_time=getattr(item, "downloads_all_time", None),
                likes=getattr(item, "likes", None),
                hub_license_declaration=(getattr(item, "card_data", None) or {}).get("license")
                if isinstance(getattr(item, "card_data", None), dict)
                else getattr(getattr(item, "card_data", None), "license", None),
                gated=getattr(item, "gated", None),
                tags=list(getattr(item, "tags", []) or []),
                files=[
                    {"path": getattr(f, "rfilename", None), "size_bytes": getattr(f, "size", None)}
                    for f in siblings
                ],
                card_url=f"https://huggingface.co/datasets/{item.id}",
            )
        )
    return result
