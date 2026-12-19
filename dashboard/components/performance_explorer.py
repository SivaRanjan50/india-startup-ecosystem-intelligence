"""Shared performance explorer for small, browser-paginated datasets."""
from dash import html, dcc, dash_table, Input, Output, State
from dash.exceptions import PreventUpdate
import dash_bootstrap_components as dbc
import pandas as pd
import re
from decimal import Decimal


LIFECYCLE_SEARCH_FIELDS = (
    "startup_age_category_completed", "development_stage",
    "incorporation_timing_category", "recognition_timing_category",
)


def matching_records(records, search, prefix=None):
    term = str(search if search is not None else "").strip().casefold()
    # Age categories represent completed years, not exact individual ages.
    if prefix == "life" and re.fullmatch(r"[0-9]+(?:\.[0-9]+)?", term):
        age = int(Decimal(term))
        category = ("Under 1 year" if age == 0 else
                    "1–3 years" if age <= 3 else
                    "4–5 years" if age <= 5 else
                    "6–10 years" if age <= 10 else "Over 10 years")
        return [row for row in (records or [])
                if row.get("startup_age_category_completed") == category]

    return [row for row in (records or []) if not term or any(
        term in str(value).casefold() for key, value in row.items()
        if value is not None and (prefix != "life" or key in LIFECYCLE_SEARCH_FIELDS)
    )]


def search_enabled(prefix, records):
    return prefix != "life" or len(records or []) > 10


def create_performance_explorer(prefix, table_id, records, columns, conditional_styles=None):
    records = [{col["id"]: row.get(col["id"]) for col in columns} for row in records]
    search_props = {}
    if prefix == "life":
        search_props["style"] = {} if search_enabled(prefix, records) else {"display": "none"}
    return html.Div([
        dcc.Store(id=f"{prefix}-table-source", data=records),
        dcc.Download(id=f"{prefix}-table-download"),
        html.Div([
            dbc.Input(id=f"{prefix}-table-search", placeholder="Search age (e.g. 7) or stage..." if prefix == "life" else "Search records...", type="search", debounce=True, value="", className="pe-search", **search_props),
            dbc.Button([html.I(className="bi bi-download me-2"), "Download CSV"], id=f"{prefix}-table-export", n_clicks=0, className="pe-download")
        ], className="pe-toolbar"),
        html.Div(f"{len(records):,} matching records", id=f"{prefix}-table-count", className="pe-count"),
        dash_table.DataTable(id=table_id, data=records, columns=columns,
            sort_action="native", sort_mode="multi", sort_by=[], filter_action="none",
            page_action="native", page_size=10, page_current=0,
            style_table={"overflowX": "auto"},
            style_header={"backgroundColor": "#17263A", "color": "#22D3EE", "fontWeight": "600", "border": "1px solid #26384D"},
            style_cell={"backgroundColor": "#101B2B", "color": "#E2E8F0", "border": "1px solid #243449", "padding": "12px", "fontFamily": "Segoe UI, Arial, sans-serif", "fontSize": "13px", "textAlign": "right", "minWidth": "90px", "whiteSpace": "normal", "height": "auto"},
            style_cell_conditional=[{"if": {"column_id": col["id"]}, "textAlign": "left", "minWidth": "160px"} for col in columns if col.get("type") != "numeric"],
            style_data_conditional=[{"if": {"row_index": "odd"}, "backgroundColor": "#152235"}] + (conditional_styles or []))
    ], className="performance-explorer")


def register_performance_explorer(app, prefix, table_id, page, filename):
    if prefix == "life":
        # Keep the input mounted for existing callbacks; clear it when hidden.
        app.clientside_callback(
            """function(records, activePage) {
                const n = window.dash_clientside.no_update;
                if (activePage !== 'lifecycle') return [n, n];
                const visible = (records || []).length > 10;
                return [visible ? {} : {display: 'none'}, visible ? n : ''];
            }""",
            Output(f"{prefix}-table-search", "style"),
            Output(f"{prefix}-table-search", "value"),
            Input(f"{prefix}-table-source", "data"),
            State("active-page", "data")
        )

    @app.callback(Output(table_id, "data"), Output(table_id, "page_current"),
                  Output(f"{prefix}-table-count", "children"),
                  Input(f"{prefix}-table-source", "data"), Input(f"{prefix}-table-search", "value"),
                  State("active-page", "data"))
    def search_records(records, search, active_page):
        if active_page != page:
            raise PreventUpdate
        rows = matching_records(records, search if search_enabled(prefix, records) else "", prefix)
        return rows, 0, f"{len(rows):,} matching records"

    @app.callback(Output(f"{prefix}-table-download", "data"),
                  Input(f"{prefix}-table-export", "n_clicks"),
                  State(f"{prefix}-table-source", "data"), State(f"{prefix}-table-search", "value"),
                  State(table_id, "columns"), State(table_id, "sort_by"), State("active-page", "data"),
                  prevent_initial_call=True)
    def download_records(clicks, records, search, columns, sort_by, active_page):
        if not clicks or active_page != page:
            raise PreventUpdate
        ids = [col["id"] for col in columns]
        frame = pd.DataFrame(matching_records(records, search if search_enabled(prefix, records) else "", prefix), columns=ids)
        order = [item for item in (sort_by or []) if item["column_id"] in ids]
        if order:
            frame = frame.sort_values([item["column_id"] for item in order], ascending=[item["direction"] == "asc" for item in order], kind="stable", na_position="last")
        frame.columns = [col["name"] for col in columns]
        return dcc.send_data_frame(frame.to_csv, filename, index=False)
