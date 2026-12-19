from time import perf_counter
from functools import wraps

def profile_geography(func):
    @wraps(func)
    def wrapped(*args, **kwargs):
        started = perf_counter()
        try:
            return func(*args, **kwargs)
        finally:
            print(f"[GEOGRAPHY PROFILE] {func.__name__}={(perf_counter()-started)*1000:.2f} ms", flush=True)
    return wrapped


import pandas as pd
# import plotly.express as px
DARK_TEMPLATE = {'data': {'histogram2dcontour': [{'type': 'histogram2dcontour', 'colorbar': {'outlinewidth': 0, 'ticks': ''}, 'colorscale': [[0.0, '#0d0887'], [0.1111111111111111, '#46039f'], [0.2222222222222222, '#7201a8'], [0.3333333333333333, '#9c179e'], [0.4444444444444444, '#bd3786'], [0.5555555555555556, '#d8576b'], [0.6666666666666666, '#ed7953'], [0.7777777777777778, '#fb9f3a'], [0.8888888888888888, '#fdca26'], [1.0, '#f0f921']]}], 'choropleth': [{'type': 'choropleth', 'colorbar': {'outlinewidth': 0, 'ticks': ''}}], 'histogram2d': [{'type': 'histogram2d', 'colorbar': {'outlinewidth': 0, 'ticks': ''}, 'colorscale': [[0.0, '#0d0887'], [0.1111111111111111, '#46039f'], [0.2222222222222222, '#7201a8'], [0.3333333333333333, '#9c179e'], [0.4444444444444444, '#bd3786'], [0.5555555555555556, '#d8576b'], [0.6666666666666666, '#ed7953'], [0.7777777777777778, '#fb9f3a'], [0.8888888888888888, '#fdca26'], [1.0, '#f0f921']]}], 'heatmap': [{'type': 'heatmap', 'colorbar': {'outlinewidth': 0, 'ticks': ''}, 'colorscale': [[0.0, '#0d0887'], [0.1111111111111111, '#46039f'], [0.2222222222222222, '#7201a8'], [0.3333333333333333, '#9c179e'], [0.4444444444444444, '#bd3786'], [0.5555555555555556, '#d8576b'], [0.6666666666666666, '#ed7953'], [0.7777777777777778, '#fb9f3a'], [0.8888888888888888, '#fdca26'], [1.0, '#f0f921']]}], 'contourcarpet': [{'type': 'contourcarpet', 'colorbar': {'outlinewidth': 0, 'ticks': ''}}], 'contour': [{'type': 'contour', 'colorbar': {'outlinewidth': 0, 'ticks': ''}, 'colorscale': [[0.0, '#0d0887'], [0.1111111111111111, '#46039f'], [0.2222222222222222, '#7201a8'], [0.3333333333333333, '#9c179e'], [0.4444444444444444, '#bd3786'], [0.5555555555555556, '#d8576b'], [0.6666666666666666, '#ed7953'], [0.7777777777777778, '#fb9f3a'], [0.8888888888888888, '#fdca26'], [1.0, '#f0f921']]}], 'surface': [{'type': 'surface', 'colorbar': {'outlinewidth': 0, 'ticks': ''}, 'colorscale': [[0.0, '#0d0887'], [0.1111111111111111, '#46039f'], [0.2222222222222222, '#7201a8'], [0.3333333333333333, '#9c179e'], [0.4444444444444444, '#bd3786'], [0.5555555555555556, '#d8576b'], [0.6666666666666666, '#ed7953'], [0.7777777777777778, '#fb9f3a'], [0.8888888888888888, '#fdca26'], [1.0, '#f0f921']]}], 'mesh3d': [{'type': 'mesh3d', 'colorbar': {'outlinewidth': 0, 'ticks': ''}}], 'scatter': [{'marker': {'line': {'color': '#283442'}}, 'type': 'scatter'}], 'parcoords': [{'type': 'parcoords', 'line': {'colorbar': {'outlinewidth': 0, 'ticks': ''}}}], 'scatterpolargl': [{'type': 'scatterpolargl', 'marker': {'colorbar': {'outlinewidth': 0, 'ticks': ''}}}], 'bar': [{'error_x': {'color': '#f2f5fa'}, 'error_y': {'color': '#f2f5fa'}, 'marker': {'line': {'color': 'rgb(17,17,17)', 'width': 0.5}, 'pattern': {'fillmode': 'overlay', 'size': 10, 'solidity': 0.2}}, 'type': 'bar'}], 'scattergeo': [{'type': 'scattergeo', 'marker': {'colorbar': {'outlinewidth': 0, 'ticks': ''}}}], 'scatterpolar': [{'type': 'scatterpolar', 'marker': {'colorbar': {'outlinewidth': 0, 'ticks': ''}}}], 'histogram': [{'marker': {'pattern': {'fillmode': 'overlay', 'size': 10, 'solidity': 0.2}}, 'type': 'histogram'}], 'scattergl': [{'marker': {'line': {'color': '#283442'}}, 'type': 'scattergl'}], 'scatter3d': [{'type': 'scatter3d', 'line': {'colorbar': {'outlinewidth': 0, 'ticks': ''}}, 'marker': {'colorbar': {'outlinewidth': 0, 'ticks': ''}}}], 'scattermap': [{'type': 'scattermap', 'marker': {'colorbar': {'outlinewidth': 0, 'ticks': ''}}}], 'scattermapbox': [{'type': 'scattermapbox', 'marker': {'colorbar': {'outlinewidth': 0, 'ticks': ''}}}], 'scatterternary': [{'type': 'scatterternary', 'marker': {'colorbar': {'outlinewidth': 0, 'ticks': ''}}}], 'scattercarpet': [{'type': 'scattercarpet', 'marker': {'colorbar': {'outlinewidth': 0, 'ticks': ''}}}], 'carpet': [{'aaxis': {'endlinecolor': '#A2B1C6', 'gridcolor': '#506784', 'linecolor': '#506784', 'minorgridcolor': '#506784', 'startlinecolor': '#A2B1C6'}, 'baxis': {'endlinecolor': '#A2B1C6', 'gridcolor': '#506784', 'linecolor': '#506784', 'minorgridcolor': '#506784', 'startlinecolor': '#A2B1C6'}, 'type': 'carpet'}], 'table': [{'cells': {'fill': {'color': '#506784'}, 'line': {'color': 'rgb(17,17,17)'}}, 'header': {'fill': {'color': '#2a3f5f'}, 'line': {'color': 'rgb(17,17,17)'}}, 'type': 'table'}], 'barpolar': [{'marker': {'line': {'color': 'rgb(17,17,17)', 'width': 0.5}, 'pattern': {'fillmode': 'overlay', 'size': 10, 'solidity': 0.2}}, 'type': 'barpolar'}], 'pie': [{'automargin': True, 'type': 'pie'}]}, 'layout': {'autotypenumbers': 'strict', 'colorway': ['#636efa', '#EF553B', '#00cc96', '#ab63fa', '#FFA15A', '#19d3f3', '#FF6692', '#B6E880', '#FF97FF', '#FECB52'], 'font': {'color': '#f2f5fa'}, 'hovermode': 'closest', 'hoverlabel': {'align': 'left'}, 'paper_bgcolor': 'rgb(17,17,17)', 'plot_bgcolor': 'rgb(17,17,17)', 'polar': {'bgcolor': 'rgb(17,17,17)', 'angularaxis': {'gridcolor': '#506784', 'linecolor': '#506784', 'ticks': ''}, 'radialaxis': {'gridcolor': '#506784', 'linecolor': '#506784', 'ticks': ''}}, 'ternary': {'bgcolor': 'rgb(17,17,17)', 'aaxis': {'gridcolor': '#506784', 'linecolor': '#506784', 'ticks': ''}, 'baxis': {'gridcolor': '#506784', 'linecolor': '#506784', 'ticks': ''}, 'caxis': {'gridcolor': '#506784', 'linecolor': '#506784', 'ticks': ''}}, 'coloraxis': {'colorbar': {'outlinewidth': 0, 'ticks': ''}}, 'colorscale': {'sequential': [[0.0, '#0d0887'], [0.1111111111111111, '#46039f'], [0.2222222222222222, '#7201a8'], [0.3333333333333333, '#9c179e'], [0.4444444444444444, '#bd3786'], [0.5555555555555556, '#d8576b'], [0.6666666666666666, '#ed7953'], [0.7777777777777778, '#fb9f3a'], [0.8888888888888888, '#fdca26'], [1.0, '#f0f921']], 'sequentialminus': [[0.0, '#0d0887'], [0.1111111111111111, '#46039f'], [0.2222222222222222, '#7201a8'], [0.3333333333333333, '#9c179e'], [0.4444444444444444, '#bd3786'], [0.5555555555555556, '#d8576b'], [0.6666666666666666, '#ed7953'], [0.7777777777777778, '#fb9f3a'], [0.8888888888888888, '#fdca26'], [1.0, '#f0f921']], 'diverging': [[0, '#8e0152'], [0.1, '#c51b7d'], [0.2, '#de77ae'], [0.3, '#f1b6da'], [0.4, '#fde0ef'], [0.5, '#f7f7f7'], [0.6, '#e6f5d0'], [0.7, '#b8e186'], [0.8, '#7fbc41'], [0.9, '#4d9221'], [1, '#276419']]}, 'xaxis': {'gridcolor': '#283442', 'linecolor': '#506784', 'ticks': '', 'title': {'standoff': 15}, 'zerolinecolor': '#283442', 'automargin': True, 'zerolinewidth': 2}, 'yaxis': {'gridcolor': '#283442', 'linecolor': '#506784', 'ticks': '', 'title': {'standoff': 15}, 'zerolinecolor': '#283442', 'automargin': True, 'zerolinewidth': 2}, 'scene': {'xaxis': {'backgroundcolor': 'rgb(17,17,17)', 'gridcolor': '#506784', 'linecolor': '#506784', 'showbackground': True, 'ticks': '', 'zerolinecolor': '#C8D4E3', 'gridwidth': 2}, 'yaxis': {'backgroundcolor': 'rgb(17,17,17)', 'gridcolor': '#506784', 'linecolor': '#506784', 'showbackground': True, 'ticks': '', 'zerolinecolor': '#C8D4E3', 'gridwidth': 2}, 'zaxis': {'backgroundcolor': 'rgb(17,17,17)', 'gridcolor': '#506784', 'linecolor': '#506784', 'showbackground': True, 'ticks': '', 'zerolinecolor': '#C8D4E3', 'gridwidth': 2}}, 'shapedefaults': {'line': {'color': '#f2f5fa'}}, 'annotationdefaults': {'arrowcolor': '#f2f5fa', 'arrowhead': 0, 'arrowwidth': 1}, 'geo': {'bgcolor': 'rgb(17,17,17)', 'landcolor': 'rgb(17,17,17)', 'subunitcolor': '#506784', 'showland': True, 'showlakes': True, 'lakecolor': 'rgb(17,17,17)'}, 'title': {'x': 0.05}, 'updatemenudefaults': {'bgcolor': '#506784', 'borderwidth': 0}, 'sliderdefaults': {'bgcolor': '#C8D4E3', 'borderwidth': 1, 'bordercolor': 'rgb(17,17,17)', 'tickwidth': 0}, 'mapbox': {'style': 'dark'}}}

from copy import deepcopy

def _merge(target, values):
    for key, value in values.items():
        if isinstance(value, dict) and isinstance(target.get(key), dict):
            _merge(target[key], value)
        else:
            target[key] = value

def _layout(fig, **kwargs):
    if not isinstance(fig, dict):
        fig.update_layout(**kwargs)
        return
    if kwargs.get('template') == 'plotly_dark':
        kwargs['template'] = deepcopy(DARK_TEMPLATE)
    _merge(fig['layout'], kwargs)

def _axis(fig, axis, **kwargs):
    if not isinstance(fig, dict):
        getattr(fig, 'update_xaxes' if axis == 'xaxis' else 'update_yaxes')(**kwargs)
        return
    _merge(fig['layout'].setdefault(axis, {}), kwargs)

def _trace(kind, **kwargs):
    if 'marker_color' in kwargs:
        kwargs.setdefault('marker', {})['color'] = kwargs.pop('marker_color')
    return dict(type=kind, **{k: v.tolist() if hasattr(v, 'tolist') else v for k, v in kwargs.items()})

def _figure(trace=None):
    return {'data': [] if trace is None else [trace], 'layout': {}}

def _annotation(fig, **kwargs):
    fig['layout'].setdefault('annotations', []).append(kwargs)

def _vline(fig, x, line_dash, line_color):
    fig['layout'].setdefault('shapes', []).append(dict(type='line', x0=x, x1=x, y0=0, y1=1, xref='x', yref='y domain', line=dict(dash=line_dash, color=line_color)))


from plotly.colors import sample_colorscale
from dash import html, dcc, dash_table
from dash.dash_table.Format import Format, Group, Scheme
import dash_bootstrap_components as dbc

from components.performance_explorer import create_performance_explorer
from data import get_geography_data
get_geography_data = profile_geography(get_geography_data)
from views.india_map import create_india_map
create_india_map = profile_geography(create_india_map)


# =========================================================
# 1. VISUAL THEME
# =========================================================

COLORS = {
    "cyan": "#22D3EE",
    "teal": "#2DD4BF",
    "purple": "#A78BFA",
    "yellow": "#FBBF24",
    "red": "#FB7185",
    "text": "#E2E8F0",
    "muted": "#94A3B8",
    "grid": "#243449"
}


# =========================================================
# 2. REUSABLE CHART FORMATTING
# =========================================================

def format_figure(fig, height=400):
    _layout(fig, template='plotly_dark', paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)', font={'family': 'Segoe UI, Arial', 'color': COLORS['text'], 'size': 12}, height=height, margin={'l': 15, 'r': 30, 't': 20, 'b': 40}, hoverlabel={'bgcolor': '#142238', 'font_color': COLORS['text'], 'bordercolor': COLORS['cyan']}, showlegend=False)
    _axis(fig, 'xaxis', gridcolor=COLORS['grid'], zeroline=False, automargin=True)
    _axis(fig, 'yaxis', showgrid=False, automargin=True)
    return fig


# =========================================================
# 3. GEOGRAPHICAL KPI CARDS
# =========================================================

def create_geo_kpi(title, value, description, icon, color, component_id=None):

    return dbc.Card(

        dbc.CardBody([

            html.Div([

                html.Span(
                    title,
                    style={
                        "fontSize": "12px",
                        "fontWeight": "600",
                        "color": COLORS["muted"]
                    }
                ),

                html.I(
                    className=f"bi {icon}",
                    style={
                        "color": color,
                        "fontSize": "22px"
                    }
                )

            ], className=(
                "d-flex justify-content-between "
                "align-items-center mb-3"
            )),

            html.H3(
                value,
                **({"id": component_id} if component_id else {}),
                style={
                    "color": color,
                    "fontWeight": "700",
                    "overflowWrap": "anywhere"
                }
            ),

            html.P(
                description,
                **({"id": f"{component_id}-description"} if component_id else {}),
                className="mb-0",
                style={
                    "color": COLORS["muted"],
                    "fontSize": "12px"
                }
            )

        ]),

        className="glass-panel h-100",

        style={
            "borderTop": f"3px solid {color}",
            "borderRadius": "16px",
            "minHeight": "155px"
        }
    )


# =========================================================
# 4. REUSABLE CHART CONTAINER
# =========================================================

def create_geo_chart(title, subtitle, fig, height=400, component_id=None):

    return dbc.Card(

        dbc.CardBody([

            html.H5(
                title,
                className="chart-title"
            ),

            html.P(
                subtitle,
                **({"id": f"{component_id}-subtitle"} if component_id else {}),
                className="chart-subtitle"
            ),

            dcc.Graph(
                **({"id": component_id} if component_id else {}),
                figure=fig,

                responsive=True,

                config={
                    "displayModeBar": False,
                    "responsive": True
                },

                style={
                    "height": f"{height}px",
                    "width": "100%",
                    "flexShrink": 0
                },

                className="dashboard-chart"
            )

        ]),

        className="chart-card glass-panel h-100"
    )


# =========================================================
# 5. STATE VOLUME RANKING
# =========================================================

@profile_geography
def empty_geo_figure(message='No matching records', height=400):
    fig = _figure()
    _annotation(fig, text=message, x=0.5, y=0.5, xref='paper', yref='paper', showarrow=False)
    _axis(fig, 'xaxis', visible=False)
    _axis(fig, 'yaxis', visible=False)
    return format_figure(fig, height)


@profile_geography
def create_state_ranking(states, status_selected=False):
    if states.empty:
        return empty_geo_figure()
    chart_data = states.nlargest(10, 'total_startups').sort_values('total_startups').copy()
    volumes = chart_data['total_startups'].astype(float)
    min_volume = float(volumes.min())
    max_volume = float(volumes.max())
    if max_volume > min_volume:
        normalized_values = ((volumes - min_volume) / (max_volume - min_volume)).tolist()
    else:
        normalized_values = [1.0] * len(chart_data)
    bar_colors = sample_colorscale([[0.0, '#164E63'], [1.0, '#22D3EE']], normalized_values)
    fig = _figure(_trace('bar', x=chart_data['total_startups'], y=chart_data['state'], orientation='h', marker=dict(color=bar_colors), text=chart_data['total_startups'], texttemplate='%{x:,}', textposition='outside', cliponaxis=False, customdata=chart_data[['approved_startups', 'approval_percentage']].to_numpy(), hovertemplate='<b>%{y}</b><br>Startup records: %{x:,}<br>Approved: %{customdata[0]:,}<br>' + ('Approval: N/A' if status_selected else 'Approval: %{customdata[1]:.2f}%') + '<extra></extra>'))
    _axis(fig, 'xaxis', title='Startup records', range=[0, chart_data['total_startups'].max() * 1.25])
    _axis(fig, 'yaxis', title=None)
    return format_figure(fig)


# =========================================================
# 6. REGIONAL BENCHMARK COMPARISON
# =========================================================

@profile_geography
def create_benchmark_chart(states, benchmark):
    chart_data = states.nlargest(10, 'total_startups').copy()
    chart_data['benchmark_gap'] = chart_data['approval_percentage'].astype(float) - benchmark
    chart_data = chart_data.sort_values('benchmark_gap')
    bar_colors = [COLORS['teal'] if value >= 0 else COLORS['red'] for value in chart_data['benchmark_gap']]
    fig = _figure(_trace('bar', x=chart_data['benchmark_gap'], y=chart_data['state'], orientation='h', marker_color=bar_colors, text=[f'{value:+.2f} pp' for value in chart_data['benchmark_gap']], textposition='outside', cliponaxis=False, customdata=chart_data[['approval_percentage', 'total_startups']].to_numpy(), hovertemplate='<b>%{y}</b><br>Approval: %{customdata[0]:.2f}%<br>Records: %{customdata[1]:,}<br>Benchmark gap: %{x:+.2f} pp<extra></extra>'))
    _vline(fig, x=0, line_dash='dash', line_color=COLORS['muted'])
    gaps = chart_data['benchmark_gap']
    low = min(0.0, float(gaps.min()))
    high = max(0.0, float(gaps.max()))
    padding = max((high - low) * 0.25, 0.5)
    _axis(fig, 'xaxis', title='Percentage-point difference', range=[low - padding, high + padding])
    return format_figure(fig)


# =========================================================
# 7. CITY RANKING
# =========================================================


@profile_geography
def create_city_ranking(cities, status_selected=False):
    if cities.empty:
        fig = _figure()
        _annotation(fig, text='No qualifying city records', showarrow=False, x=0.5, y=0.5, xref='paper', yref='paper')
        _axis(fig, 'xaxis', visible=False)
        _axis(fig, 'yaxis', visible=False)
        return format_figure(fig, 440)
    chart_data = cities.nlargest(10, 'total_startups').sort_values('total_startups').copy()
    chart_data['city_label'] = chart_data['city'] + ' | ' + chart_data['state']
    fig = _figure(_trace('bar', x=chart_data['total_startups'], y=chart_data['city_label'], orientation='h', marker_color=COLORS['purple'], text=chart_data['total_startups'], texttemplate='%{x:,}', textposition='outside', cliponaxis=False, customdata=chart_data[['approved_startups', 'approval_percentage']].to_numpy(), hovertemplate='<b>%{y}</b><br>Startup records: %{x:,}<br>Approved: %{customdata[0]:,}<br>' + ('Approval: N/A' if status_selected else 'Approval: %{customdata[1]:.2f}%') + '<extra></extra>'))
    _axis(fig, 'xaxis', title='Startup records', range=[0, chart_data['total_startups'].max() * 1.25])
    _axis(fig, 'yaxis', title=None)
    return format_figure(fig, 440)



# =========================================================
# 8. REGIONAL STATUS COMPOSITION
# =========================================================

@profile_geography
def create_status_composition(states):
    if states.empty:
        return empty_geo_figure(height=440)
    chart_data = states.nlargest(10, 'total_startups').sort_values('total_startups')
    fig = _figure()
    status_columns = [('approved_startups', 'Approved', COLORS['teal']), ('cancelled_startups', 'Cancelled', COLORS['yellow']), ('expired_startups', 'Expired', COLORS['red'])]
    for column, label, color in status_columns:
        fig['data'].append(_trace('bar', y=chart_data['state'], x=chart_data[column], name=label, orientation='h', marker_color=color, hovertemplate='%{y}<br>' + label + ': %{x:,}<extra></extra>'))
    fig = format_figure(fig, 440)
    _layout(fig, barmode='stack', showlegend=True, legend={'orientation': 'h', 'y': 1.12, 'x': 0}, margin={'l': 15, 'r': 25, 't': 55, 'b': 40})
    return fig


# =========================================================
# 9. STATE PERFORMANCE TABLE
# =========================================================

@profile_geography
def create_state_table(states, benchmark, status_selected):

    table_data = states.copy()

    table_data["approval_percentage"] = (
        table_data["approval_percentage"]
        .astype(float)
        .round(2)
    )

    table_data.insert(
        0,
        "rank",
        range(1, len(table_data) + 1)
    )

    columns = [

        {"name": "Rank", "id": "rank",
         "type": "numeric"},

        {"name": "State / UT", "id": "state"},

        {"name": "Total Records", "id": "total_startups",
         "type": "numeric"},

        {"name": "Approved", "id": "approved_startups",
         "type": "numeric"},

        {"name": "Cancelled", "id": "cancelled_startups",
         "type": "numeric"},

        {"name": "Expired", "id": "expired_startups",
         "type": "numeric"},

        {"name": "Approval (%)", "id": "approval_percentage",
         "type": "numeric"}
    ]

    if status_selected:
        table_data["approval_percentage"] = None

    conditional_styles = [

        {
            "if": {"row_index": "odd"},
            "backgroundColor": "#152235"
        }
    ]

    if not status_selected and pd.notna(benchmark):

        table_data["benchmark_gap"] = (
            table_data["approval_percentage"]
            - benchmark
        ).round(2)

        columns.append({

            "name": "Benchmark Gap (pp)",
            "id": "benchmark_gap",
            "type": "numeric"
        })

        conditional_styles.extend([

            {
                "if": {
                    "filter_query": "{benchmark_gap} >= 0",
                    "column_id": "benchmark_gap"
                },
                "color": COLORS["teal"]
            },

            {
                "if": {
                    "filter_query": "{benchmark_gap} < 0",
                    "column_id": "benchmark_gap"
                },
                "color": COLORS["red"]
            }
        ])

    for column in columns:
        if column.get("type") == "numeric":
            if column["id"] in ("approval_percentage", "benchmark_gap"):
                column["format"] = Format(precision=2, scheme=Scheme.fixed, nully="N/A")
            else:
                column["format"] = Format(precision=0, scheme=Scheme.fixed, group=Group.yes)

    return create_performance_explorer(
        "geo", "geo-state-table", table_data.astype(object).where(pd.notna(table_data), None).to_dict("records"),
        columns, conditional_styles[1:]
    )


# =========================================================
# 10. COMPLETE GEOGRAPHICAL PAGE
# =========================================================

@profile_geography
def create_map_section(states, summary, benchmark, national_total, status_selected,
                       map_metric="total_startups"):
    # Start with the existing volume map to preserve its exact visual palette.
    fig = create_india_map(states, status_selected=status_selected)
    _layout(fig, clickmode='event', margin=dict(l=0, r=10, t=48, b=0))

    if not status_selected and not states.empty:
        volume = states['total_startups'].astype(float).tolist()
        approval = states['approval_percentage'].astype(float).tolist()
        trace = fig['data'][1]
        volume_scale = list(trace['colorscale'])
        approval_scale = [
            [0, '#3B172B'], [0.4, '#7C3AED'],
            [0.7, '#0891B2'], [1, '#2DD4BF']
        ]
        approval_active = map_metric == "approval_percentage"

        _layout(fig, updatemenus=[dict(
            type='buttons', direction='right', x=0, y=1.08,
            xanchor='left', yanchor='top',
            active=1 if approval_active else 0,
            showactive=True, bgcolor='#0D1726', bordercolor='#22D3EE',
            borderwidth=1, font=dict(color='#E2E8F0', size=12),
            pad=dict(r=8, t=4, b=4, l=4),
            buttons=[
                dict(label='Startup volume', method='restyle', args=[
                    {'z': [volume], 'zmin': 0, 'zmax': max(max(volume), 1),
                     'colorscale': [volume_scale],
                     'colorbar.title.text': 'Records'}, [1]
                ]),
                dict(label='Approval rate', method='restyle', args=[
                    {'z': [approval], 'zmin': 0, 'zmax': 100,
                     'colorscale': [approval_scale],
                     'colorbar.title.text': 'Approval %'}, [1]
                ])
            ]
        )])

        # The active button alone does not set the actual trace data.
        # Restore the matching values, scale and colorbar as well.
        if approval_active:
            trace.update(z=approval, zmin=0, zmax=100, colorscale=approval_scale)
            trace['colorbar']['title']['text'] = 'Approval %'

    leader = states.loc[states['total_startups'].idxmax()] if not states.empty else {'state': 'N/A', 'total_startups': 0, 'approved_startups': 0, 'approval_percentage': None}
    total = int(leader['total_startups'])
    rate = float(leader['approval_percentage']) if not status_selected and pd.notna(leader['approval_percentage']) else None
    share = 100 * total / float(national_total) if not states.empty and pd.notna(national_total) and (national_total > 0) else None
    benchmark_gap = round(rate - benchmark, 2) if rate is not None and pd.notna(benchmark) else None
    if benchmark_gap is None:
        benchmark_color = COLORS['muted']
    elif benchmark_gap > 0:
        benchmark_color = COLORS['teal']
    elif benchmark_gap < 0:
        benchmark_color = COLORS['red']
    else:
        benchmark_color = COLORS['muted']

    def metric(label, value, color):
        return html.Div([html.Div(label, className='geo-spot-label'), html.Div(value, className='geo-spot-value', style={'color': color})], className='geo-spot-metric')
    return dbc.Row([dbc.Col(dbc.Card(dbc.CardBody([html.H5('India Startup Distribution', className='chart-title'), html.P('Click a region to select it. Click the selected region again to restore all regions.', className='chart-subtitle'), dcc.Graph(id='india-choropleth', figure=fig, responsive=True, config={'displayModeBar': False, 'scrollZoom': False, 'responsive': True}, className='dashboard-chart', style={'height': '580px', 'width': '100%', 'flexShrink': 0}), html.P('Muted regions have no matching records. Approval mode requires All statuses.', className='chart-subtitle mb-0')]), className='chart-card glass-panel h-100'), xs=12, xl=8), dbc.Col(dbc.Card(dbc.CardBody([html.Div('REGIONAL SPOTLIGHT', className='geo-spot-label'), html.H4(str(leader['state']), className='geo-spot-name'), html.P('Leading region within current filters', className='chart-subtitle'), metric('Recognition records', f'{total:,}', COLORS['cyan']), metric('Approved records', f"{int(leader['approved_startups']):,}", COLORS['teal']), metric('Approval rate', f'{rate:.2f}%' if rate is not None else 'N/A', COLORS['teal']), metric('National cohort share', f'{share:.2f}%' if share is not None else 'N/A', COLORS['purple']), metric('National benchmark gap', f'{benchmark_gap:+.2f} pp' if benchmark_gap is not None else 'N/A', benchmark_color), html.P('National cohort respects year and industry, across all states and statuses.', className='chart-subtitle mb-0')]), id='geo-spotlight', className='glass-panel geo-spotlight h-100'), xs=12, xl=4)], className='g-3 mb-4')


@profile_geography
def create_geography_page(filters=None, map_metric="total_startups"):

    filters = filters or {}

    data = get_geography_data(filters)

    summary = data["summary"].iloc[0] if not data["summary"].empty else {}
    states = data["states"]
    cities = data["cities"]
    if states.empty:
        summary = {"active_states": 0, "leading_state": "N/A", "leading_state_count": 0, "total_startups": 0}

    benchmark = data["benchmark"].iloc[0][
        "national_approval_percentage"
    ]

    status_selected = filters.get("status") not in (
        None, "", "__ALL__"
    )

    benchmark = (
        float(benchmark)
        if pd.notna(benchmark)
        else None
    )

    national_total = data["benchmark"].iloc[0]["national_total"]
    share = (100 * int(summary["leading_state_count"]) / int(national_total)
             if not states.empty and pd.notna(national_total) and national_total > 0 else None)

    share_text = (
        f"{share:.2f}%"
        if pd.notna(share)
        else "N/A"
    )

    # KPI section

    kpi_row = dbc.Row([

        dbc.Col(

            create_geo_kpi(

                "STATES / UTs",

                f"{int(summary['active_states']):,}",

                "Regions in selected records",

                "bi-geo-alt",

                COLORS["cyan"],
                component_id="geo-kpi-states"
            ),

            xs=12, sm=6, xl=3
        ),

        dbc.Col(

            create_geo_kpi(

                "LEADING STATE",

                summary["leading_state"],

                f"{int(summary['leading_state_count']):,} "
                "recognition records",

                "bi-trophy",

                COLORS["teal"],
                component_id="geo-kpi-leader"
            ),

            xs=12, sm=6, xl=3
        ),

        dbc.Col(

            create_geo_kpi(

                "STARTUP RECORDS",

                f"{int(summary['total_startups']):,}",

                "Selected geographical population",

                "bi-buildings",

                COLORS["purple"],
                component_id="geo-kpi-total"
            ),

            xs=12, sm=6, xl=3
        ),

        dbc.Col(

            create_geo_kpi(

                "LEADING STATE SHARE",

                share_text,

                "Leading state records / national cohort",

                "bi-pie-chart",

                COLORS["yellow"],
                component_id="geo-kpi-share"
            ),

            xs=12, sm=6, xl=3
        )

    ], className="g-3 mb-4")


    # Benchmark section

    if status_selected or benchmark is None or states.empty:
        message = ("No matching records" if states.empty else
                   "Select All statuses to compare regional approval percentages." if status_selected else
                   "National benchmark unavailable")
        benchmark_panel = create_geo_chart("Regional Benchmark", message,
            empty_geo_figure(message), component_id="geo-benchmark")
    else:
        benchmark_panel = create_geo_chart("Regional Benchmark",
            f"National approval benchmark: {benchmark:.2f}%",
            create_benchmark_chart(states, benchmark), component_id="geo-benchmark")

    return html.Div([
        dbc.Alert("No geographical records match the selected filters.", id="geo-empty-alert", color="warning", is_open=states.empty),

        kpi_row,

        create_map_section(states, summary, benchmark, national_total, status_selected, map_metric=map_metric),

        html.H3("Regional Intelligence", className="section-title"),

        html.P(

            "Geographical concentration and "
            "recognition performance",

            className="section-description mb-4"
        ),

        dbc.Row([

            dbc.Col(

                create_geo_chart(

                    "Leading Startup States",

                    "Top 10 states by recognition volume",

                    create_state_ranking(states, status_selected),
                    component_id="geo-state-ranking"
                ),

                xs=12, xl=6
            ),

            dbc.Col(

                benchmark_panel,

                xs=12, xl=6
            )

        ], className="g-3 mb-4"),

        dbc.Row([

            dbc.Col(

                create_geo_chart(

                    "Leading Startup Cities",

                    "Top 10 qualifying cities "
                    "within the selected filters",

                    create_city_ranking(cities, status_selected),
                    component_id="geo-city-ranking",
                    height=440
                ),

                xs=12, xl=6
            ),

            dbc.Col(

                create_geo_chart(

                    "Regional Recognition Status",

                    "Status composition of leading states",

                    create_status_composition(states),
                    component_id="geo-status-composition",
                    height=440
                ),

                xs=12, xl=6
            )

        ], className="g-3 mb-4"),

        dbc.Card(

            dbc.CardBody([

                html.H5(
                    "State Performance Intelligence",
                    className="section-title"
                ),

                html.P(

                    "Search, sort and compare "
                    "regional recognition metrics",

                    className="section-description"
                ),

                create_state_table(
                    states,
                    benchmark,
                    status_selected
                )

            ]),

            className="glass-panel mb-4"
        ),

        dbc.Card(

            dbc.CardBody([

                html.H5([

                    html.I(
                        className="bi bi-info-circle me-2"
                    ),

                    "Data Interpretation"

                ], style={"color": COLORS["cyan"]}),

                html.P(

                    "The national benchmark respects "
                    "financial year and industry filters "
                    "but excludes state and status filters."
                ),

                html.P(

                    "Leading state share measures the leading state’s selected "
                    "records against the corresponding "
                    "national cohort across all statuses."
                ),

                html.P(

                    "City rankings exclude missing, "
                    "generic and flagged city values. "
                    "Original city naming variants "
                    "are retained."
                ),

                html.P(

                    "Recognition status does not "
                    "represent startup business "
                    "success or failure.",

                    className="mb-0"
                )

            ]),

            className="glass-panel"
        )

    ], id="geography-page-root", className="geography-page")
