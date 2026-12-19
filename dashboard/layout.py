
from dash import html, dcc
from data import get_filter_options
import dash_bootstrap_components as dbc



# =========================================================
# NAVIGATION CONFIGURATION
# =========================================================

ANALYTICS_PAGES = [
    ("Executive Overview", "overview", "bi-grid-1x2"),
    ("Geographical Analysis", "geography", "bi-geo-alt"),
    ("Industry & Sector", "industry", "bi-buildings"),
    ("Startup Lifecycle", "lifecycle", "bi-diagram-3"),
    ("Recognition Status", "risk", "bi-shield-check"),
    ("Growth & Trends", "trends", "bi-graph-up-arrow")
]

PROJECT_PAGES = [
    ("Project Documentation", "documentation", "bi-journal-code")
]

PORTFOLIO_URL = "https://professional-portfolio-hphr.onrender.com/"

ALL_PAGES = ANALYTICS_PAGES + PROJECT_PAGES

# =========================================================
# REUSABLE NAVIGATION COMPONENT
# =========================================================

def create_navigation(items):

    return dbc.Nav(
        [
            dbc.NavLink(
                [
                    html.I(
                        className=f"bi {icon} me-3"
                    ),

                    html.Span(label)
                ],
                id=f"nav-{value}",
                active=(value == "overview"),
                n_clicks=0,
                className="sidebar-nav-link"
            )

            for label, value, icon in items
        ],

        vertical=True,
        pills=True,
        className="sidebar-navigation"
    )


# =========================================================
# SIDEBAR
# =========================================================

def create_sidebar():

    return html.Aside(
        className="sidebar glass-panel",

        children=[

            # Brand identity
            html.Div(
                className="brand-container",

                children=[

                    html.Div(
                        html.I(
                            className="bi bi-bar-chart-line"
                        ),
                        className="brand-icon"
                    ),

                    html.Div(
                        [
                            html.H4(
                                "India Startup",
                                className="brand-title"
                            ),

                            html.P(
                                "INTELLIGENCE PLATFORM",
                                className="brand-subtitle"
                            )
                        ]
                    )
                ]
            ),

            html.Hr(),

            # Analytics navigation
            html.P(
                "ANALYTICS WORKSPACE",
                className="sidebar-label"
            ),

            create_navigation(ANALYTICS_PAGES),

            html.Hr(),

            # Project documentation navigation
            html.P(
                "PROJECT RESOURCES",
                className="sidebar-label"
            ),

            create_navigation(PROJECT_PAGES),

            html.Hr(),

            # Professional portfolio navigation
            html.P(
                "PROFESSIONAL PROFILE",
                className="sidebar-label"
            ),
            # --------------------------------------------------
            dbc.Nav(
                [
                    html.A(
                        [
                            html.I(
                                className="bi bi-person-vcard me-3"
                            ),
                            html.Span("Portfolio"),
                            html.I(
                                className="bi bi-box-arrow-up-right ms-auto"
                            )
                        ],
                        id="portfolio-external-link",
                        href=PORTFOLIO_URL,
                        target="_blank",
                        rel="noopener noreferrer",
                        title="Open professional portfolio in a new tab",
                        className="nav-link sidebar-nav-link"
                    )
                ],
                vertical=True,
                pills=True,
                className="sidebar-navigation"
            ),

            # Sidebar footer
            html.Div(
                className="sidebar-footer",

                children=[

                    html.Hr(),

                    # html.Div(
                    #     [
                    #         html.I(
                    #             className="bi bi-database me-2"
                    #         ),

                    #         html.Span("SQL Server")
                    #     ],

                    #     className="database-status"
                    # ),

                    html.P(
                        "DPIIT Recognition Dataset",
                        className="small mt-2 mb-1",
                        style={
                            "color": "#2DD4BF",
                            "fontWeight": "500"
                        }
                    ),

                    html.P(
                        "Analytics Platform | 2026",
                        className="small mb-0",
                        style={
                            "color": "#94A3B8"
                        }
                    )
                ]
            )
        ]
    )


# =========================================================
# DASHBOARD HEADER
# =========================================================

def create_header():

    return html.Div(
        className="dashboard-header",

        children=[

            dbc.Row(
                [

                    dbc.Col(
                        [

                            html.P(
                                "INTELLIGENCE PLATFORM / EXECUTIVE OVERVIEW",
                                id="dashboard-breadcrumb",
                                className="breadcrumb-label"
                            ),

                            html.H1(
                                "India Startup Intelligence",
                                id="dashboard-title",
                                className="dashboard-title"
                            ),

                            html.P(
                                "Startup Recognition • Growth Trends • Ecosystem Insights",
                                id="dashboard-subtitle",
                                className="dashboard-subtitle"
                            )
                        ],

                        xs=12,
                        lg=9
                    ),

                    dbc.Col(
                        html.Div(
                            [
                                html.I(
                                    className="bi bi-database-check me-2"
                                ),

                                html.Span("DPIIT DATASET")
                            ],

                            className="header-status glass-panel"
                        ),

                        xs=12,
                        lg=3,

                        className=(
                            "d-flex align-items-center "
                            "justify-content-lg-end"
                        )
                    )
                ],

                className="g-3"
            )
        ]
    )


# =========================================================
# REUSABLE BOOTSTRAP FILTER
# =========================================================


def create_filter(label, component_id, placeholder, options):

    return html.Div([

        dbc.Label(
            label,
            html_for=component_id,
            className="filter-label"
        ),

        dbc.Select(
            id=component_id,

            options=[
                {
                    "label": placeholder,
                    "value": "__ALL__"
                }
            ] + options,

            value="__ALL__",

            className="dashboard-select"
        )
    ])


# =========================================================
# GLOBAL FILTER PANEL
# =========================================================


def create_filter_bar():

    options = get_filter_options()

    return dbc.Card(

        dbc.CardBody([

            html.Div(
                [
                    html.I(className="bi bi-sliders me-2"),
                    html.Span("GLOBAL FILTERS")
                ],
                className="filter-heading mb-3"
            ),

            dbc.Row([

                dbc.Col(
                    create_filter(
                        "FINANCIAL YEAR",
                        "filter-financial-year",
                        "All financial years",
                        options["years"]
                    ),
                    xs=12, sm=6, lg=3
                ),

                dbc.Col(
                    create_filter(
                        "STATE / UT",
                        "filter-state",
                        "All states",
                        options["states"]
                    ),
                    xs=12, sm=6, lg=3
                ),

                dbc.Col(
                    create_filter(
                        "INDUSTRY",
                        "filter-industry",
                        "All industries",
                        options["industries"]
                    ),
                    xs=12, sm=6, lg=3
                ),

                dbc.Col(
                    create_filter(
                        "RECOGNITION STATUS",
                        "filter-status",
                        "All statuses",
                        options["statuses"]
                    ),
                    xs=12, sm=6, lg=3
                )

            ], className="g-3"),

            html.Div(

                dbc.Button(
                    [
                        html.I(
                            className="bi bi-arrow-clockwise me-2"
                        ),
                        "Reset Filters"
                    ],
                    id="reset-filters",
                    n_clicks=0,
                    color="info",
                    outline=True,
                    size="sm"
                ),

                className="d-flex justify-content-end mt-3"
            )

        ]),

        id="global-filter-panel",

        className="filter-panel glass-panel"
    )



# =========================================================
# DASHBOARD FOOTER
# =========================================================

def create_footer():

    return html.Footer(

        dbc.Row(

            [

                dbc.Col(
                    "India Startup Ecosystem Intelligence Platform",
                    xs=12,
                    md=7
                ),

                dbc.Col(
                    "Source: DPIIT Recognition Data",
                    xs=12,
                    md=5,
                    className="text-md-end"
                )
            ],

            className="g-2"
        ),

        className="dashboard-footer"
    )


# =========================================================
# COMPLETE APPLICATION LAYOUT
# =========================================================

def create_dashboard_layout():

    return html.Div(

        className="app-background",

        children=[

            # Animated background layers
            html.Div(
                className="ambient ambient-one"
            ),

            html.Div(
                className="ambient ambient-two"
            ),

            html.Div(
                className="background-grid"
            ),

            # Shared application state
            dcc.Store(
                id="active-page",
                data="overview",
                storage_type="session"
            ),

            # Preserve the map metric independently of global filters.
            dcc.Store(
                id="geo-map-mode",
                data="total_startups",
                storage_type="session"
            ),

            # Main application container
            dbc.Container(

                fluid=True,

                className="dashboard-container",

                children=[

                    dbc.Row(

                        [

                            # Sidebar column
                            dbc.Col(

                                create_sidebar(),

                                xs=12,
                                lg=3,
                                xl=2,

                                className="sidebar-column"
                            ),

                            # Main content column
                            dbc.Col(

                                [

                                    create_header(),

                                    create_filter_bar(),

                                    # Dynamic page content
                                    # Dynamic page content
                                    dcc.Loading(

                                        id="page-loading",

                                        children=html.Div(
                                            id="page-content",
                                            className="page-content"
                                        ),

                                        type="circle",

                                        color="#22D3EE",

                                        delay_show=300,

                                        delay_hide=0,

                                        overlay_style={
                                            "visibility": "visible",
                                            "opacity": 1
                                        },

                                        parent_style={
                                            "position": "relative",
                                            "width": "100%"
                                        }
                                    ),

                                    create_footer()
                                ],

                                xs=12,
                                lg=9,
                                xl=10,

                                className="main-content"
                            )
                        ],

                        className="g-3"
                    )
                ]
            )
        ]
    )
