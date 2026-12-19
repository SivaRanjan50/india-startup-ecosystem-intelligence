from dash import html, dcc, dash_table
from dash.dash_table.Format import Format, Scheme, Group, Symbol
import dash_bootstrap_components as dbc
from functools import wraps
from time import perf_counter
from copy import deepcopy
import pandas as pd
from data import get_recognition_data as _get_recognition_data
DARK_TEMPLATE = {'data': {'bar': [{'error_x': {'color': '#f2f5fa'},
                   'error_y': {'color': '#f2f5fa'},
                   'marker': {'line': {'color': 'rgb(17,17,17)', 'width': 0.5},
                              'pattern': {'fillmode': 'overlay', 'size': 10, 'solidity': 0.2}},
                   'type': 'bar'}],
          'barpolar': [{'marker': {'line': {'color': 'rgb(17,17,17)', 'width': 0.5},
                                   'pattern': {'fillmode': 'overlay', 'size': 10, 'solidity': 0.2}},
                        'type': 'barpolar'}],
          'carpet': [{'aaxis': {'endlinecolor': '#A2B1C6',
                                'gridcolor': '#506784',
                                'linecolor': '#506784',
                                'minorgridcolor': '#506784',
                                'startlinecolor': '#A2B1C6'},
                      'baxis': {'endlinecolor': '#A2B1C6',
                                'gridcolor': '#506784',
                                'linecolor': '#506784',
                                'minorgridcolor': '#506784',
                                'startlinecolor': '#A2B1C6'},
                      'type': 'carpet'}],
          'choropleth': [{'colorbar': {'outlinewidth': 0, 'ticks': ''}, 'type': 'choropleth'}],
          'contour': [{'colorbar': {'outlinewidth': 0, 'ticks': ''},
                       'colorscale': [[0.0, '#0d0887'],
                                      [0.1111111111111111, '#46039f'],
                                      [0.2222222222222222, '#7201a8'],
                                      [0.3333333333333333, '#9c179e'],
                                      [0.4444444444444444, '#bd3786'],
                                      [0.5555555555555556, '#d8576b'],
                                      [0.6666666666666666, '#ed7953'],
                                      [0.7777777777777778, '#fb9f3a'],
                                      [0.8888888888888888, '#fdca26'],
                                      [1.0, '#f0f921']],
                       'type': 'contour'}],
          'contourcarpet': [{'colorbar': {'outlinewidth': 0, 'ticks': ''},
                             'type': 'contourcarpet'}],
          'heatmap': [{'colorbar': {'outlinewidth': 0, 'ticks': ''},
                       'colorscale': [[0.0, '#0d0887'],
                                      [0.1111111111111111, '#46039f'],
                                      [0.2222222222222222, '#7201a8'],
                                      [0.3333333333333333, '#9c179e'],
                                      [0.4444444444444444, '#bd3786'],
                                      [0.5555555555555556, '#d8576b'],
                                      [0.6666666666666666, '#ed7953'],
                                      [0.7777777777777778, '#fb9f3a'],
                                      [0.8888888888888888, '#fdca26'],
                                      [1.0, '#f0f921']],
                       'type': 'heatmap'}],
          'histogram': [{'marker': {'pattern': {'fillmode': 'overlay',
                                                'size': 10,
                                                'solidity': 0.2}},
                         'type': 'histogram'}],
          'histogram2d': [{'colorbar': {'outlinewidth': 0, 'ticks': ''},
                           'colorscale': [[0.0, '#0d0887'],
                                          [0.1111111111111111, '#46039f'],
                                          [0.2222222222222222, '#7201a8'],
                                          [0.3333333333333333, '#9c179e'],
                                          [0.4444444444444444, '#bd3786'],
                                          [0.5555555555555556, '#d8576b'],
                                          [0.6666666666666666, '#ed7953'],
                                          [0.7777777777777778, '#fb9f3a'],
                                          [0.8888888888888888, '#fdca26'],
                                          [1.0, '#f0f921']],
                           'type': 'histogram2d'}],
          'histogram2dcontour': [{'colorbar': {'outlinewidth': 0, 'ticks': ''},
                                  'colorscale': [[0.0, '#0d0887'],
                                                 [0.1111111111111111, '#46039f'],
                                                 [0.2222222222222222, '#7201a8'],
                                                 [0.3333333333333333, '#9c179e'],
                                                 [0.4444444444444444, '#bd3786'],
                                                 [0.5555555555555556, '#d8576b'],
                                                 [0.6666666666666666, '#ed7953'],
                                                 [0.7777777777777778, '#fb9f3a'],
                                                 [0.8888888888888888, '#fdca26'],
                                                 [1.0, '#f0f921']],
                                  'type': 'histogram2dcontour'}],
          'mesh3d': [{'colorbar': {'outlinewidth': 0, 'ticks': ''}, 'type': 'mesh3d'}],
          'parcoords': [{'line': {'colorbar': {'outlinewidth': 0, 'ticks': ''}},
                         'type': 'parcoords'}],
          'pie': [{'automargin': True, 'type': 'pie'}],
          'scatter': [{'marker': {'line': {'color': '#283442'}}, 'type': 'scatter'}],
          'scatter3d': [{'line': {'colorbar': {'outlinewidth': 0, 'ticks': ''}},
                         'marker': {'colorbar': {'outlinewidth': 0, 'ticks': ''}},
                         'type': 'scatter3d'}],
          'scattercarpet': [{'marker': {'colorbar': {'outlinewidth': 0, 'ticks': ''}},
                             'type': 'scattercarpet'}],
          'scattergeo': [{'marker': {'colorbar': {'outlinewidth': 0, 'ticks': ''}},
                          'type': 'scattergeo'}],
          'scattergl': [{'marker': {'line': {'color': '#283442'}}, 'type': 'scattergl'}],
          'scattermap': [{'marker': {'colorbar': {'outlinewidth': 0, 'ticks': ''}},
                          'type': 'scattermap'}],
          'scattermapbox': [{'marker': {'colorbar': {'outlinewidth': 0, 'ticks': ''}},
                             'type': 'scattermapbox'}],
          'scatterpolar': [{'marker': {'colorbar': {'outlinewidth': 0, 'ticks': ''}},
                            'type': 'scatterpolar'}],
          'scatterpolargl': [{'marker': {'colorbar': {'outlinewidth': 0, 'ticks': ''}},
                              'type': 'scatterpolargl'}],
          'scatterternary': [{'marker': {'colorbar': {'outlinewidth': 0, 'ticks': ''}},
                              'type': 'scatterternary'}],
          'surface': [{'colorbar': {'outlinewidth': 0, 'ticks': ''},
                       'colorscale': [[0.0, '#0d0887'],
                                      [0.1111111111111111, '#46039f'],
                                      [0.2222222222222222, '#7201a8'],
                                      [0.3333333333333333, '#9c179e'],
                                      [0.4444444444444444, '#bd3786'],
                                      [0.5555555555555556, '#d8576b'],
                                      [0.6666666666666666, '#ed7953'],
                                      [0.7777777777777778, '#fb9f3a'],
                                      [0.8888888888888888, '#fdca26'],
                                      [1.0, '#f0f921']],
                       'type': 'surface'}],
          'table': [{'cells': {'fill': {'color': '#506784'}, 'line': {'color': 'rgb(17,17,17)'}},
                     'header': {'fill': {'color': '#2a3f5f'}, 'line': {'color': 'rgb(17,17,17)'}},
                     'type': 'table'}]},
 'layout': {'annotationdefaults': {'arrowcolor': '#f2f5fa', 'arrowhead': 0, 'arrowwidth': 1},
            'autotypenumbers': 'strict',
            'coloraxis': {'colorbar': {'outlinewidth': 0, 'ticks': ''}},
            'colorscale': {'diverging': [[0, '#8e0152'],
                                         [0.1, '#c51b7d'],
                                         [0.2, '#de77ae'],
                                         [0.3, '#f1b6da'],
                                         [0.4, '#fde0ef'],
                                         [0.5, '#f7f7f7'],
                                         [0.6, '#e6f5d0'],
                                         [0.7, '#b8e186'],
                                         [0.8, '#7fbc41'],
                                         [0.9, '#4d9221'],
                                         [1, '#276419']],
                           'sequential': [[0.0, '#0d0887'],
                                          [0.1111111111111111, '#46039f'],
                                          [0.2222222222222222, '#7201a8'],
                                          [0.3333333333333333, '#9c179e'],
                                          [0.4444444444444444, '#bd3786'],
                                          [0.5555555555555556, '#d8576b'],
                                          [0.6666666666666666, '#ed7953'],
                                          [0.7777777777777778, '#fb9f3a'],
                                          [0.8888888888888888, '#fdca26'],
                                          [1.0, '#f0f921']],
                           'sequentialminus': [[0.0, '#0d0887'],
                                               [0.1111111111111111, '#46039f'],
                                               [0.2222222222222222, '#7201a8'],
                                               [0.3333333333333333, '#9c179e'],
                                               [0.4444444444444444, '#bd3786'],
                                               [0.5555555555555556, '#d8576b'],
                                               [0.6666666666666666, '#ed7953'],
                                               [0.7777777777777778, '#fb9f3a'],
                                               [0.8888888888888888, '#fdca26'],
                                               [1.0, '#f0f921']]},
            'colorway': ['#636efa',
                         '#EF553B',
                         '#00cc96',
                         '#ab63fa',
                         '#FFA15A',
                         '#19d3f3',
                         '#FF6692',
                         '#B6E880',
                         '#FF97FF',
                         '#FECB52'],
            'font': {'color': '#f2f5fa'},
            'geo': {'bgcolor': 'rgb(17,17,17)',
                    'lakecolor': 'rgb(17,17,17)',
                    'landcolor': 'rgb(17,17,17)',
                    'showlakes': True,
                    'showland': True,
                    'subunitcolor': '#506784'},
            'hoverlabel': {'align': 'left'},
            'hovermode': 'closest',
            'mapbox': {'style': 'dark'},
            'paper_bgcolor': 'rgb(17,17,17)',
            'plot_bgcolor': 'rgb(17,17,17)',
            'polar': {'angularaxis': {'gridcolor': '#506784', 'linecolor': '#506784', 'ticks': ''},
                      'bgcolor': 'rgb(17,17,17)',
                      'radialaxis': {'gridcolor': '#506784', 'linecolor': '#506784', 'ticks': ''}},
            'scene': {'xaxis': {'backgroundcolor': 'rgb(17,17,17)',
                                'gridcolor': '#506784',
                                'gridwidth': 2,
                                'linecolor': '#506784',
                                'showbackground': True,
                                'ticks': '',
                                'zerolinecolor': '#C8D4E3'},
                      'yaxis': {'backgroundcolor': 'rgb(17,17,17)',
                                'gridcolor': '#506784',
                                'gridwidth': 2,
                                'linecolor': '#506784',
                                'showbackground': True,
                                'ticks': '',
                                'zerolinecolor': '#C8D4E3'},
                      'zaxis': {'backgroundcolor': 'rgb(17,17,17)',
                                'gridcolor': '#506784',
                                'gridwidth': 2,
                                'linecolor': '#506784',
                                'showbackground': True,
                                'ticks': '',
                                'zerolinecolor': '#C8D4E3'}},
            'shapedefaults': {'line': {'color': '#f2f5fa'}},
            'sliderdefaults': {'bgcolor': '#C8D4E3',
                               'bordercolor': 'rgb(17,17,17)',
                               'borderwidth': 1,
                               'tickwidth': 0},
            'ternary': {'aaxis': {'gridcolor': '#506784', 'linecolor': '#506784', 'ticks': ''},
                        'baxis': {'gridcolor': '#506784', 'linecolor': '#506784', 'ticks': ''},
                        'bgcolor': 'rgb(17,17,17)',
                        'caxis': {'gridcolor': '#506784', 'linecolor': '#506784', 'ticks': ''}},
            'title': {'x': 0.05},
            'updatemenudefaults': {'bgcolor': '#506784', 'borderwidth': 0},
            'xaxis': {'automargin': True,
                      'gridcolor': '#283442',
                      'linecolor': '#506784',
                      'ticks': '',
                      'title': {'standoff': 15},
                      'zerolinecolor': '#283442',
                      'zerolinewidth': 2},
            'yaxis': {'automargin': True,
                      'gridcolor': '#283442',
                      'linecolor': '#506784',
                      'ticks': '',
                      'title': {'standoff': 15},
                      'zerolinecolor': '#283442',
                      'zerolinewidth': 2}}}

# Lightweight chart construction; no Plotly graph-object validation on request.
def _trace(kind, **kwargs):
    result = {'type': kind}
    for key, value in kwargs.items():
        if key == 'marker_color':
            result.setdefault('marker', {})['color'] = value
        else:
            result[key] = value
    return result

class _figure(dict):
    def __init__(self, trace=None):
        super().__init__(data=[] if trace is None else [trace], layout={})
    def update_layout(self, **kwargs):
        self['layout'].update(kwargs)
    def update_xaxes(self, **kwargs):
        self['layout'].setdefault('xaxis', {}).update(kwargs)
    def update_yaxes(self, **kwargs):
        self['layout'].setdefault('yaxis', {}).update(kwargs)
    def add_annotation(self, **kwargs):
        self['layout'].setdefault('annotations', []).append(kwargs)
    def add_scatter(self, **kwargs):
        self['data'].append(_trace('scatter', **kwargs))
    def add_bar(self, **kwargs):
        self['data'].append(_trace('bar', **kwargs))

def profile_recognition(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        start = perf_counter()
        try:
            return func(*args, **kwargs)
        finally:
            print(f'[RECOGNITION PROFILE] {func.__name__}={(perf_counter()-start)*1000:.2f} ms')
    return wrapper

get_recognition_data = profile_recognition(_get_recognition_data)

TEAL, AMBER, RED, CYAN = ('#2DD4BF', '#FBBF24', '#FB7185', '#22D3EE')
COLORS = [TEAL, AMBER, RED]
STATUS = [('Approved', 'approved_startups', 'approval_percentage'), ('Cancelled', 'cancelled_startups', 'cancellation_percentage'), ('Expired', 'expired_startups', 'expiry_percentage')]
MIN_COHORT = 100

@profile_recognition
def theme(fig, height=320):
    fig.update_layout(template=deepcopy(DARK_TEMPLATE), paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)', height=height, margin=dict(l=12, r=16, t=20, b=45), font=dict(family='Segoe UI', size=11, color='#CBD5E1'), legend=dict(orientation='h', y=-0.18), hoverlabel=dict(bgcolor='#142238'))
    fig.update_xaxes(gridcolor='rgba(148,163,184,.12)', automargin=True)
    fig.update_yaxes(gridcolor='rgba(148,163,184,.12)', automargin=True)
    return fig

@profile_recognition
def empty(message='No matching records', height=180):
    f = _figure()
    f.add_annotation(text=message, x=0.5, y=0.5, xref='paper', yref='paper', showarrow=False)
    f.update_xaxes(visible=False)
    f.update_yaxes(visible=False)
    return theme(f, height)

def panel(title, subtitle, content):
    return html.Div([html.H5(title), html.P(subtitle), content], className='glass-panel rec-panel')

def graph(fig):
    return dcc.Graph(figure=fig, config={'displayModeBar': False, 'responsive': True}, style={'height': str(fig['layout']['height']) + 'px', 'width': '100%'})

def pct(v):
    return 'N/A' if pd.isna(v) else f'{v:.2f}%'

@profile_recognition
def timeline(df, selected):
    if df.empty:
        return empty()
    if len(df) == 1:
        r = df.iloc[0]
        f = _figure(_trace('bar', x=[r[c if selected else rate] for _, c, rate in STATUS], y=[label for label, _, _ in STATUS], orientation='h', marker_color=COLORS, width=0.42, text=[f'{int(r[c]):,}' if selected else pct(r[rate]) for _, c, rate in STATUS], textposition='auto'))
        f.update_xaxes(title='Records' if selected else 'Share (%)', range=None if selected else [0, 100], rangemode='tozero')
        f.update_yaxes(autorange='reversed')
        return theme(f, 270)
    f = _figure()
    x = [str(y) + ('*' if y == '2026-27' else '') for y in df.recognition_financial_year]
    for (label, count, rate), color in zip(STATUS, COLORS):
        if selected and (not df[count].sum()):
            continue
        f.add_scatter(x=x, y=df[count if selected else rate], name=label, mode='lines+markers', line=dict(color=color, width=2.5), hovertemplate='%{x}<br>%{y:,.2f}' + ('' if selected else '%') + '<extra>' + label + '</extra>')
    f.update_yaxes(title='Records' if selected else 'Share (%)', rangemode='tozero', range=None if selected else [0, 100])
    return theme(f)

@profile_recognition
def donut(s):
    n = int(s.non_approval_startups)
    if not n:
        return empty('No non-approval records')
    f = _figure(_trace('pie', labels=['Expired', 'Cancelled'], values=[int(s.expired_startups), int(s.cancelled_startups)], hole=0.76, sort=False, marker=dict(colors=[RED, AMBER]), textinfo='none', hovertemplate='%{label}<br>%{value:,} (%{percent})<extra></extra>'))
    f.add_annotation(text=f'<b>{100 * s.expired_startups / n:.2f}%</b><br>Expiry share', x=0.5, y=0.5, showarrow=False, font=dict(size=15))
    return theme(f, 270)

@profile_recognition
def benchmark(df, key, selected):
    if selected:
        return empty('Select all statuses for benchmarking')
    d = df[df.total_startups >= MIN_COHORT].sort_values('total_startups', ascending=False).head(10).sort_values('benchmark_gap_pp')
    if d.empty:
        return empty('No cohorts with at least 100 records')
    f = _figure(_trace('bar', x=d.benchmark_gap_pp, y=d[key], orientation='h', width=0.48, text=[f'{x:+.2f} pp' for x in d.benchmark_gap_pp], textposition='outside', cliponaxis=False, marker_color=[TEAL if x >= 0 else RED for x in d.benchmark_gap_pp], customdata=d[['total_startups', 'approval_percentage']].values, hovertemplate='%{y}<br>Gap: %{x:.3f} pp<br>Records: %{customdata[0]:,}<br>Approval: %{customdata[1]:.2f}%<extra></extra>'))
    limit = max(1, float(d.benchmark_gap_pp.abs().max()) * 1.45)
    f.update_xaxes(title='Benchmark gap (pp)', zeroline=True, range=[-limit, limit])
    f.update_yaxes(range=[-max(1, (10 - len(d)) / 2), len(d) - 1 + max(1, (10 - len(d)) / 2)])
    return theme(f, 370)

@profile_recognition
def concentration(df):
    d = df.sort_values('non_approval_startups', ascending=False).head(8)
    d = d[d.non_approval_startups > 0].iloc[::-1]
    if d.empty:
        return empty('No non-approval records', 370)
    f = _figure()
    for label, col, color in [('Expired', 'expired_startups', RED), ('Cancelled', 'cancelled_startups', AMBER)]:
        f.add_bar(x=d[col], y=d.industry, name=label, orientation='h', width=0.48, marker_color=color)
    f.update_layout(barmode='stack')
    f.update_yaxes(range=[-max(0.6, (8 - len(d)) / 2), len(d) - 1 + max(0.6, (8 - len(d)) / 2)])
    return theme(f, 370)

@profile_recognition
def matrix(data, selected):
    d = data['cohorts']
    states = data['states'].nlargest(12, 'total_startups').state
    industries = data['industries'].nlargest(12, 'total_startups').industry
    d = d[d.state.isin(states) & d.industry.isin(industries)]
    if d.empty:
        return empty(height=420)
    v = 'total_startups' if selected else 'benchmark_gap_pp'
    d = d.copy()
    if not selected:
        d.loc[d.total_startups < MIN_COHORT, v] = float('nan')
    z = d.pivot(index='state', columns='industry', values=v).reindex(index=states, columns=industries)
    if z.isna().all().all():
        return empty('No eligible cohorts', 420)
    f = _figure(_trace('heatmap', x=z.columns.tolist(), y=z.index.tolist(), z=z.values, colorscale='Teal' if selected else [[0, RED], [0.5, '#24364a'], [1, TEAL]], zmin=0 if selected else -max(1, float(z.abs().max().max())), zmax=max(1, float(z.max().max())) if selected else max(1, float(z.abs().max().max())), colorbar=dict(title='Records' if selected else 'Gap (pp)', tickformat=',d' if selected else '.1f'), hoverongaps=False, hovertemplate='%{y}<br>%{x}<br>%{z:,.2f}' + (' records' if selected else ' pp vs benchmark') + '<extra></extra>'))
    f.update_xaxes(tickangle=-35)
    return theme(f, 470)
RECOGNITION_COLUMNS = ['state', 'industry', 'total_startups', 'approved_startups', 'cancelled_startups', 'expired_startups', 'approval_percentage', 'non_approval_percentage', 'benchmark_gap_pp']

def select_recognition_rows(df, search=None, sort_by=None):
    d = df.reindex(columns=RECOGNITION_COLUMNS).copy().round(2)
    if search and str(search).strip():
        term = str(search).strip()
        mask = d.astype('string').apply(lambda col: col.str.contains(term, case=False, regex=False, na=False)).any(axis=1)
        d = d.loc[mask]
    valid = [s for s in sort_by or [] if s.get('column_id') in RECOGNITION_COLUMNS and s.get('direction') in ('asc', 'desc')]
    if valid:
        d = d.sort_values([s['column_id'] for s in valid], ascending=[s['direction'] == 'asc' for s in valid], na_position='last', kind='stable')
    return d.astype(object).where(pd.notna(d), None)

@profile_recognition
def explorer(df):
    cols = RECOGNITION_COLUMNS
    d = select_recognition_rows(df)
    table = dash_table.DataTable(id='recognition-performance-table', data=d.head(10).to_dict('records'), columns=[{'name': c.replace('_', ' ').title(), 'id': c, 'type': 'numeric' if c not in ('state', 'industry') else 'text', **({'format': Format(precision=0, scheme=Scheme.fixed, group=Group.yes)} if c.endswith('startups') else {'format': Format(precision=2, scheme=Scheme.fixed, nully='N/A', symbol=Symbol.yes, symbol_suffix='%' if c.endswith('percentage') else ' pp')} if c.endswith(('percentage', '_pp')) else {})} for c in cols], page_size=10, page_current=0, page_count=(len(d) + 9) // 10, page_action='custom', sort_action='custom', sort_mode='multi', sort_by=[], filter_action='none', style_table={'overflowX': 'auto'}, style_header={'backgroundColor': '#17263A', 'color': '#22D3EE', 'fontWeight': '600', 'border': '1px solid #26384D'}, style_cell={'backgroundColor': '#101B2B', 'color': '#E2E8F0', 'border': '1px solid #243449', 'padding': '12px', 'fontFamily': 'Segoe UI, Arial, sans-serif', 'fontSize': '13px', 'textAlign': 'right', 'minWidth': '90px', 'whiteSpace': 'normal', 'height': 'auto'}, style_cell_conditional=[{'if': {'column_id': col}, 'textAlign': 'left', 'minWidth': '160px'} for col in ('state', 'industry')], style_data_conditional=[{'if': {'row_index': 'odd'}, 'backgroundColor': '#152235'}])
    return html.Div([
        html.Div([
            dbc.Input(id='recognition-table-search', placeholder='Search records...', type='search', debounce=True, value='', className='pe-search'),
            dbc.Button([html.I(className='bi bi-download me-2'), 'Download CSV'], id='recognition-table-export', n_clicks=0, className='pe-download'),
        ], className='pe-toolbar'),
        dcc.Download(id='recognition-table-download'),
        html.Div(f'{len(d):,} matching records', id='recognition-table-count', className='pe-count'),
        table,
    ], className='performance-explorer')

@profile_recognition
def insight_cards(data, s, selected):
    total = int(s.total_startups)
    if not total:
        return html.P('No matching records.')
    cards = []

    def add(label, value, note, color=CYAN):
        cards.append(html.Div([html.Small(label), html.H4(value, style={'color': color}), html.P(note)], className='rec-insight'))
    if selected:
        add('Selected recognition records', f'{total:,}', 'Status filter active; rates and benchmark comparisons unavailable.')
    else:
        b = data['benchmark'].iloc[0].national_approval_percentage
        gap = s.approval_percentage - b
        add('National benchmark gap', f'{gap:+.2f} pp', f'Approval {pct(s.approval_percentage)} • national {pct(b)}', TEAL if gap >= 0 else RED)
    n = int(s.non_approval_startups)
    add('Non-approval records', f'{n:,}', 'Cancelled and expired records in the selected cohort.', AMBER)
    if n:
        add('Expiry concentration', f'{100 * s.expired_startups / n:.2f}%', f'{int(s.expired_startups):,} of {n:,} non-approval records.', RED)
    d = data['cohorts']
    eligible = d[d.total_startups >= MIN_COHORT]
    if not selected and (not eligible.empty):
        r = eligible.sort_values('benchmark_gap_pp').iloc[0]
        add('Lowest eligible benchmark gap', f'{r.benchmark_gap_pp:+.2f} pp', f'{r.state} • {r.industry} • {int(r.total_startups):,} records', RED if r.benchmark_gap_pp < 0 else TEAL)
    return html.Div(cards, className='rec-insights')

@profile_recognition
def matrix_content(data, selected):
    d = data['cohorts']
    if len(d) == 1:
        r = d.iloc[0]
        eligible = r.total_startups >= MIN_COHORT
        return html.Div([html.Small('SELECTED COHORT'), html.H4(f'{r.state} / {r.industry}'), html.H2(f'{int(r.total_startups):,}' if selected else pct(r.approval_percentage) if eligible else 'N/A'), html.P('Recognition records' if selected else 'Approval share' if eligible else 'Minimum 100 records required for comparison'), html.P(f'{int(r.total_startups):,} records' + (f' • Benchmark gap {r.benchmark_gap_pp:+.2f} pp' if not selected and eligible else ''))], className='rec-cohort-profile')
    return graph(matrix(data, selected))

@profile_recognition
def create_recognition_page(filters=None):
    filters = filters or {}
    selected = filters.get('status') not in (None, '', '__ALL__')
    data = get_recognition_data(filters)
    s = data['summary'].iloc[0]
    total = int(s.total_startups)
    metrics = [('Recognition volume', f'{total:,}', 'Selected records', CYAN)] + [(label + ' rate', pct(s[rate]), f'{int(s[count]):,} records', color) for (label, count, rate), color in zip(STATUS, COLORS)]
    strip = html.Div([html.Div([html.Small(label), html.H2(value), html.Small(note)], className='rec-metric', style={'--rec-accent': color}) for label, value, note, color in metrics], className='glass-panel rec-strip')
    diag = dbc.Row([dbc.Col([html.Small('NON-APPROVAL RECORDS'), html.H2(f'{int(s.non_approval_startups):,}', className='mt-2'), html.P(f'Expired: {int(s.expired_startups):,}', style={'color': RED}), html.P(f'Cancelled: {int(s.cancelled_startups):,}', style={'color': AMBER})], xs=12, lg=5), dbc.Col(graph(donut(s)), xs=12, lg=7)], align='center')

    def col(title, subtitle, fig, width):
        return dbc.Col(panel(title, subtitle, graph(fig)), xs=12, xl=width)
    insight = 'No matching records.' if not total else 'Status filter active: rates and benchmark comparisons are unavailable.' if selected else f"Approval share is {pct(s.approval_percentage)} against a national benchmark of {pct(data['benchmark'].iloc[0].national_approval_percentage)}. Expired records account for {100 * s.expired_startups / s.non_approval_startups:.2f}% of non-approval records." if s.non_approval_startups else f'Approval share is {pct(s.approval_percentage)}; no non-approval records in this cohort.'
    return html.Div([dbc.Alert('No records match the selected filters.', color='warning', is_open=not total), strip, dbc.Row([col('Recognition Performance Timeline', 'Financial-year cohorts • * partial FY 2026–27', timeline(data['yearly'], selected), 7), dbc.Col(panel('Non-Approval Diagnostics', 'Composition of selected non-approval records', diag), xs=12, xl=5)], className='g-3 mb-3'), dbc.Row([col('Regional Benchmark', 'Top-volume eligible regions • minimum 100 records', benchmark(data['states'], 'state', selected), 4), col('Industry Benchmark', 'Top-volume eligible industries • minimum 100 records', benchmark(data['industries'], 'industry', selected), 4), col('Status Concentration', 'Top industries by non-approval count', concentration(data['industries']), 4)], className='g-3 mb-3'), dbc.Row([dbc.Col(panel('State × Industry Performance Matrix', 'Top 12 by volume per dimension • benchmark gap requires 100 records; status filter shows volume', matrix_content(data, selected)), xs=12, xl=8), dbc.Col(panel('Recognition Intelligence Insights', 'Selected cohort findings', insight_cards(data, s, selected)), xs=12, xl=4)], className='g-3 mb-3'), panel('Recognition Performance Explorer', 'All observed state–industry cohorts • search, sort and export CSV', explorer(data['cohorts'])), html.P('Interpretation: recorded status is not business success or a historical transition. Older cohorts have had more time to expire. National benchmark respects financial year only. Minimum 100 records is a descriptive display rule, not a statistical significance test.', className='rec-note mt-3')], className='rec-page')
