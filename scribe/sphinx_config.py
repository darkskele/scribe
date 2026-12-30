"""The Sphinx configuration every repo's docs are built with, from scribe's schema. A repo holds no conf.py."""

from pathlib import Path

from scribe import schema

COLORS = {"milestone": "#E8EEF7", "req": "#E9F5E9", "claim": "#FBEFE3", "decision": "#EEEEEE"}
# The site's palette, light and dark. The theme's own names first, scribe's after.
FONTS = {
    "font-stack": "'IBM Plex Sans', 'Segoe UI', system-ui, sans-serif",
    "font-stack--monospace": "'IBM Plex Mono', 'Cascadia Code', Consolas, ui-monospace, monospace",
}
LIGHT = FONTS | {
    "color-background-primary": "#faf8fc",
    "color-background-secondary": "#f3eff8",
    "color-foreground-primary": "#16121c",
    "color-foreground-secondary": "#5f5870",
    "color-foreground-muted": "#6f6880",
    "color-background-border": "#e3dcec",
    "color-brand-primary": "#6b3fa0",
    "color-brand-content": "#6b3fa0",
    "color-brand-visited": "#6b3fa0",
    "color-code-background": "#f1ecf7",
    "scribe-surface": "#ffffff",
    "scribe-underway": "#b0431f",
    "scribe-underway-soft": "#f8e6de",
    "scribe-done": "#2f7a2e",
    "scribe-done-soft": "#e2f1e1",
}
DARK = {
    "color-background-primary": "#141118",
    "color-background-secondary": "#1a161f",
    "color-foreground-primary": "#f3eff8",
    "color-foreground-secondary": "#b3aac2",
    "color-foreground-muted": "#9d94ad",
    "color-background-border": "#332c3d",
    "color-brand-primary": "#b48ce6",
    "color-brand-content": "#b48ce6",
    "color-brand-visited": "#b48ce6",
    "color-code-background": "#1e1925",
    "scribe-surface": "#1e1925",
    "scribe-underway": "#f09a75",
    "scribe-underway-soft": "#43251a",
    "scribe-done": "#7fcf7d",
    "scribe-done-soft": "#1d3a1d",
}
STATIC = Path(__file__).parent / "static"


def config(repo: str, site: bool = False) -> dict:
    """The configuration for reading a repo's docs, or with `site` for building its site."""
    c = {
        "project": repo,
        "copyright": "",
        "extensions": ["myst_parser", "sphinx_needs", "sphinx_design", "scribe.sphinx_ext"],
        "scribe_site": site,
        "html_theme": "furo",
        "html_title": repo,
        "html_static_path": [str(STATIC)],
        "html_css_files": ["scribe.css"],
        "html_theme_options": {"light_css_variables": LIGHT, "dark_css_variables": DARK},
        "html_show_sphinx": False,
        "html_show_copyright": False,
        "html_show_sourcelink": False,
        "html_copy_source": False,
        "exclude_patterns": [p for f in schema.OLD for p in (f, f"**/{f}")],
        "myst_enable_extensions": ["colon_fence"],
        "needs_id_required": True,
        # scribe checks IDs against the page they sit on, with its own messages.
        "needs_id_regex": r".*",
        "needs_types": [
            {
                "directive": d,
                "title": schema.TITLES[d].capitalize(),
                "prefix": "",
                "color": COLORS[d],
                "style": "node",
            }
            for d in schema.TYPES
        ],
        "needs_links": {"refines": {"incoming": "refined by", "outgoing": "refines"}},
        "needs_build_json": True,
    }
    if site:
        # Decisions are the agents', read from the docs, not shown to visitors.
        c["exclude_patterns"] += [f"{schema.LEDGER}.md", f"**/{schema.LEDGER}.md"]
        # needs.json and the schema report carry the time they were made. The export is its own command.
        c["needs_build_json"] = False
        c["needs_schema_validation_enabled"] = False
    return c
