import requests
from config import BASE_URL, CONFLUENCE_HEADERS


def get_page_by_id(page_id):
    """Fetches a specific Confluence page's storage format and details using its ID."""
    url = f"{BASE_URL}/rest/api/content/{page_id}?expand=body.storage"
    res = requests.get(url, headers=CONFLUENCE_HEADERS)
    if res.status_code == 200:
        return res.json()
    print(
        f"WARNING: Failed to fetch page {page_id} — HTTP {res.status_code}: {res.text[:200]}"
    )
    return None


def get_child_pages(parent_id):
    """Retrieves all direct child pages for a given Confluence parent ID."""
    url = f"{BASE_URL}/rest/api/content/{parent_id}/child/page"
    res = requests.get(url, headers=CONFLUENCE_HEADERS)
    if res.status_code == 200:
        return res.json().get("results", [])
    print(
        f"WARNING: Failed to fetch children of {parent_id} — HTTP {res.status_code}: {res.text[:200]}"
    )
    return []