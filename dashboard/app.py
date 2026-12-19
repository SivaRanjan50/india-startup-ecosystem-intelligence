
from time import perf_counter

from dash import Dash
import dash_bootstrap_components as dbc

from flask import request, g

from layout import create_dashboard_layout
from callbacks import register_callbacks
from data import initialize_dashboard_data


# =========================================================
# 1. APPLICATION INITIALIZATION
# =========================================================

app = Dash(
    __name__,

    external_stylesheets=[
        dbc.themes.CYBORG,
        dbc.icons.BOOTSTRAP
    ],

    title="India Startup Intelligence",

    update_title=None,

    suppress_callback_exceptions=True
)


# =========================================================
# 2. APPLICATION SERVER
# =========================================================

server = app.server
@server.get("/healthz")
def health_check():
    return {"status": "ok"}, 200

# =========================================================
# 3. SERVER REQUEST PERFORMANCE PROFILING
# =========================================================

@server.before_request
def start_request_profiling():

    if request.path == "/_dash-update-component":

        g.request_start_time = perf_counter()


@server.after_request
def finish_request_profiling(response):

    start_time = getattr(
        g,
        "request_start_time",
        None
    )

    if start_time is None:
        return response

    # Total Flask processing time up to this hook
    elapsed_ms = (
        perf_counter() - start_time
    ) * 1000

    # Identify callback request
    payload = request.get_json(silent=True) or {}

    output = payload.get(
        "output",
        "unknown"
    )

    triggered = payload.get(
        "changedPropIds",
        []
    )

    # Identify active dashboard page
    active_page = "unknown"

    for item in payload.get("inputs", []):

        if (
            item.get("id") == "active-page"
            and item.get("property") == "data"
        ):

            active_page = item.get(
                "value",
                "unknown"
            )

            break

    # Response payload size without copying response body
    content_length = response.content_length

    if content_length is not None:

        size_label = (
            f"{content_length / 1024:.2f} KiB"
        )

    else:

        size_label = "unknown"

    # Expose server processing time in Chrome DevTools
    response.headers.add(
        "Server-Timing",
        f"flask;dur={elapsed_ms:.2f}"
    )

    # Print request-level performance information
    print(
        f"[SERVER PROFILE] "
        f"page={active_page} | "
        f"output={output} | "
        f"trigger={triggered} | "
        f"duration={elapsed_ms:.2f} ms | "
        f"response_size={size_label} | "
        f"status={response.status_code}",
        flush=True
    )

    return response


# =========================================================
# 4. APPLICATION LAYOUT
# =========================================================

app.layout = create_dashboard_layout()


# =========================================================
# 5. REGISTER CALLBACKS
# =========================================================

register_callbacks(app)


# =========================================================
# 6. APPLICATION STARTUP
# =========================================================

def start_application():

    print("\n" + "=" * 65)
    print("INDIA STARTUP ECOSYSTEM INTELLIGENCE PLATFORM")
    print("=" * 65)

    print("\nInitializing dashboard data...")

    start_time = perf_counter()

    initialize_dashboard_data()

    elapsed_time = perf_counter() - start_time

    print("\nDatabase connection initialized.")
    print("Filter dimensions cached.")
    print("Executive overview cached.")

    print(
        f"\nInitialization time: "
        f"{elapsed_time:.3f} seconds"
    )

    print("\nServer request profiling enabled.")

    print("\nDashboard ready.")
    print("URL: http://127.0.0.1:8050")

    print("=" * 65 + "\n")

    app.run(
        host="127.0.0.1",
        port=8050,
        debug=False,
        use_reloader=False
    )


# =========================================================
# 7. RUN APPLICATION
# =========================================================

if __name__ == "__main__":

    start_application()
