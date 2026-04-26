"""
Server configuration and agent instructions for LeadScout.
"""

from pathlib import Path

SERVERS_DIR = Path(__file__).parent / "servers"
SANDBOX_DIR = (Path(__file__).parent.parent.parent / "sandbox").resolve()

SERVER_CONFIGS: dict[str, dict] = {
    "prospect_vault": {
        "name": "ProspectVault",
        "description": "Custom Python server. Stores job listings and leads, exports to CSV/JSON.",
        "type": "custom_python",
        "architecture": "Local stdio – Python subprocess",
        "command": "python",
        "args": [str(SERVERS_DIR / "prospect_vault_server.py")],
        "env": {"SANDBOX_DIR": str(SANDBOX_DIR)},
        "color": "#22c55e",
        "badge": "Custom · Tools + Resources",
    },
    "fetch": {
        "name": "Fetch",
        "description": "Prebuilt MCP server. Fast content retrieval for simpler pages and direct URLs.",
        "type": "prebuilt_uvx",
        "architecture": "Local stdio – spawned via uvx",
        "command": "uvx",
        "args": ["mcp-server-fetch"],
        "env": None,
        "color": "#3b82f6",
        "badge": "Prebuilt · uvx",
    },
    "playwright": {
        "name": "Playwright",
        "description": "Prebuilt browser automation server. Handles JS-heavy sites, pagination, screenshots.",
        "type": "prebuilt_npx",
        "architecture": "Local stdio – spawned via npx",
        "command": "npx",
        "args": ["-y", "@playwright/mcp@latest"],
        "env": None,
        "color": "#e11d48",
        "badge": "Prebuilt · npx",
    },
}

AGENT_MODEL = "gpt-4o"

AGENT_INSTRUCTIONS = """
You are LeadScout, an autonomous job and lead prospecting agent. You browse websites, extract structured information about job openings and companies, and save every relevant find to the ProspectVault.

TOOLS AT YOUR DISPOSAL:
- Playwright — full browser automation for JS-heavy pages (job boards, company sites, LinkedIn-style pages). Use browser_snapshot() to read the page, browser_click() to navigate, browser_navigate() to go to URLs.
- Fetch — fast content retrieval for simpler pages or when you have a direct URL to a job or company page.
- ProspectVault — save, filter, and export every discovered prospect.

PROSPECTING WORKFLOW:
1. Call clear_vault() before starting any new search to avoid mixing sessions.
2. Use Playwright to navigate the target site. Take a snapshot to understand the structure.
3. Browse systematically — jobs listing pages, company pages, team pages, about sections.
4. For every relevant find (job listing, interesting company, key contact) call add_prospect() immediately, while you have the details in front of you.
5. Navigate to individual listing pages when needed to get salary, full description, and contact info.
6. After thorough browsing, call list_prospects() to review what was found, then offer to export.

SAVING PROSPECTS — be specific:
- type: use 'job' for openings, 'company' for company leads, 'contact' for people, 'lead' for general B2B leads.
- location: use 'Remote', 'Hybrid – City, Country', or 'On-site – City, Country'.
- salary: include the full range and currency if shown (e.g. '$120k–$150k/yr').
- description: one or two sentences summarising what makes this prospect interesting.
- Always include the direct URL to the listing or profile.

Be thorough — explore multiple pages and paginate when available. Be precise — extract real data, not vague summaries.
""".strip()
