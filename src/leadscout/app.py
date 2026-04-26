"""
LeadScout — Gradio UI

Layout:
  Left   — Search input (target URL + query + type), Start button, chat follow-ups
  Right  — Tabbed panel: Live MCP Activity | Found Prospects | Server Status
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import gradio as gr

from .agent_manager import AgentManager
from .config import SANDBOX_DIR, SERVER_CONFIGS

manager = AgentManager()

# ---------------------------------------------------------------------------
# HTML rendering
# ---------------------------------------------------------------------------

_TYPE_COLORS: dict[str, str] = {
    "job": "#3b82f6",
    "company": "#22c55e",
    "contact": "#f59e0b",
    "lead": "#a855f7",
}

_CAT_COLORS: dict[str, str] = {
    "tool_call": "#22c55e",
    "list_tools": "#f59e0b",
    "llm": "#6366f1",
}


def _server_color(server_name: str) -> str:
    for cfg in SERVER_CONFIGS.values():
        if cfg["name"].lower() == server_name.lower():
            return cfg["color"]
    return "#6b7280"


def render_activity_html(entries: list[dict[str, Any]]) -> str:
    if not entries:
        return (
            '<div style="color:#6b7280;font-family:monospace;padding:16px;font-size:13px;">'
            "Waiting for activity… Start a search to see MCP tool calls here."
            "</div>"
        )
    rows = []
    for e in reversed(entries):
        cat = e.get("category", "tool_call")
        dot_color = _CAT_COLORS.get(cat, "#6b7280")
        srv_color = _server_color(e.get("server", ""))
        rows.append(f"""
        <div style="border-left:3px solid {srv_color};background:#1e1e2e;border-radius:6px;
                    padding:8px 12px;margin-bottom:6px;font-family:monospace;font-size:12px;color:#cdd6f4;">
            <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:3px;">
                <span>
                    <span style="display:inline-block;width:7px;height:7px;background:{dot_color};
                                 border-radius:50%;margin-right:6px;"></span>
                    <span style="color:{srv_color};font-weight:bold;">{e.get("server","")}</span>
                    <span style="color:#89b4fa;margin-left:8px;">{e.get("tool","")}</span>
                </span>
                <span style="color:#585b70;font-size:11px;">{e.get("timestamp","")}</span>
            </div>
            <div style="color:#a6adc8;padding-left:13px;white-space:pre-wrap;">
                <span style="color:#585b70;">in: </span>{e.get("input","") or "—"}
            </div>
            <div style="color:#a6e3a1;padding-left:13px;white-space:pre-wrap;">
                <span style="color:#585b70;">out: </span>{e.get("output","") or "—"}
            </div>
        </div>""")
    return '<div style="max-height:540px;overflow-y:auto;padding:4px;">' + "".join(rows) + "</div>"


def render_prospects_html(prospects: list[dict[str, Any]]) -> str:
    if not prospects:
        return (
            '<div style="color:#6b7280;font-family:monospace;padding:16px;font-size:13px;">'
            "No prospects yet. Start a search to populate this table."
            "</div>"
        )
    rows = []
    for p in prospects:
        tc = _TYPE_COLORS.get(p.get("type", ""), "#6b7280")
        url = p.get("url", "")
        link = f'<a href="{url}" target="_blank" style="color:#89b4fa;text-decoration:none;">↗</a>' if url else ""
        rows.append(f"""<tr style="border-bottom:1px solid #313244;">
            <td style="padding:7px 10px;">
                <span style="color:{tc};font-weight:bold;font-size:11px;">{p.get("type","").upper()}</span>
            </td>
            <td style="padding:7px 10px;font-weight:500;color:#cdd6f4;">{p.get("name","")}</td>
            <td style="padding:7px 10px;color:#a6adc8;">{p.get("title","")}</td>
            <td style="padding:7px 10px;color:#a6adc8;">{p.get("location","")}</td>
            <td style="padding:7px 10px;color:#a6e3a1;">{p.get("salary","")}</td>
            <td style="padding:7px 10px;">{link}</td>
        </tr>""")
    return f"""
    <div style="overflow-x:auto;">
        <table style="width:100%;border-collapse:collapse;font-family:monospace;font-size:12px;">
            <thead>
                <tr style="background:#313244;color:#89b4fa;font-size:11px;text-transform:uppercase;">
                    <th style="padding:8px 10px;text-align:left;">Type</th>
                    <th style="padding:8px 10px;text-align:left;">Name</th>
                    <th style="padding:8px 10px;text-align:left;">Title / Role</th>
                    <th style="padding:8px 10px;text-align:left;">Location</th>
                    <th style="padding:8px 10px;text-align:left;">Salary</th>
                    <th style="padding:8px 10px;text-align:left;">Link</th>
                </tr>
            </thead>
            <tbody>{"".join(rows)}</tbody>
        </table>
        <div style="color:#585b70;font-size:11px;padding:6px 10px;">{len(prospects)} prospect(s) found</div>
    </div>"""


def render_server_status_html(statuses: list[dict[str, Any]]) -> str:
    if not statuses:
        return '<div style="color:#6b7280;font-size:13px;padding:10px;">Servers not started yet.</div>'
    cards = []
    for s in statuses:
        ok = s["status"] == "connected"
        label_color = "#22c55e" if ok else "#ef4444"
        label = "● connected" if ok else f"✗ {s.get('error','error')}"
        srv_color = s.get("color", "#6b7280")
        cards.append(f"""
        <div style="border-left:3px solid {srv_color};background:#1e1e2e;border-radius:6px;
                    padding:10px 14px;margin-bottom:8px;font-family:monospace;font-size:12px;color:#cdd6f4;">
            <div style="display:flex;justify-content:space-between;align-items:center;">
                <span style="font-weight:bold;color:{srv_color};">{s["name"]}</span>
                <span style="font-size:11px;background:#313244;border-radius:4px;padding:2px 7px;">{s["badge"]}</span>
            </div>
            <div style="color:#a6adc8;margin-top:4px;">{s["description"]}</div>
            <div style="color:#585b70;margin-top:3px;font-size:11px;">🏗 {s["architecture"]}</div>
            <div style="color:{label_color};margin-top:4px;font-size:11px;">{label}</div>
        </div>""")
    return '<div style="padding:4px;">' + "".join(cards) + "</div>"


# ---------------------------------------------------------------------------
# App
# ---------------------------------------------------------------------------

_EXAMPLE_SEARCHES = [
    ("Python backend jobs – remote", "Find remote Python backend / API developer job listings"),
    ("AI/ML roles – US", "Find machine learning engineer or AI researcher openings in the US"),
    ("B2B SaaS companies – seed/Series A", "Find early-stage B2B SaaS companies that could be sales leads"),
    ("YC companies hiring engineers", "Browse Y Combinator's work-at-a-startup page for engineering roles"),
]

CSS = """
.gradio-container { max-width: 1440px !important; }
footer { display: none !important; }
"""


def create_app() -> gr.Blocks:
    with gr.Blocks(title="LeadScout") as demo:

        gr.Markdown("# 🎯 LeadScout\n#### AI-powered job and lead prospector — powered by MCP")

        # shared state
        log_state = gr.State([])
        prospects_state = gr.State([])

        with gr.Row(equal_height=False):

            # ----------------------------------------------------------------
            # LEFT: search + chat
            # ----------------------------------------------------------------
            with gr.Column(scale=2):
                with gr.Group():
                    gr.Markdown("### Search")
                    target_input = gr.Textbox(
                        label="Target URL or site",
                        placeholder="https://jobs.lever.co/anthropic  or  'YC work at a startup page'",
                    )
                    query_input = gr.Textbox(
                        label="What to look for",
                        placeholder="Remote Python backend roles paying $120k+",
                        lines=2,
                    )
                    prospect_type = gr.Dropdown(
                        choices=["Any", "job", "company", "contact", "lead"],
                        value="Any",
                        label="Prospect type",
                    )
                    with gr.Row():
                        search_btn = gr.Button("▶  Start Search", variant="primary", scale=3)
                        new_session_btn = gr.Button("🗑  New Session", scale=1)

                status_box = gr.Textbox(
                    label="Status",
                    value="Click ▶ Start Search to begin.",
                    interactive=False,
                    lines=1,
                )

                gr.Markdown("### Follow-up")
                chatbot = gr.Chatbot(height=320)
                with gr.Row():
                    chat_input = gr.Textbox(placeholder="Ask a follow-up question…", label="", scale=4)
                    send_btn = gr.Button("Send", variant="secondary", scale=1)

                gr.Markdown("**Quick searches:**")
                for _label, _query in _EXAMPLE_SEARCHES:
                    gr.Button(_label, size="sm", variant="secondary").click(
                        fn=lambda q=_query: q,
                        inputs=[],
                        outputs=[query_input],
                    )

            # ----------------------------------------------------------------
            # RIGHT: activity + prospects + servers
            # ----------------------------------------------------------------
            with gr.Column(scale=3):
                with gr.Tabs():
                    with gr.Tab("📡 Live MCP Activity"):
                        activity_html = gr.HTML(render_activity_html([]))
                        with gr.Row():
                            refresh_activity_btn = gr.Button("↻ Refresh", size="sm")
                            clear_activity_btn = gr.Button("🗑 Clear", size="sm")

                    with gr.Tab("📋 Found Prospects"):
                        prospects_html = gr.HTML(render_prospects_html([]))
                        with gr.Row():
                            refresh_prospects_btn = gr.Button("↻ Refresh", size="sm")
                        with gr.Row():
                            export_csv_btn = gr.Button("📥 Export CSV", variant="secondary")
                            export_json_btn = gr.Button("📥 Export JSON", variant="secondary")
                        export_file = gr.File(label="Download export", visible=False, interactive=False)

                    with gr.Tab("🖥 Server Status"):
                        server_html = gr.HTML(render_server_status_html([]))

        # ----------------------------------------------------------------
        # Event handlers
        # ----------------------------------------------------------------

        async def initialize_and_search(
            target: str,
            query: str,
            p_type: str,
            history: list[dict],
            log: list[dict],
        ):
            if not target.strip() and not query.strip():
                yield history, render_activity_html(log), log, render_prospects_html([]), [], "⚠️ Enter a target URL or query.", render_server_status_html(manager.get_server_statuses()), gr.update()
                return

            # Initialize servers on first run
            if not manager.initialized:
                yield history, render_activity_html(log), log, render_prospects_html([]), [], "🔄 Starting MCP servers…", render_server_status_html([]), gr.update(visible=False)
                await manager.initialize()

            type_clause = f" Focus on '{p_type}' type prospects." if p_type != "Any" else ""
            target_clause = f" Target site: {target}." if target.strip() else ""
            prompt = f"Search for: {query}.{target_clause}{type_clause} Browse thoroughly, save every relevant find to the vault, then summarise what you found."

            history = history + [{"role": "user", "content": prompt}]
            yield (
                history,
                render_activity_html(log),
                log,
                render_prospects_html(manager.get_prospects()),
                manager.get_prospects(),
                "🔍 Agent is searching…",
                render_server_status_html(manager.get_server_statuses()),
                gr.update(visible=False),
            )

            try:
                response, _session_entries = await manager.run(prompt)
            except Exception as exc:
                response = f"❌ Error: {exc}"

            history = history + [{"role": "assistant", "content": response}]
            all_log = manager.get_all_activity()
            prospects = manager.get_prospects()
            n = len(prospects)
            yield (
                history,
                render_activity_html(all_log),
                all_log,
                render_prospects_html(prospects),
                prospects,
                f"✅ Done — {n} prospect(s) found.",
                render_server_status_html(manager.get_server_statuses()),
                gr.update(visible=False),
            )

        async def follow_up(
            message: str,
            history: list[dict],
            log: list[dict],
        ):
            if not message.strip():
                yield history, render_activity_html(log), log, render_prospects_html(manager.get_prospects()), manager.get_prospects(), "", gr.update(visible=False)
                return
            if not manager.initialized:
                history = history + [
                    {"role": "user", "content": message},
                    {"role": "assistant", "content": "⚠️ Run a search first to start the agent."},
                ]
                yield history, render_activity_html(log), log, render_prospects_html([]), [], "", gr.update(visible=False)
                return

            history = history + [{"role": "user", "content": message}]
            yield history, render_activity_html(log), log, render_prospects_html(manager.get_prospects()), manager.get_prospects(), "", gr.update(visible=False)

            try:
                response, _entries = await manager.run(message)
            except Exception as exc:
                response = f"❌ Error: {exc}"

            history = history + [{"role": "assistant", "content": response}]
            all_log = manager.get_all_activity()
            prospects = manager.get_prospects()
            yield history, render_activity_html(all_log), all_log, render_prospects_html(prospects), prospects, "", gr.update(visible=False)

        def new_session():
            manager.reset_session()
            return (
                [],
                render_activity_html([]),
                [],
                render_prospects_html([]),
                [],
                "Session cleared. Ready for a new search.",
                gr.update(visible=False),
            )

        def refresh_activity(log: list[dict]):
            latest = manager.get_all_activity()
            return render_activity_html(latest), latest

        def clear_activity():
            manager.clear_activity_log()
            return render_activity_html([]), []

        def refresh_prospects():
            p = manager.get_prospects()
            return render_prospects_html(p), p

        async def export(fmt: str):
            if not manager.initialized:
                return gr.update(visible=False)
            try:
                await manager.run(f"Export all prospects as {fmt} to the sandbox directory.")
            except Exception:
                pass
            ep = manager.get_latest_export()
            if ep and ep.exists():
                return gr.update(value=str(ep), visible=True, label=f"Download: {ep.name}")
            return gr.update(visible=False)

        # Wire search button
        search_outputs = [
            chatbot, activity_html, log_state,
            prospects_html, prospects_state,
            status_box, server_html, export_file,
        ]
        search_btn.click(
            fn=initialize_and_search,
            inputs=[target_input, query_input, prospect_type, chatbot, log_state],
            outputs=search_outputs,
        )

        # Wire follow-up
        followup_outputs = [
            chatbot, activity_html, log_state,
            prospects_html, prospects_state,
            chat_input, export_file,
        ]
        send_btn.click(fn=follow_up, inputs=[chat_input, chatbot, log_state], outputs=followup_outputs)
        chat_input.submit(fn=follow_up, inputs=[chat_input, chatbot, log_state], outputs=followup_outputs)

        # Wire utility buttons
        new_session_btn.click(
            fn=new_session,
            outputs=[chatbot, activity_html, log_state, prospects_html, prospects_state, status_box, export_file],
        )
        refresh_activity_btn.click(fn=refresh_activity, inputs=[log_state], outputs=[activity_html, log_state])
        clear_activity_btn.click(fn=clear_activity, outputs=[activity_html, log_state])
        refresh_prospects_btn.click(fn=refresh_prospects, outputs=[prospects_html, prospects_state])
        async def export_csv():
            return await export("csv")

        async def export_json():
            return await export("json")

        export_csv_btn.click(fn=export_csv, outputs=[export_file])
        export_json_btn.click(fn=export_json, outputs=[export_file])

    return demo


def main() -> None:
    from dotenv import load_dotenv
    load_dotenv()
    app = create_app()
    app.launch(
        server_name="0.0.0.0",
        server_port=7860,
        share=False,
        theme=gr.themes.Soft(primary_hue="green", secondary_hue="blue"),
        css=CSS,
    )


if __name__ == "__main__":
    main()
