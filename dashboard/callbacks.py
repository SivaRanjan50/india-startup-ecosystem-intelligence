import json
from time import perf_counter
from functools import wraps, lru_cache


def profile_render_callback(func):
    """Measure callback execution, excluding Dash response serialization."""
    @wraps(func)
    def wrapped(*args, **kwargs):
        started = perf_counter()
        page = args[0] if args else kwargs.get("active_page")
        trigger = ctx.triggered_id
        try:
            return func(*args, **kwargs)
        finally:
            print(f"[PROFILE] page={page or 'overview'} trigger={trigger} callback_total={(perf_counter()-started)*1000:.2f} ms", flush=True)
    return wrapped


def profile_stage(label, func, *args, **kwargs):
    started = perf_counter()
    try:
        return func(*args, **kwargs)
    finally:
        print(f"[PROFILE] {label}={(perf_counter()-started)*1000:.2f} ms", flush=True)



from dash import html, dcc, Input, Output, State, ctx, no_update, Patch
from dash.exceptions import PreventUpdate

import dash_bootstrap_components as dbc
import plotly.graph_objects as go
import pandas as pd

from components.performance_explorer import register_performance_explorer
from layout import ALL_PAGES
from views.recognition import create_recognition_page, select_recognition_rows, RECOGNITION_COLUMNS
from data import get_recognition_data
from views.growth import create_growth_page, select_growth_rows, GROWTH_COLUMNS
from data import get_growth_trends_data
from views.overview import create_overview_page
from views.documentation import create_documentation_page

from data import get_filtered_dashboard_data, get_dataset_version, clear_dashboard_cache
from views.geography import create_geography_page
from data import get_industry_sector_data, get_lifecycle_data
from views.lifecycle import create_lifecycle_page, MODES, maturity_matrix, table_payload
from views.industry import (create_industry_page, universe, spotlight, sankey, explorer,
                            matrix, sector_concentration)


# =========================================================
# 1. DESIGN CONFIGURATION
# =========================================================

CYAN = "#22D3EE"
TEAL = "#2DD4BF"
VIOLET = "#A78BFA"
AMBER = "#FBBF24"
RED = "#FB7185"

TEXT = "#F0F9FF"
MUTED = "#9FB3C8"
GRID = "rgba(159,179,200,0.12)"


# =========================================================
# 2. PAGE CONFIGURATION
# =========================================================

PAGE_IDS = [
    value for label, value, icon in ALL_PAGES
]

PAGE_DETAILS = {

    "overview": (
        "India Startup Intelligence",
        "Startup Recognition • Growth Trends • Ecosystem Insights"
    ),

    "geography": (
        "Geographical Analysis",
        "Explore startup distribution across Indian states and cities."
    ),

    "industry": (
        "Industry & Sector Analysis",
        "Explore industry performance and sector-level recognition patterns."
    ),

    "lifecycle": (
        "Startup Lifecycle",
        "Understand startup age and incorporation timing."
    ),

    "risk": (
        "Recognition Status Analysis",
        "Explore approval, cancellation and expiry patterns."
    ),

    "trends": (
        "Growth & Trends",
        "Analyse yearly startup recognition and ecosystem growth."
    ),

    "documentation": (
        "Project Documentation",
        "End-to-end technical implementation and project methodology."
    ),

    # "portfolio": (
    #     "Professional Portfolio",
    #     "Professional experience, technical expertise and featured projects."
    # )
}

PAGE_BREADCRUMBS = {

    "overview":
        "INTELLIGENCE PLATFORM / EXECUTIVE OVERVIEW",

    "geography":
        "INTELLIGENCE PLATFORM / GEOGRAPHY",

    "industry":
        "INTELLIGENCE PLATFORM / INDUSTRIES",

    "lifecycle":
        "INTELLIGENCE PLATFORM / LIFECYCLE",

    "risk":
        "INTELLIGENCE PLATFORM / RECOGNITION",

    "trends":
        "INTELLIGENCE PLATFORM / GROWTH",

    "documentation":
        "PROJECT RESOURCES / DOCUMENTATION",

    # "portfolio":
    #     "PROFESSIONAL PROFILE / PORTFOLIO"
}

# =========================================================
# 3. SAFE NUMERIC CONVERSION
# =========================================================

def safe_int(value):

    return 0 if pd.isna(value) else int(value)


def safe_percentage(value):

    if pd.isna(value):
        return "N/A"

    return f"{float(value):.2f}%"


# =========================================================
# 4. REUSABLE KPI CARD
# =========================================================

def create_kpi_card(
    title,
    value,
    description,
    icon,
    color
):

    return dbc.Card(

        dbc.CardBody([

            html.Div(
                [
                    html.Span(
                        title,
                        className="kpi-label"
                    ),

                    html.I(
                        className=f"bi {icon} kpi-icon"
                    )
                ],

                className=(
                    "d-flex justify-content-between "
                    "align-items-center mb-3"
                )
            ),

            html.H2(
                value,
                className="kpi-value mb-2"
            ),

            html.P(
                description,
                className="kpi-description mb-0"
            )
        ]),

        className="kpi-card glass-panel h-100",

        style={
            "--accent-color": color,
            "borderTop": f"3px solid {color}"
        }
    )


# =========================================================
# 5. COMMON PLOTLY CHART THEME
# =========================================================

def apply_chart_theme(fig, height=340):

    fig.update_layout(

        template="plotly_dark",

        paper_bgcolor="rgba(0,0,0,0)",

        plot_bgcolor="rgba(0,0,0,0)",

        font=dict(
            family="Segoe UI, Arial, sans-serif",
            color=TEXT,
            size=11
        ),

        height=height,

        margin=dict(
            l=20,
            r=20,
            t=25,
            b=35
        ),

        hoverlabel=dict(
            bgcolor="#142238",
            bordercolor=CYAN,
            font_color=TEXT
        ),

        legend=dict(
            font=dict(color=MUTED)
        )
    )

    return fig


# =========================================================
# 6. EMPTY CHART
# =========================================================

def create_empty_chart(
    message="No matching records"
):

    fig = go.Figure()

    fig.add_annotation(

        text=message,

        x=0.5,
        y=0.5,

        xref="paper",
        yref="paper",

        showarrow=False,

        font=dict(
            size=15,
            color=MUTED
        )
    )

    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)

    return apply_chart_theme(fig)


# =========================================================
# 7. REUSABLE CHART CARD
# =========================================================


def create_chart_card(
    title,
    subtitle,
    figure,
    chart_id
):

    chart_height = (
        400
        if chart_id in [
            "state-ranking-chart",
            "industry-ranking-chart"
        ]
        else 340
    )

    return dbc.Card(

        dbc.CardBody([

            html.H5(
                title,
                className="chart-title"
            ),

            html.P(
                subtitle,
                className="chart-subtitle"
            ),

            dcc.Graph(

                id=chart_id,

                figure=figure,

                config={
                    "displayModeBar": False,
                    "responsive": True
                },

                responsive=True,

                style={
                    "height": f"{chart_height}px",
                    "width": "100%"
                },

                className="dashboard-chart"
            )
        ]),

        className="chart-card glass-panel h-100"
    )

# =========================================================
# 8. YEARLY RECOGNITION TREND
# =========================================================

def create_yearly_chart(df):

    if df.empty:
        return create_empty_chart()

    df = df.sort_values(
        "recognition_financial_year"
    )

    year_labels = [

        f"{year}*" if year == "2026-27" else year

        for year in df["recognition_financial_year"]
    ]

    fig = go.Figure(

        go.Scatter(

            x=year_labels,

            y=df["total_startups"],

            mode="lines+markers",

            line=dict(
                color=CYAN,
                width=3
            ),

            marker=dict(
                size=8,
                color=CYAN
            ),

            fill="tozeroy",

            fillcolor="rgba(34,211,238,0.12)",

            hovertemplate=(
                "<b>%{x}</b><br>"
                "Startup records: %{y:,}"
                "<extra></extra>"
            )
        )
    )

    apply_chart_theme(fig)

    fig.update_xaxes(
        showgrid=False,
        type="category"
    )

    fig.update_yaxes(
        title="Startup records",
        gridcolor=GRID,
        rangemode="tozero"
    )

    return fig


# =========================================================
# 9. RECOGNITION STATUS DONUT
# =========================================================

def create_status_chart(overview):

    values = [
        safe_int(overview["approved_startups"]),
        safe_int(overview["cancelled_startups"]),
        safe_int(overview["expired_startups"])
    ]

    total = sum(values)

    if total == 0:
        return create_empty_chart()

    fig = go.Figure(

        go.Pie(

            labels=[
                "Approved",
                "Cancelled",
                "Expired"
            ],

            values=values,

            hole=0.72,

            sort=False,

            marker=dict(
                colors=[TEAL, AMBER, RED],
                line=dict(
                    color="#101B2D",
                    width=3
                )
            ),

            textinfo="none",

            hovertemplate=(
                "<b>%{label}</b><br>"
                "Records: %{value:,}<br>"
                "Share: %{percent}"
                "<extra></extra>"
            )
        )
    )

    apply_chart_theme(fig)

    fig.update_layout(

        legend=dict(
            orientation="h",
            x=0.5,
            xanchor="center",
            y=-0.08
        ),

        annotations=[

            dict(
                text=f"{total:,}",
                x=0.5,
                y=0.53,
                showarrow=False,
                font=dict(
                    size=25,
                    color=TEXT
                )
            ),

            dict(
                text="TOTAL RECORDS",
                x=0.5,
                y=0.43,
                showarrow=False,
                font=dict(
                    size=10,
                    color=MUTED
                )
            )
        ]
    )

    return fig


# =========================================================
# 10. REUSABLE RANKING CHART
# =========================================================

def create_ranking_chart(
    df,
    category,
    colorscale
):

    if df.empty:
        return create_empty_chart()

    chart_data = (

        df.sort_values(
            "total_startups",
            ascending=False
        )

        .head(10)

        .sort_values(
            "total_startups",
            ascending=True
        )
    )

    fig = go.Figure(

        go.Bar(

            x=chart_data["total_startups"],

            y=chart_data[category],

            orientation="h",

            marker=dict(

                color=chart_data["total_startups"],

                colorscale=colorscale,

                showscale=False
            ),

            hovertemplate=(
                "<b>%{y}</b><br>"
                "Startup records: %{x:,}"
                "<extra></extra>"
            )
        )
    )

    apply_chart_theme(fig, height=400)

    fig.update_xaxes(
        title="Startup records",
        gridcolor=GRID,
        rangemode="tozero"
    )

    fig.update_yaxes(
        showgrid=False,
        automargin=True
    )

    return fig


# =========================================================
# 11. EXECUTIVE OVERVIEW PAGE
# =========================================================



# =========================================================
# 12. TEMPORARY PAGE PLACEHOLDERS
# =========================================================

def create_placeholder_page(page):

    title, description = PAGE_DETAILS.get(
        page,
        PAGE_DETAILS["overview"]
    )

    icons = {
        "geography": "bi-geo-alt",
        "industry": "bi-buildings",
        "lifecycle": "bi-diagram-3",
        "risk": "bi-shield-check",
        "trends": "bi-graph-up-arrow",
        "documentation": "bi-journal-code",
        # "portfolio": "bi-person-vcard"
    }

    return dbc.Card(

        dbc.CardBody([

            html.I(
                className=(
                    f"bi {icons.get(page, 'bi-grid')} "
                    "placeholder-icon"
                )
            ),

            html.H3(
                title,
                className="mt-3"
            ),

            html.P(
                description,
                className="text-secondary"
            ),

            dbc.Badge(
                "Implementation Pending",
                color="info",
                pill=True
            )

        ], className="text-center p-5"),

        className="glass-panel section-placeholder"
    )


# =========================================================
# 13. REGISTER APPLICATION CALLBACKS
# =========================================================

def patch_geography_page(page):
    """Update existing component properties without replacing page children."""
    targets = {
        "geo-empty-alert": ("is_open",),
        "geo-spotlight": ("children",),
        "geo-state-table": ("columns", "style_data_conditional", "style_cell_conditional", "sort_by"),
        "geo-table-source": ("data",),
        "india-choropleth": ("figure",),
        "geo-benchmark-subtitle": ("children",),
    }
    for name in ("states", "leader", "total", "share"):
        targets[f"geo-kpi-{name}"] = ("children",)
        targets[f"geo-kpi-{name}-description"] = ("children",)
    for name in ("state-ranking", "benchmark", "city-ranking", "status-composition"):
        targets[f"geo-{name}"] = ("figure",)
    patch = Patch()
    found = set()

    def walk(component, path):
        if not hasattr(component, "to_plotly_json"):
            return
        props = component.to_plotly_json()["props"]
        component_id = props.get("id")
        if component_id in targets:
            found.add(component_id)
            for prop in targets[component_id]:
                # Assignment must be made on the parent Patch location.
                parent = patch
                for part in path + ["props"]:
                    parent = parent[part]
                parent[prop] = 0 if prop == "page_current" else props[prop]
            return
        children = props.get("children")
        if isinstance(children, (list, tuple)):
            for index, child in enumerate(children):
                walk(child, path + ["props", "children", index])
        else:
            walk(children, path + ["props", "children"])

    walk(page, [])
    if found != set(targets):
        return page
    return patch


def patch_industry_page(page, local_only=False, table_only=False, sector_only=False):
    """Patch stable component properties, preserving the existing page."""
    targets = {
        "ind-selection": ("options", "value", "disabled"),
        "ind-universe": ("figure", "clickData"),
        "ind-matrix": ("figure", "clickData"),
        "ind-spotlight-body": ("children",),
        "ind-sankey": ("figure",),
        "ind-empty-alert": ("is_open",),
        "ind-insights": ("children",),
        "ind-table-source": ("data",),
        "ind-sector-summary": ("children",),
        "ind-performance-table": ("columns", "style_cell_conditional", "style_data_conditional", "sort_by"),
    }
    for name in ("industries", "sectors", "leader", "share"):
        for suffix in ("", "-description"):
            targets[f"ind-kpi-{name}{suffix}"] = ("children",)
    for name in ("matrix", "sectors", "composition", "outliers"):
        targets[f"ind-{name}"] = ("figure",)
    if sector_only:
        targets = {k: targets[k] for k in ("ind-sectors", "ind-sector-summary")}
    elif table_only:
        targets = {k: targets[k] for k in ("ind-performance-table", "ind-table-source")}
    elif local_only:
        targets = {k: targets[k] for k in ("ind-selection", "ind-universe", "ind-spotlight-body", "ind-sankey", "ind-matrix")}
    patch = Patch()
    found = set()
    defaults = {"clickData": None, "page_current": 0, "filter_query": "", "sort_by": []}
    def walk(component, path):
        if not hasattr(component, "to_plotly_json"):
            return
        props = component.to_plotly_json()["props"]
        cid = props.get("id")
        if cid in targets:
            found.add(cid)
            parent = patch
            for part in path + ["props"]:
                parent = parent[part]
            for prop in targets[cid]:
                parent[prop] = defaults[prop] if prop in defaults else props[prop]
            return
        children = props.get("children")
        if isinstance(children, (list, tuple)):
            for index, child in enumerate(children):
                walk(child, path + ["props", "children", index])
        else:
            walk(children, path + ["props", "children"])
    walk(page, [])
    return patch if found == set(targets) else page


def patch_lifecycle_page(page, mode=None):
    """Update stable Lifecycle properties; retain the mounted page."""
    targets = {
        "life-empty": ("children",),
        "life-maturity-value": ("children",),
        "life-maturity-detail": ("children",),
        "life-insights": ("children",),
        "life-matrix-mode": ("options", "value"),
        "life-table-source": ("data",),
        "life-performance-table": ("columns", "style_cell_conditional", "style_data_conditional", "sort_by"),
    }
    for name in ("ring", "stages", "ages", "status", "matrix", "incorporation", "recognition"):
        targets[f"life-{name}"] = ("figure",)
    for name in ("total", "age", "stage", "same"):
        for suffix in ("", "-description"):
            targets[f"life-kpi-{name}{suffix}"] = ("children",)
    if mode == "matrix":
        targets = {"life-matrix": ("figure",)}
    elif mode == "table":
        targets = {k: targets[k] for k in ("life-performance-table", "life-table-source")}
    patch = Patch()
    found = set()
    defaults = {"page_current": 0, "filter_query": "", "sort_by": []}
    def walk(component, path):
        if not hasattr(component, "to_plotly_json"):
            return
        props = component.to_plotly_json()["props"]
        cid = props.get("id")
        if cid in targets:
            found.add(cid)
            parent = patch
            for part in path + ["props"]:
                parent = parent[part]
            for prop in targets[cid]:
                parent[prop] = defaults[prop] if prop in defaults else props.get(prop)
            return
        children = props.get("children")
        if isinstance(children, (list, tuple)):
            for index, child in enumerate(children):
                walk(child, path + ["props", "children", index])
        else:
            walk(children, path + ["props", "children"])
    walk(page, [])
    return patch if found == set(targets) else page


@lru_cache(maxsize=8)
def _cached_navigation_page(page, financial_year, state, industry, status, dataset_version, map_metric="total_startups"):
    """Cache full default page layouts only; never cache patches or error alerts."""
    filters = dict(financial_year=financial_year, state=state, industry=industry, status=status)
    if page == "overview":
        data = profile_stage("overview.data", get_filtered_dashboard_data, filters)
        return profile_stage("overview.build", create_overview_page, data, filters=filters)
    if page == "geography":
        return _cached_geography_page(financial_year, state, industry, status, dataset_version, map_metric)
    if page == "industry":
        return _cached_industry_page(financial_year, state, industry, status,
                                     "industries", "named", dataset_version)
    if page == "lifecycle":
        return _cached_lifecycle_page(financial_year, state, industry, status,
                                      "volume", "ages", dataset_version)
    if page == "risk":
        return profile_stage("risk.data_and_build", create_recognition_page, filters)
    if page == "trends":
        return profile_stage("trends.data_and_build", create_growth_page, filters)
    raise ValueError(f"Unsupported analytical page: {page}")


@lru_cache(maxsize=4)
def _cached_geography_page(financial_year, state, industry, status, dataset_version, map_metric="total_startups"):
    """Cache read-only geographical layouts by cohort, dataset version and map metric."""
    filters = dict(financial_year=financial_year, state=state, industry=industry, status=status)
    return profile_stage("geography.data_and_build", create_geography_page, filters, map_metric=map_metric)


@lru_cache(maxsize=4)
def _cached_lifecycle_page(financial_year, state, industry, status,
                           matrix_mode, table_mode, dataset_version):
    """Bounded cache of read-only Lifecycle layouts, keyed by cohort and modes."""
    filters = dict(financial_year=financial_year, state=state, industry=industry, status=status)
    data = profile_stage("lifecycle.data", get_lifecycle_data, filters)
    return profile_stage("lifecycle.build", create_lifecycle_page, filters, data=data,
                         matrix_mode=matrix_mode, table_mode=table_mode)


@lru_cache(maxsize=4)
def _cached_industry_page(financial_year, state, industry, status,
                          table_mode, sector_mode, dataset_version):
    """Cache complete read-only Industry layouts with default cohort leader."""
    filters = dict(financial_year=financial_year, state=state, industry=industry, status=status)
    data = profile_stage("industry.data", get_industry_sector_data, filters)
    names = set(data["industries"]["industry"])
    leader = data["summary"].iloc[0]["leading_industry"] if names else None
    return profile_stage("industry.build", create_industry_page, filters, data=data,
                         selection=leader, table_mode=table_mode, sector_mode=sector_mode)


@lru_cache(maxsize=8)
def _cached_industry_selection(financial_year, state, industry, status, selection, dataset_version):
    """Cache read-only selection components for one filtered dataset version."""
    filters = dict(financial_year=financial_year, state=state, industry=industry, status=status)
    data = get_industry_sector_data(filters)
    industries = data["industries"]
    pairs = data["industry_sector"]
    benchmark = data["benchmark"].iloc[0].national_approval_percentage
    status_selected = bool(data["summary"].iloc[0].status_selected)
    return (
        profile_stage("industry.selection_universe", universe, industries, selection),
        profile_stage("industry.selection_spotlight", spotlight, industries, pairs, selection, benchmark),
        profile_stage("industry.selection_sankey", sankey, pairs, selection),
        profile_stage("industry.selection_matrix", matrix, industries, benchmark, status_selected, selection),
    )


def clear_navigation_cache():
    _cached_navigation_page.cache_clear()
    _cached_geography_page.cache_clear()
    _cached_lifecycle_page.cache_clear()
    _cached_industry_selection.cache_clear()
    _cached_industry_page.cache_clear()


def invalidate_dataset_caches():
    """Call after committed refresh, with requests paused, in the serving process."""
    clear_dashboard_cache()
    clear_navigation_cache()
    return get_dataset_version()


def register_callbacks(app):
    register_performance_explorer(app, "geo", "geo-state-table", "geography", "state_performance.csv")
    register_performance_explorer(app, "ind", "ind-performance-table", "industry", "industry_sector_performance.csv")
    register_performance_explorer(app, "life", "life-performance-table", "lifecycle", "lifecycle_performance.csv")


    # -----------------------------------------------------
    # CALLBACK 2: PAGE NAVIGATION
    # -----------------------------------------------------

    # Browser-side navigation: no server request for sidebar clicks.
    app.clientside_callback(
        """
        function(...args) {
            const current = args[args.length - 1];
            const context = window.dash_clientside.callback_context;
            const trigger = context.triggered_id;
            const pages = __PAGE_IDS__;
            if (typeof trigger !== "string" || !trigger.startsWith("nav-")) {
                return window.dash_clientside.no_update;
            }
            const selected = trigger.slice(4);
            const index = pages.indexOf(selected);
            if (index < 0 || !args[index] || selected === current) {
                return window.dash_clientside.no_update;
            }
            return selected;
        }
        """.replace("__PAGE_IDS__", json.dumps(PAGE_IDS)),
        Output("active-page", "data"),
        [Input(f"nav-{page}", "n_clicks") for page in PAGE_IDS],
        State("active-page", "data"),
        prevent_initial_call=True,
    )

    # Retain the native Plotly map mode locally, with no server request.
    app.clientside_callback(
        """
        function(restyleData, activePage, currentMode) {
            const noUpdate = window.dash_clientside.no_update;
            if (activePage !== "geography" || !Array.isArray(restyleData)) {
                return noUpdate;
            }
            const [edits, indices] = restyleData;
            if (!edits || !Array.isArray(indices) || !indices.includes(1)) {
                return noUpdate;
            }
            let title = edits["colorbar.title.text"];
            if (Array.isArray(title)) {
                title = title[indices.indexOf(1)];
            }
            const metric = title === "Approval %" ? "approval_percentage"
                         : title === "Records" ? "total_startups" : null;
            return metric && metric !== currentMode ? metric : noUpdate;
        }
        """,
        Output("geo-map-mode", "data"),
        Input("india-choropleth", "restyleData", allow_optional=True),
        State("active-page", "data"),
        State("geo-map-mode", "data"),
        prevent_initial_call=True,
    )

    # Browser-side sidebar highlighting.
    app.clientside_callback(
        """
        function(activePage) {
            const pages = __PAGE_IDS__;
            const page = pages.includes(activePage) ? activePage : "overview";
            return pages.map(id => id === page);
        }
        """.replace("__PAGE_IDS__", json.dumps(PAGE_IDS)),
        [Output(f"nav-{page}", "active") for page in PAGE_IDS],
        Input("active-page", "data"),
    )

    # Browser-side header and global filter visibility.
    app.clientside_callback(
        """
        function(activePage) {
            const details = __PAGE_DETAILS__;
            const breadcrumbs = __PAGE_BREADCRUMBS__;
            const page = Object.prototype.hasOwnProperty.call(details, activePage)
                ? activePage : "overview";
            const hide = page === "documentation";
            return [details[page][0], details[page][1], breadcrumbs[page],
                    hide ? {display: "none"} : {}];
        }
        """.replace("__PAGE_DETAILS__", json.dumps(PAGE_DETAILS))
           .replace("__PAGE_BREADCRUMBS__", json.dumps(PAGE_BREADCRUMBS)),
        Output("dashboard-title", "children"),
        Output("dashboard-subtitle", "children"),
        Output("dashboard-breadcrumb", "children"),
        Output("global-filter-panel", "style"),
        Input("active-page", "data"),
    )


    # -----------------------------------------------------
    # CALLBACK 4: RESET FILTERS
    # -----------------------------------------------------

    @app.callback(

        Output("filter-financial-year", "value"),

        Output("filter-state", "value"),

        Output("filter-industry", "value"),

        Output("filter-status", "value"),

        Input("reset-filters", "n_clicks"),
        Input("india-choropleth", "clickData", allow_optional=True),
        State("active-page", "data"),
        State("filter-state", "value"),
        State("filter-state", "options"),

        prevent_initial_call=True
    )

    def reset_filters(n_clicks, click_data, active_page, current_state, state_options):

        if ctx.triggered_id == "india-choropleth":
            if active_page != "geography" or not click_data:
                raise PreventUpdate
            point = (click_data.get("points") or [{}])[0]
            custom = point.get("customdata")
            if point.get("curveNumber") != 1 or not custom:
                raise PreventUpdate
            selected = custom[0]

            # Validate selected state

            valid_states = {
                option["value"]
                for option in (state_options or [])
            }

            if selected not in valid_states:
                raise PreventUpdate

            # Toggle off the currently selected state

            if selected == current_state:

                return (
                    no_update,
                    "__ALL__",
                    no_update,
                    no_update
                )

            # Select a new state

            return (
                no_update,
                selected,
                no_update,
                no_update
            )

        if ctx.triggered_id != "reset-filters" or not n_clicks:
            raise PreventUpdate

        return (
            "__ALL__",
            "__ALL__",
            "__ALL__",
            "__ALL__"
        )




    
    # -----------------------------------------------------
    # CALLBACK 5: DYNAMIC PAGE RENDERING
    # -----------------------------------------------------

    @app.callback(

        Output("page-content", "children"),

        Input("active-page", "data"),

        Input("filter-financial-year", "value"),

        Input("filter-state", "value"),

        Input("filter-industry", "value"),

        Input("filter-status", "value"),
        Input("ind-selection", "value", allow_optional=True),
        Input("ind-universe", "clickData", allow_optional=True),
        Input("ind-matrix", "clickData", allow_optional=True),
        Input("ind-table-mode", "value", allow_optional=True),
        Input("ind-sector-mode", "value", allow_optional=True),
        Input("life-matrix-mode", "value", allow_optional=True),
        Input("life-table-mode", "value", allow_optional=True),
        State("lifecycle-page-root", "id", allow_optional=True),
        State("industry-page-root", "id", allow_optional=True),
        State("geography-page-root", "id", allow_optional=True),
        State("geo-map-mode", "data")
    )

    @profile_render_callback
    def render_page(
        active_page,
        financial_year,
        state,
        industry,
        status,
        ind_selection,
        ind_click,
        matrix_click,
        ind_mode,
        ind_sector_mode,
        life_matrix_mode,
        life_table_mode,
        lifecycle_root,
        industry_root,
        geography_root,
        geo_map_mode="total_startups"
    ):

        active_page = active_page if active_page in PAGE_IDS else "overview"
        local_ids = {"ind-selection", "ind-universe", "ind-matrix", "ind-table-mode", "ind-sector-mode"}
        life_ids = {"life-matrix-mode", "life-table-mode"}
        if ctx.triggered_id in life_ids and (active_page != "lifecycle" or lifecycle_root != "lifecycle-page-root"):
            raise PreventUpdate
        if ctx.triggered_id in local_ids and active_page != "industry":
            raise PreventUpdate
        if (ctx.triggered_id == "ind-universe" and not ind_click) or (ctx.triggered_id == "ind-matrix" and not matrix_click):
            raise PreventUpdate


        # Currently implemented analytical pages

        implemented_pages = (
            "overview",
            "geography",
            "industry",
            "lifecycle",
            "risk",
            "trends"
        )


        # Handle pages that are not implemented yet

        if active_page not in implemented_pages:

            if ctx.triggered_id in (

                "filter-financial-year",
                "filter-state",
                "filter-industry",
                "filter-status"
            ):

                raise PreventUpdate

            if active_page == "documentation":
                return create_documentation_page()

            return create_placeholder_page(
                active_page
            )


        # Load only the active analytical page

        try:

            filters = {

                "financial_year": financial_year,

                "state": state,

                "industry": industry,

                "status": status
            }


            # Normalize global filter values

            filters = {

                key: None
                if value in (None, "", "__ALL__")
                else value

                for key, value in filters.items()
            }


            # Approval rates are meaningful only with All statuses.
            # Retain the preference in the session store even while it is unavailable.
            map_metric = (
                "approval_percentage"
                if active_page == "geography"
                and filters["status"] is None
                and geo_map_mode == "approval_percentage"
                else "total_startups"
            )

            # Cache only initial loads and pure navigation, not local interactions.
            if ctx.triggered_id is None or set(ctx.triggered_prop_ids) == {"active-page.data"}:
                page = profile_stage(f"{active_page}.navigation_cache", _cached_navigation_page,
                                     active_page, filters["financial_year"], filters["state"],
                                     filters["industry"], filters["status"], get_dataset_version(),
                                     *((map_metric,) if active_page == "geography" else ()))
                after = _cached_navigation_page.cache_info()
                print(f"[PAGE CACHE] page={active_page} hits={after.hits} misses={after.misses} "
                      f"entries={after.currsize}/{after.maxsize}", flush=True)
                return page

            # Executive Overview

            if active_page == "overview":

                data = profile_stage("overview.data", get_filtered_dashboard_data, 
                    filters
                )

                return profile_stage("overview.build", create_overview_page, data, filters=filters)


            # Geographical Analysis

            if active_page == "geography":

                page = profile_stage("geography.filtered_page_cache", _cached_geography_page,
                                     filters["financial_year"], filters["state"],
                                     filters["industry"], filters["status"], get_dataset_version(),
                                     map_metric)
                info = _cached_geography_page.cache_info()
                print(f"[GEOGRAPHY PAGE CACHE] hits={info.hits} misses={info.misses} "
                      f"entries={info.currsize}/{info.maxsize}", flush=True)
                if (geography_root == "geography-page-root"
                        and "active-page.data" not in ctx.triggered_prop_ids
                        and ctx.triggered_id is not None):
                    return profile_stage("geography.patch", patch_geography_page, page)
                return page


            if active_page == "industry":
                existing = industry_root == "industry-page-root" and "active-page.data" not in ctx.triggered_prop_ids
                mode = ind_mode if existing and ind_mode in ("industries", "sectors", "industry_sector") else "industries"
                sector_mode = ind_sector_mode if existing and ind_sector_mode in ("all", "named") else "named"
                global_changed = any(k in ctx.triggered_prop_ids for k in (
                    "filter-financial-year.value", "filter-state.value",
                    "filter-industry.value", "filter-status.value"))
                if global_changed:
                    page = profile_stage("industry.filtered_page_cache", _cached_industry_page,
                                         filters["financial_year"], filters["state"],
                                         filters["industry"], filters["status"],
                                         mode, sector_mode, get_dataset_version())
                    info = _cached_industry_page.cache_info()
                    print(f"[INDUSTRY PAGE CACHE] hits={info.hits} misses={info.misses} entries={info.currsize}/{info.maxsize}", flush=True)
                    if existing:
                        return profile_stage("industry.patch", patch_industry_page, page)
                    return page
                data = profile_stage("industry.data", get_industry_sector_data, filters)
                names = set(data["industries"]["industry"])
                leader = data["summary"].iloc[0]["leading_industry"] if names else None
                selection = ind_selection if existing and ind_selection in names else leader
                local = existing and ctx.triggered_id in local_ids
                if existing and not local:
                    selection = leader
                if local and ctx.triggered_id in ("ind-universe", "ind-matrix"):
                    clicked = matrix_click if ctx.triggered_id == "ind-matrix" else ind_click
                    point = (clicked.get("points") or [{}])[0]
                    custom = point.get("customdata")
                    if not custom or custom[0] not in names:
                        return no_update
                    selection = leader if custom[0] == selection else custom[0]
                # Only patch mounted components for a single local interaction.
                if local and not global_changed and len(ctx.triggered_prop_ids) == 1:
                    patch = Patch()
                    root = patch["props"]["children"]
                    def card_body(row_index, col_index):
                        return root[row_index]["props"]["children"][col_index]["props"]["children"]["props"]["children"]["props"]
                    if ctx.triggered_id == "ind-sector-mode":
                        card_body(4, 1)["children"][3]["props"]["figure"] = profile_stage(
                            "industry.sector_only", sector_concentration, data["sectors"], sector_mode)
                        return patch
                    if ctx.triggered_id == "ind-table-mode":
                        table = profile_stage("industry.table_only", explorer, data[mode])
                        children = table.to_plotly_json()["props"]["children"]
                        source = children[0].to_plotly_json()["props"]
                        props = children[4].to_plotly_json()["props"]
                        body = root[7]["props"]["children"]["props"]["children"]
                        target = body[3]["props"]["children"]["props"]["children"]
                        target[0]["props"]["data"] = source["data"]
                        for key in ("columns", "style_cell_conditional", "style_data_conditional", "sort_by"):
                            target[4]["props"][key] = props[key]
                        return patch
                    figures = profile_stage(
                        "industry.selection_cache", _cached_industry_selection,
                        filters["financial_year"], filters["state"], filters["industry"],
                        filters["status"], selection, get_dataset_version())
                    info = _cached_industry_selection.cache_info()
                    print(f"[INDUSTRY SELECTION CACHE] hits={info.hits} misses={info.misses} entries={info.currsize}/{info.maxsize}", flush=True)
                    universe_fig, spotlight_body, sankey_fig, matrix_fig = figures
                    body = card_body(2, 0)["children"]
                    body[2]["props"]["value"] = selection
                    body[3]["props"]["figure"] = universe_fig
                    body[3]["props"]["clickData"] = None
                    card_body(2, 1)["children"] = spotlight_body
                    card_body(3, 0)["children"][2]["props"]["figure"] = sankey_fig
                    matrix_props = card_body(4, 0)["children"][2]["props"]
                    matrix_props["figure"] = matrix_fig
                    matrix_props["clickData"] = None
                    return patch
                page = profile_stage("industry.build", create_industry_page, filters, data=data, selection=selection, table_mode=mode, sector_mode=sector_mode)
                if existing:
                    return profile_stage("industry.patch", patch_industry_page, page)
                return page

            if active_page == "trends":
                return profile_stage("trends.data_and_build", create_growth_page, filters)

            if active_page == "risk":
                return profile_stage("risk.data_and_build", create_recognition_page, filters)

            if active_page == "lifecycle":
                existing = (lifecycle_root == "lifecycle-page-root"
                            and "active-page.data" not in ctx.triggered_prop_ids)
                matrix_mode = life_matrix_mode if existing and life_matrix_mode in ("volume", "approval") else "volume"
                table_mode = life_table_mode if existing and life_table_mode in MODES else "ages"
                if filters["status"] is not None:
                    matrix_mode = "volume"
                global_changed = any(k in ctx.triggered_prop_ids for k in (
                    "filter-financial-year.value", "filter-state.value",
                    "filter-industry.value", "filter-status.value"))

                # Reuse the national default layout on reset, preserving local modes.
                if (existing and global_changed and all(v is None for v in filters.values())
                        and matrix_mode == "volume" and table_mode == "ages"):
                    page = profile_stage("lifecycle.reset_cache", _cached_navigation_page,
                                         "lifecycle", None, None, None, None,
                                         get_dataset_version())
                    return profile_stage("lifecycle.patch", patch_lifecycle_page, page)

                if global_changed:
                    page = profile_stage("lifecycle.filtered_page_cache", _cached_lifecycle_page,
                                         filters["financial_year"], filters["state"],
                                         filters["industry"], filters["status"],
                                         matrix_mode, table_mode, get_dataset_version())
                    info = _cached_lifecycle_page.cache_info()
                    print(f"[LIFECYCLE PAGE CACHE] hits={info.hits} misses={info.misses} "
                          f"entries={info.currsize}/{info.maxsize}", flush=True)
                    if existing:
                        return profile_stage("lifecycle.patch", patch_lifecycle_page, page)
                    return page

                data = profile_stage("lifecycle.data", get_lifecycle_data, filters)

                # Paths correspond to the stable layout in create_lifecycle_page.
                if existing and not global_changed:
                    if ctx.triggered_id == "life-matrix-mode":
                        if filters["status"] is not None and life_matrix_mode != "volume":
                            raise PreventUpdate
                        figure = profile_stage("lifecycle.matrix_only", maturity_matrix,
                                               data["age_stage"], matrix_mode,
                                               bool(data["summary"].iloc[0].status_selected))
                        patch = Patch()
                        patch["props"]["children"][5]["props"]["children"][0]["props"]["children"]["props"]["children"]["props"]["children"][3]["props"]["figure"] = figure
                        return patch
                    if ctx.triggered_id == "life-table-mode":
                        records, columns = profile_stage("lifecycle.table_only", table_payload, data[table_mode])
                        from components.performance_explorer import create_performance_explorer
                        explorer_component = create_performance_explorer("life", "life-performance-table", records, columns)
                        children = explorer_component.to_plotly_json()["props"]["children"]
                        source = children[0].to_plotly_json()["props"]
                        props = children[4].to_plotly_json()["props"]
                        patch = Patch()
                        body = patch["props"]["children"][8]["props"]["children"]["props"]["children"]
                        target = body[2]["props"]["children"]
                        target[0]["props"]["data"] = source["data"]
                        for key in ("columns", "style_cell_conditional", "style_data_conditional", "sort_by"):
                            target[4]["props"][key] = props[key]
                        return patch

                page = profile_stage("lifecycle.build", create_lifecycle_page, filters, data=data,
                                     matrix_mode=matrix_mode, table_mode=table_mode)
                if existing:
                    return profile_stage("lifecycle.patch", patch_lifecycle_page, page)
                return page

        except Exception as error:

            print(
                f"Dashboard error [{active_page}]: {error}"
            )

            return dbc.Alert(

                [
                    html.H5(
                        "Unable to load dashboard data"
                    ),

                    html.P(
                        "Please check the database connection "
                        "and application terminal."
                    )
                ],

                color="danger"
            )



    # Growth explorer: independent server-side paging and CSV export.
    def growth_table_rows(financial_year, state, industry, status, search, sort_by):
        filters = {k: None if v in (None, "", "__ALL__") else v
                   for k, v in zip(("financial_year", "state", "industry", "status"),
                                   (financial_year, state, industry, status))}
        return select_growth_rows(get_growth_trends_data(filters)["cohorts"], search, sort_by)

    @app.callback(
        Output("growth-performance-table", "data"),
        Output("growth-performance-table", "page_count"),
        Output("growth-performance-table", "page_current"),
        Output("growth-table-count", "children"),
        Input("growth-performance-table", "page_current"),
        Input("growth-performance-table", "sort_by"),
        Input("growth-table-search", "value"),
        State("active-page", "data"),
        State("filter-financial-year", "value"),
        State("filter-state", "value"),
        State("filter-industry", "value"),
        State("filter-status", "value"),
        prevent_initial_call=True,
    )
    def update_growth_table(page, sort_by, search, active_page, year, state, industry, status):
        if active_page != "trends":
            raise PreventUpdate
        rows = growth_table_rows(year, state, industry, status, search, sort_by)
        count = (len(rows) + 9) // 10
        page = 0 if ctx.triggered_id == "growth-table-search" or "growth-performance-table.sort_by" in ctx.triggered_prop_ids else int(page or 0)
        page = max(0, min(page, count - 1))
        chunk = rows.iloc[page*10:(page+1)*10]
        return chunk.to_dict("records"), count, page, f"{len(rows):,} matching records"

    @app.callback(
        Output("growth-table-download", "data"),
        Input("growth-table-export", "n_clicks"),
        State("growth-table-search", "value"),
        State("growth-performance-table", "sort_by"),
        State("active-page", "data"),
        State("filter-financial-year", "value"),
        State("filter-state", "value"),
        State("filter-industry", "value"),
        State("filter-status", "value"),
        prevent_initial_call=True,
    )
    def export_growth_table(clicks, search, sort_by, active_page, year, state, industry, status):
        if not clicks or active_page != "trends":
            raise PreventUpdate
        rows = growth_table_rows(year, state, industry, status, search, sort_by)
        labels = ["State", "Industry", "Previous FY", "Current FY", "Net Change", "YoY %",
                  "Contribution %", "Share Change (pp)", "Growth Category", "Eligible"]
        rows = rows.rename(columns=dict(zip(GROWTH_COLUMNS, labels)))
        return dcc.send_data_frame(rows.to_csv, "growth_cohorts.csv", index=False)

    # Recognition explorer: independent server-side paging and CSV export.
    def recognition_table_rows(financial_year, state, industry, status, search, sort_by):
        filters = {k: None if v in (None, "", "__ALL__") else v
                   for k, v in zip(("financial_year", "state", "industry", "status"),
                                   (financial_year, state, industry, status))}
        return select_recognition_rows(get_recognition_data(filters)["cohorts"], search, sort_by)

    @app.callback(
        Output("recognition-performance-table", "data"),
        Output("recognition-performance-table", "page_count"),
        Output("recognition-performance-table", "page_current"),
        Output("recognition-table-count", "children"),
        Input("recognition-performance-table", "page_current"),
        Input("recognition-performance-table", "sort_by"),
        Input("recognition-table-search", "value"),
        State("active-page", "data"),
        State("filter-financial-year", "value"),
        State("filter-state", "value"),
        State("filter-industry", "value"),
        State("filter-status", "value"),
        prevent_initial_call=True,
    )
    def update_recognition_table(page, sort_by, search, active_page, year, state, industry, status):
        if active_page != "risk":
            raise PreventUpdate
        rows = recognition_table_rows(year, state, industry, status, search, sort_by)
        count = (len(rows) + 9) // 10
        page = 0 if ctx.triggered_id == "recognition-table-search" or "recognition-performance-table.sort_by" in ctx.triggered_prop_ids else int(page or 0)
        page = max(0, min(page, count - 1))
        chunk = rows.iloc[page*10:(page+1)*10]
        return chunk.to_dict("records"), count, page, f"{len(rows):,} matching records"

    @app.callback(
        Output("recognition-table-download", "data"),
        Input("recognition-table-export", "n_clicks"),
        State("recognition-table-search", "value"),
        State("recognition-performance-table", "sort_by"),
        State("active-page", "data"),
        State("filter-financial-year", "value"),
        State("filter-state", "value"),
        State("filter-industry", "value"),
        State("filter-status", "value"),
        prevent_initial_call=True,
    )
    def export_recognition_table(clicks, search, sort_by, active_page, year, state, industry, status):
        if not clicks or active_page != "risk":
            raise PreventUpdate
        rows = recognition_table_rows(year, state, industry, status, search, sort_by)
        labels = [col.replace("_", " ").title() for col in RECOGNITION_COLUMNS]
        rows = rows.rename(columns=dict(zip(RECOGNITION_COLUMNS, labels)))
        return dcc.send_data_frame(rows.to_csv, "recognition_cohorts.csv", index=False)
