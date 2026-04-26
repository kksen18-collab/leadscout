"""
MCP Server: ProspectVault

Custom Python server that stores job listings and company leads discovered
during browsing sessions. Persists data to sandbox/prospects.json and
exports to CSV or JSON on demand.

Exposes:
  Tools     — add_prospect, list_prospects, get_prospect, update_notes,
               export_prospects, clear_vault
  Resources — vault://prospects (all data), vault://stats (counts by type/location)
"""

import csv
import json
import os
import uuid
from datetime import datetime
from pathlib import Path

from mcp.server.fastmcp import FastMCP

SANDBOX_DIR = Path(os.getenv("SANDBOX_DIR", "./sandbox")).resolve()
SANDBOX_DIR.mkdir(parents=True, exist_ok=True)
PROSPECTS_FILE = SANDBOX_DIR / "prospects.json"

mcp = FastMCP(
    name="ProspectVault",
    instructions=(
        "Stores and manages job listings and leads found during web browsing. "
        "Call add_prospect() for each relevant find, list_prospects() to review, "
        "and export_prospects() to produce a downloadable file."
    ),
)

_FIELDNAMES = [
    "id", "type", "name", "title", "location",
    "salary", "url", "contact_info", "description", "notes", "added_at",
]


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


def _load() -> list[dict]:
    if not PROSPECTS_FILE.exists():
        return []
    with PROSPECTS_FILE.open(encoding="utf-8") as f:
        return json.load(f)


def _save(prospects: list[dict]) -> None:
    with PROSPECTS_FILE.open("w", encoding="utf-8") as f:
        json.dump(prospects, f, indent=2)


# ---------------------------------------------------------------------------
# Tools
# ---------------------------------------------------------------------------


@mcp.tool()
def add_prospect(
    name: str,
    prospect_type: str,
    url: str,
    title: str = "",
    description: str = "",
    location: str = "",
    contact_info: str = "",
    salary: str = "",
    notes: str = "",
) -> str:
    """
    Save a discovered lead or job listing to the vault.

    name:          company name or person's full name
    prospect_type: one of 'job', 'company', 'contact', 'lead'
    url:           source URL where this was found
    title:         job title or person's role
    description:   concise summary of the role, company, or opportunity
    location:      e.g. 'Remote', 'Hybrid – London, UK', 'New York, US'
    contact_info:  email, LinkedIn URL, or phone if visible
    salary:        salary / compensation range if shown
    notes:         anything extra worth remembering
    """
    prospects = _load()
    pid = str(uuid.uuid4())[:8]
    prospect = {
        "id": pid,
        "type": prospect_type.lower(),
        "name": name,
        "title": title,
        "location": location,
        "salary": salary,
        "url": url,
        "contact_info": contact_info,
        "description": description,
        "notes": notes,
        "added_at": datetime.now().isoformat(),
    }
    prospects.append(prospect)
    _save(prospects)
    return f"Saved {prospect_type} '{name}' (id={pid}). Vault now has {len(prospects)} prospect(s)."


@mcp.tool()
def list_prospects(
    prospect_type: str | None = None,
    location_filter: str | None = None,
) -> str:
    """
    List all saved prospects with optional filters.

    prospect_type:    filter by type ('job', 'company', 'contact', 'lead')
    location_filter:  case-insensitive substring match on location field
    """
    prospects = _load()
    if prospect_type:
        prospects = [p for p in prospects if p["type"] == prospect_type.lower()]
    if location_filter:
        prospects = [p for p in prospects if location_filter.lower() in p.get("location", "").lower()]
    if not prospects:
        msg = "No prospects found."
        if prospect_type:
            msg += f" (type filter: {prospect_type})"
        return msg
    lines = [
        f"[{p['id']}] [{p['type'].upper()}] {p['name']} — {p['title']} | {p['location']} | {p['salary']}"
        for p in prospects
    ]
    return f"{len(prospects)} prospect(s):\n" + "\n".join(lines)


@mcp.tool()
def get_prospect(prospect_id: str) -> str:
    """Get the full details of a prospect by its ID."""
    prospects = _load()
    p = next((p for p in prospects if p["id"] == prospect_id), None)
    if p is None:
        return f"Prospect '{prospect_id}' not found."
    return json.dumps(p, indent=2)


@mcp.tool()
def update_notes(prospect_id: str, notes: str) -> str:
    """Append or replace the notes field for an existing prospect."""
    prospects = _load()
    p = next((p for p in prospects if p["id"] == prospect_id), None)
    if p is None:
        return f"Prospect '{prospect_id}' not found."
    p["notes"] = notes
    _save(prospects)
    return f"Updated notes for '{p['name']}'."


@mcp.tool()
def export_prospects(format: str = "csv") -> str:
    """
    Export all saved prospects to the sandbox directory.

    format: 'csv' (default) or 'json'
    Returns the full path of the created file.
    """
    prospects = _load()
    if not prospects:
        return "No prospects to export. Add some first with add_prospect()."

    ts = datetime.now().strftime("%Y%m%d_%H%M%S")

    if format.lower() == "json":
        filepath = SANDBOX_DIR / f"prospects_{ts}.json"
        with filepath.open("w", encoding="utf-8") as f:
            json.dump(prospects, f, indent=2)
    else:
        filepath = SANDBOX_DIR / f"prospects_{ts}.csv"
        with filepath.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=_FIELDNAMES, extrasaction="ignore")
            writer.writeheader()
            for p in prospects:
                writer.writerow({k: p.get(k, "") for k in _FIELDNAMES})

    return f"Exported {len(prospects)} prospect(s) → {filepath}"


@mcp.tool()
def clear_vault() -> str:
    """Clear all prospects to start a fresh search session."""
    _save([])
    return "Vault cleared. Ready for a new session."


# ---------------------------------------------------------------------------
# Resources
# ---------------------------------------------------------------------------


@mcp.resource("vault://prospects")
def resource_prospects() -> str:
    """All saved prospects as a JSON array."""
    return json.dumps(_load(), indent=2)


@mcp.resource("vault://stats")
def resource_stats() -> str:
    """Aggregate stats: total count, breakdown by type and top locations."""
    prospects = _load()
    by_type: dict[str, int] = {}
    by_location: dict[str, int] = {}
    for p in prospects:
        t = p.get("type", "unknown")
        by_type[t] = by_type.get(t, 0) + 1
        loc = p.get("location") or "unknown"
        by_location[loc] = by_location.get(loc, 0) + 1
    top_locations = sorted(by_location.items(), key=lambda x: -x[1])[:5]
    return json.dumps(
        {
            "total": len(prospects),
            "by_type": by_type,
            "top_locations": dict(top_locations),
        },
        indent=2,
    )


if __name__ == "__main__":
    mcp.run()
