from functools import wraps
from time import perf_counter


def profile_overview(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        start = perf_counter()
        try:
            return func(*args, **kwargs)
        finally:
            print(f"[OVERVIEW PROFILE] {func.__name__}={(perf_counter() - start) * 1000:.2f} ms")
    return wrapper


import pandas as pd
from copy import deepcopy
import dash_bootstrap_components as dbc
from dash import html, dcc

CYAN, TEAL, VIOLET, AMBER, RED = '#22D3EE', '#2DD4BF', '#A78BFA', '#FBBF24', '#FB7185'
TEXT, MUTED, GRID = '#E2E8F0', '#94A3B8', '#263449'
PARTIAL_FY = '2026-27'

# Pre-serialized Plotly dark template; avoids first-request template initialization.
DARK_TEMPLATE = {'data': {'histogram2dcontour': [{'type': 'histogram2dcontour',
                                  'colorbar': {'outlinewidth': 0, 'ticks': ''},
                                  'colorscale': [[0.0, '#0d0887'],
                                                 [0.1111111111111111, '#46039f'],
                                                 [0.2222222222222222, '#7201a8'],
                                                 [0.3333333333333333, '#9c179e'],
                                                 [0.4444444444444444, '#bd3786'],
                                                 [0.5555555555555556, '#d8576b'],
                                                 [0.6666666666666666, '#ed7953'],
                                                 [0.7777777777777778, '#fb9f3a'],
                                                 [0.8888888888888888, '#fdca26'],
                                                 [1.0, '#f0f921']]}],
          'choropleth': [{'type': 'choropleth', 'colorbar': {'outlinewidth': 0, 'ticks': ''}}],
          'histogram2d': [{'type': 'histogram2d',
                           'colorbar': {'outlinewidth': 0, 'ticks': ''},
                           'colorscale': [[0.0, '#0d0887'],
                                          [0.1111111111111111, '#46039f'],
                                          [0.2222222222222222, '#7201a8'],
                                          [0.3333333333333333, '#9c179e'],
                                          [0.4444444444444444, '#bd3786'],
                                          [0.5555555555555556, '#d8576b'],
                                          [0.6666666666666666, '#ed7953'],
                                          [0.7777777777777778, '#fb9f3a'],
                                          [0.8888888888888888, '#fdca26'],
                                          [1.0, '#f0f921']]}],
          'heatmap': [{'type': 'heatmap',
                       'colorbar': {'outlinewidth': 0, 'ticks': ''},
                       'colorscale': [[0.0, '#0d0887'],
                                      [0.1111111111111111, '#46039f'],
                                      [0.2222222222222222, '#7201a8'],
                                      [0.3333333333333333, '#9c179e'],
                                      [0.4444444444444444, '#bd3786'],
                                      [0.5555555555555556, '#d8576b'],
                                      [0.6666666666666666, '#ed7953'],
                                      [0.7777777777777778, '#fb9f3a'],
                                      [0.8888888888888888, '#fdca26'],
                                      [1.0, '#f0f921']]}],
          'contourcarpet': [{'type': 'contourcarpet', 'colorbar': {'outlinewidth': 0, 'ticks': ''}}],
          'contour': [{'type': 'contour',
                       'colorbar': {'outlinewidth': 0, 'ticks': ''},
                       'colorscale': [[0.0, '#0d0887'],
                                      [0.1111111111111111, '#46039f'],
                                      [0.2222222222222222, '#7201a8'],
                                      [0.3333333333333333, '#9c179e'],
                                      [0.4444444444444444, '#bd3786'],
                                      [0.5555555555555556, '#d8576b'],
                                      [0.6666666666666666, '#ed7953'],
                                      [0.7777777777777778, '#fb9f3a'],
                                      [0.8888888888888888, '#fdca26'],
                                      [1.0, '#f0f921']]}],
          'surface': [{'type': 'surface',
                       'colorbar': {'outlinewidth': 0, 'ticks': ''},
                       'colorscale': [[0.0, '#0d0887'],
                                      [0.1111111111111111, '#46039f'],
                                      [0.2222222222222222, '#7201a8'],
                                      [0.3333333333333333, '#9c179e'],
                                      [0.4444444444444444, '#bd3786'],
                                      [0.5555555555555556, '#d8576b'],
                                      [0.6666666666666666, '#ed7953'],
                                      [0.7777777777777778, '#fb9f3a'],
                                      [0.8888888888888888, '#fdca26'],
                                      [1.0, '#f0f921']]}],
          'mesh3d': [{'type': 'mesh3d', 'colorbar': {'outlinewidth': 0, 'ticks': ''}}],
          'scatter': [{'marker': {'line': {'color': '#283442'}}, 'type': 'scatter'}],
          'parcoords': [{'type': 'parcoords', 'line': {'colorbar': {'outlinewidth': 0, 'ticks': ''}}}],
          'scatterpolargl': [{'type': 'scatterpolargl',
                              'marker': {'colorbar': {'outlinewidth': 0, 'ticks': ''}}}],
          'bar': [{'error_x': {'color': '#f2f5fa'},
                   'error_y': {'color': '#f2f5fa'},
                   'marker': {'line': {'color': 'rgb(17,17,17)', 'width': 0.5},
                              'pattern': {'fillmode': 'overlay', 'size': 10, 'solidity': 0.2}},
                   'type': 'bar'}],
          'scattergeo': [{'type': 'scattergeo', 'marker': {'colorbar': {'outlinewidth': 0, 'ticks': ''}}}],
          'scatterpolar': [{'type': 'scatterpolar',
                            'marker': {'colorbar': {'outlinewidth': 0, 'ticks': ''}}}],
          'histogram': [{'marker': {'pattern': {'fillmode': 'overlay', 'size': 10, 'solidity': 0.2}},
                         'type': 'histogram'}],
          'scattergl': [{'marker': {'line': {'color': '#283442'}}, 'type': 'scattergl'}],
          'scatter3d': [{'type': 'scatter3d',
                         'line': {'colorbar': {'outlinewidth': 0, 'ticks': ''}},
                         'marker': {'colorbar': {'outlinewidth': 0, 'ticks': ''}}}],
          'scattermap': [{'type': 'scattermap', 'marker': {'colorbar': {'outlinewidth': 0, 'ticks': ''}}}],
          'scattermapbox': [{'type': 'scattermapbox',
                             'marker': {'colorbar': {'outlinewidth': 0, 'ticks': ''}}}],
          'scatterternary': [{'type': 'scatterternary',
                              'marker': {'colorbar': {'outlinewidth': 0, 'ticks': ''}}}],
          'scattercarpet': [{'type': 'scattercarpet',
                             'marker': {'colorbar': {'outlinewidth': 0, 'ticks': ''}}}],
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
          'table': [{'cells': {'fill': {'color': '#506784'}, 'line': {'color': 'rgb(17,17,17)'}},
                     'header': {'fill': {'color': '#2a3f5f'}, 'line': {'color': 'rgb(17,17,17)'}},
                     'type': 'table'}],
          'barpolar': [{'marker': {'line': {'color': 'rgb(17,17,17)', 'width': 0.5},
                                   'pattern': {'fillmode': 'overlay', 'size': 10, 'solidity': 0.2}},
                        'type': 'barpolar'}],
          'pie': [{'automargin': True, 'type': 'pie'}]},
 'layout': {'autotypenumbers': 'strict',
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
            'hovermode': 'closest',
            'hoverlabel': {'align': 'left'},
            'paper_bgcolor': 'rgb(17,17,17)',
            'plot_bgcolor': 'rgb(17,17,17)',
            'polar': {'bgcolor': 'rgb(17,17,17)',
                      'angularaxis': {'gridcolor': '#506784', 'linecolor': '#506784', 'ticks': ''},
                      'radialaxis': {'gridcolor': '#506784', 'linecolor': '#506784', 'ticks': ''}},
            'ternary': {'bgcolor': 'rgb(17,17,17)',
                        'aaxis': {'gridcolor': '#506784', 'linecolor': '#506784', 'ticks': ''},
                        'baxis': {'gridcolor': '#506784', 'linecolor': '#506784', 'ticks': ''},
                        'caxis': {'gridcolor': '#506784', 'linecolor': '#506784', 'ticks': ''}},
            'coloraxis': {'colorbar': {'outlinewidth': 0, 'ticks': ''}},
            'colorscale': {'sequential': [[0.0, '#0d0887'],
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
                                               [1.0, '#f0f921']],
                           'diverging': [[0, '#8e0152'],
                                         [0.1, '#c51b7d'],
                                         [0.2, '#de77ae'],
                                         [0.3, '#f1b6da'],
                                         [0.4, '#fde0ef'],
                                         [0.5, '#f7f7f7'],
                                         [0.6, '#e6f5d0'],
                                         [0.7, '#b8e186'],
                                         [0.8, '#7fbc41'],
                                         [0.9, '#4d9221'],
                                         [1, '#276419']]},
            'xaxis': {'gridcolor': '#283442',
                      'linecolor': '#506784',
                      'ticks': '',
                      'title': {'standoff': 15},
                      'zerolinecolor': '#283442',
                      'automargin': True,
                      'zerolinewidth': 2},
            'yaxis': {'gridcolor': '#283442',
                      'linecolor': '#506784',
                      'ticks': '',
                      'title': {'standoff': 15},
                      'zerolinecolor': '#283442',
                      'automargin': True,
                      'zerolinewidth': 2},
            'scene': {'xaxis': {'backgroundcolor': 'rgb(17,17,17)',
                                'gridcolor': '#506784',
                                'linecolor': '#506784',
                                'showbackground': True,
                                'ticks': '',
                                'zerolinecolor': '#C8D4E3',
                                'gridwidth': 2},
                      'yaxis': {'backgroundcolor': 'rgb(17,17,17)',
                                'gridcolor': '#506784',
                                'linecolor': '#506784',
                                'showbackground': True,
                                'ticks': '',
                                'zerolinecolor': '#C8D4E3',
                                'gridwidth': 2},
                      'zaxis': {'backgroundcolor': 'rgb(17,17,17)',
                                'gridcolor': '#506784',
                                'linecolor': '#506784',
                                'showbackground': True,
                                'ticks': '',
                                'zerolinecolor': '#C8D4E3',
                                'gridwidth': 2}},
            'shapedefaults': {'line': {'color': '#f2f5fa'}},
            'annotationdefaults': {'arrowcolor': '#f2f5fa', 'arrowhead': 0, 'arrowwidth': 1},
            'geo': {'bgcolor': 'rgb(17,17,17)',
                    'landcolor': 'rgb(17,17,17)',
                    'subunitcolor': '#506784',
                    'showland': True,
                    'showlakes': True,
                    'lakecolor': 'rgb(17,17,17)'},
            'title': {'x': 0.05},
            'updatemenudefaults': {'bgcolor': '#506784', 'borderwidth': 0},
            'sliderdefaults': {'bgcolor': '#C8D4E3',
                               'borderwidth': 1,
                               'bordercolor': 'rgb(17,17,17)',
                               'tickwidth': 0},
            'mapbox': {'style': 'dark'}}}

def format_number(value):
    return 'N/A' if pd.isna(value) else f'{int(value):,}'

def format_percentage(value):
    return 'N/A' if pd.isna(value) else f'{value:.2f}%'

def safe_percentage(numerator, denominator):
    return 100 * numerator / denominator if pd.notna(denominator) and denominator > 0 else None

def create_empty_state():
    return html.Div([html.I(className='bi bi-inbox'), html.H4('No matching recognition records'), html.P('Adjust the global filters or reset filters to explore available data.')], className='overview-empty-state')

@profile_overview
def calculate_latest_growth(yearly):
    completed = yearly[yearly.recognition_financial_year < PARTIAL_FY].sort_values('recognition_financial_year')
    if len(completed) < 2:
        return None, 'Comparable financial years unavailable'
    p, c = completed.iloc[-2], completed.iloc[-1]
    if int(c.recognition_financial_year[:4])-int(p.recognition_financial_year[:4]) != 1 or not p.total_startups:
        return None, 'Consecutive comparable years unavailable'
    return 100*(c.total_startups-p.total_startups)/p.total_startups, f'FY {c.recognition_financial_year} vs FY {p.recognition_financial_year}'

@profile_overview
def apply_overview_chart_theme(fig, height=320):
    fig['layout'] = dict(template=deepcopy(DARK_TEMPLATE), height=height, paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)', font=dict(family='Inter, Arial, sans-serif', color=TEXT, size=12), margin=dict(l=45,r=20,t=20,b=40), hoverlabel=dict(bgcolor='#142238',bordercolor=GRID,font_color=TEXT), showlegend=False, xaxis=dict(gridcolor=GRID,tickfont=dict(color=MUTED),fixedrange=True,zeroline=False), yaxis=dict(gridcolor=GRID,tickfont=dict(color=MUTED),fixedrange=True,zeroline=False))
    return fig

@profile_overview
def create_overview_graph(fig):
    return dcc.Graph(figure=fig, config={'displayModeBar':False,'responsive':True,'scrollZoom':False}, className='overview-graph', style={'height':f"{fig['layout']['height']}px",'width':'100%'}, responsive=True)

def focus_panel(label, value, detail, metrics=(), color=CYAN):
    return html.Div([
        html.Div(label, className='overview-focus-label'),
        html.Div(value, className='overview-focus-value', style={'color':color}),
        html.P(detail, className='overview-focus-detail'),
        html.Div([html.Div([html.Span(k),html.Strong(v)]) for k,v in metrics],className='overview-focus-metrics')
    ],className='overview-focus-panel')

@profile_overview
def create_hero_sparkline(yearly):
    d=yearly[yearly.recognition_financial_year < PARTIAL_FY].sort_values('recognition_financial_year')
    if len(d)<2:
        if len(yearly)==1:
            r=yearly.iloc[0]; year=r.recognition_financial_year
            return focus_panel('REPORTING PERIOD',f'FY {year}','Partial financial year' if year>=PARTIAL_FY else 'Completed financial year', [('Recognition records',format_number(r.total_startups))])
        return focus_panel('REPORTING COVERAGE',f'{len(yearly)} financial years','Insufficient completed years for a trend.')
    fig = {'data': [dict(type='scatter', x=d.recognition_financial_year.tolist(), y=d.total_startups.tolist(), mode='lines+markers', line=dict(color=CYAN, width=3), marker=dict(size=5), fill='tozeroy', fillcolor='rgba(34,211,238,0.10)', hovertemplate='FY %{x}<br>Records: %{y:,}<extra></extra>')], 'layout': {}}
    apply_overview_chart_theme(fig,115)
    fig['layout']['margin'].update(dict(l=5, r=5, t=10, b=5))
    fig['layout']['xaxis'].update(dict(visible=False))
    fig['layout']['yaxis'].update(dict(visible=False, rangemode='tozero'))
    return create_overview_graph(fig)

def create_coverage_metric(icon,value,label):
    return html.Div([html.I(className=f'bi {icon}'),html.Div(format_number(value),className='overview-coverage-value'),html.Div(label,className='overview-coverage-label')],className='overview-coverage-item')

@profile_overview
def create_executive_hero(data):
    if data['overview'].empty: return create_empty_state()
    total=data['overview'].iloc[0].total_startups
    if not total: return create_empty_state()
    yearly=data['yearly']; growth,period=calculate_latest_growth(yearly)
    color=MUTED if growth is None or growth==0 else TEAL if growth>0 else RED
    return html.Div([
        html.Div([html.Div([html.I(className='bi bi-globe2 me-2'),'ECOSYSTEM INTELLIGENCE'],className='overview-hero-eyebrow'),],className='overview-hero-header'),
        dbc.Row([dbc.Col([html.Div('TOTAL RECOGNITION RECORDS',className='overview-hero-label'),html.H1(format_number(total),className='overview-hero-value'),html.Div('N/A' if growth is None else f'{growth:+.2f}%',className='overview-hero-growth',style={'color':color}),html.Div(period,className='overview-hero-period')],xs=12,lg=5),dbc.Col([create_hero_sparkline(yearly),html.Div('Completed-year recognition trend',className='overview-sparkline-caption') if (yearly.recognition_financial_year < PARTIAL_FY).sum()>=2 else None],xs=12,lg=7)],align='center',className='overview-hero-content'),
        html.Div([create_coverage_metric('bi-geo-alt',data['states'].state.nunique(),'States & UTs'),create_coverage_metric('bi-buildings',data['industries'].industry.nunique(),'Industries'),create_coverage_metric('bi-calendar3',yearly.recognition_financial_year.nunique(),'Financial years')],className='overview-coverage-grid')],className='overview-executive-hero')

def create_recognition_kpi(label,value,percentage,description,icon,color,footer):
    progress=max(0,min(100,float(percentage))) if pd.notna(percentage) else 0
    return html.Div([html.Div(html.I(className=f'bi {icon}'),className='overview-kpi-icon',style={'color':color,'backgroundColor':color+'15'}),html.Div(label,className='overview-kpi-label'),html.Div(value,className='overview-kpi-value',style={'color':color}),html.Div(html.Div(className='overview-kpi-progress-fill',style={'width':f'{progress}%','backgroundColor':color}),className='overview-kpi-progress') if pd.notna(percentage) else None,html.Div(footer,className='overview-kpi-footer',style={'color':color}),html.Div(description,className='overview-kpi-description')],className='overview-recognition-kpi',style={'--kpi-accent':color})

def status_selected(filters):
    return (filters or {}).get('status') not in (None,'','__ALL__')

@profile_overview
def create_recognition_kpis(data,filters=None):
    if data['overview'].empty: return html.Div()
    s=data['overview'].iloc[0]; total=s.total_startups
    if not total: return html.Div()
    selected=status_selected(filters)
    rates=[None if selected else safe_percentage(s[c],total) for c in ['approved_startups','cancelled_startups','expired_startups']]
    cards=[create_recognition_kpi(label,format_number(s[col]),rate,desc,icon,color,format_percentage(rate)) for label,col,rate,desc,icon,color in zip(['APPROVED RECORDS','CANCELLED RECORDS','EXPIRED RECORDS'],['approved_startups','cancelled_startups','expired_startups'],rates,['Approved recognition records','Cancelled recognition records','Expired recognition records'],['bi-check-circle','bi-x-circle','bi-clock-history'],[TEAL,RED,AMBER])]
    cards.append(create_recognition_kpi('APPROVAL RATE',format_percentage(rates[0]),None,'Share of all recognition statuses','bi-shield-check',CYAN,'Status-specific selection' if selected else f'{100-rates[0]:.2f}% non-approved'))
    return html.Div([dbc.Row([dbc.Col(c,xs=12,sm=6,xl=3) for c in cards],className='g-3'),html.Div('Recognition rates are unavailable when a specific status is selected.',className='overview-status-notice') if selected else None],className='overview-recognition-section')

def create_overview_chart_card(title,subtitle,icon,content,footer=None):
    return html.Div([html.Div([html.Div(html.I(className=f'bi {icon}'),className='overview-chart-icon'),html.Div([html.H5(title,className='overview-chart-title'),html.P(subtitle,className='overview-chart-subtitle')])],className='overview-chart-header'),html.Div(content,className='overview-chart-body'),html.Div(footer,className='overview-chart-footer') if footer else None],className='overview-chart-card')

@profile_overview
def create_annual_trajectory(data):
    d=data['yearly'].sort_values('recognition_financial_year')
    if d.empty: return create_empty_state()
    if len(d)==1:
        r=d.iloc[0]; year=r.recognition_financial_year
        return create_overview_chart_card('Financial Year Summary','Selected reporting period','bi-calendar3',focus_panel('RECOGNITION RECORDS',format_number(r.total_startups),f'FY {year} — '+('partial year' if year>=PARTIAL_FY else 'completed year'), [('States & UTs',format_number(data['states'].state.nunique())),('Industries',format_number(data['industries'].industry.nunique()))]),'Year-on-year comparison requires two comparable financial years.')
    partial=d.recognition_financial_year.ge(PARTIAL_FY)
    fig = {'data': [dict(type='bar', x=d.recognition_financial_year.tolist(), y=d.total_startups.tolist(), marker=dict(color=[AMBER if p else CYAN for p in partial]), customdata=['Partial FY' if p else 'Completed FY' for p in partial], hovertemplate='FY %{x}<br>Records: %{y:,}<br>%{customdata}<extra></extra>')], 'layout': {}}
    apply_overview_chart_theme(fig,320)
    fig['layout']['bargap'] = 0.35
    fig['layout']['xaxis'].update(dict(type='category', tickangle=-35, showgrid=False))
    fig['layout']['yaxis'].update(dict(tickformat='~s', rangemode='tozero'))
    return create_overview_chart_card('Annual Recognition Trajectory','Recognition volume across financial years','bi-bar-chart-line',create_overview_graph(fig),'Cyan: completed FY • Amber: partial FY. Partial years are not directly comparable.')

def create_composition_item(label,value,percentage,color):
    return html.Div([html.Div([html.Span(className='overview-legend-dot',style={'backgroundColor':color}),label],className='overview-composition-label'),html.Div([html.Span(format_number(value)),html.Span(format_percentage(percentage),style={'color':color})],className='overview-composition-metrics')],className='overview-composition-item')

@profile_overview
def create_recognition_composition(data,filters=None):
    if data['overview'].empty: return create_empty_state()
    s=data['overview'].iloc[0]; total=s.total_startups
    if not total: return create_empty_state()
    labels=['Approved','Cancelled','Expired']; values=[s.approved_startups,s.cancelled_startups,s.expired_startups]; colors=[TEAL,RED,AMBER]
    selected=status_selected(filters)
    if selected:
        status=str((filters or {}).get('status')).upper()
        label,color={'APPROVE':('Approved',TEAL),'APPROVED':('Approved',TEAL),'CANCELLED':('Cancelled',RED),'EXPIRED':('Expired',AMBER)}.get(status,(status,CYAN))
        return create_overview_chart_card('Selected Recognition Status','Status-specific cohort','bi-shield-check',focus_panel(label.upper(),format_number(total),'Records matching the selected status',[('Recognition rate','N/A')],color),'Rates require all recognition statuses; recognition is not business success or failure.')
    fig = {'data': [dict(type='pie', labels=labels, values=[int(v) for v in values], hole=0.78, sort=False, direction='clockwise', marker=dict(colors=colors, line=dict(color='#101c2e', width=2)), textinfo='none', hovertemplate='%{label}<br>Records: %{value:,}<br>Cohort share: %{percent:.2%}<extra></extra>')], 'layout': {}}
    apply_overview_chart_theme(fig,190)
    fig['layout']['margin'].update(dict(l=10, r=10, t=10, b=10))
    fig['layout']['annotations'] = [dict(text='<b>' + (format_number(total) if selected else format_percentage(safe_percentage(values[0], total))) + '</b>', x=0.5, y=0.55, showarrow=False, font=dict(size=23, color=TEXT)), dict(text='Selected records' if selected else 'Approval rate', x=0.5, y=0.4, showarrow=False, font=dict(size=11, color=MUTED))]
    return create_overview_chart_card('Recognition Composition','Distribution of recognition statuses','bi-pie-chart',[create_overview_graph(fig),html.Div([create_composition_item(l,v,safe_percentage(v,total),c) for l,v,c in zip(labels,values,colors)],className='overview-composition-list')],'Shares of selected records; recognition status is not business success or failure.')

@profile_overview
def create_primary_analytics(data,filters=None):
    return dbc.Row([dbc.Col(create_annual_trajectory(data),xs=12,xl=8),dbc.Col(create_recognition_composition(data,filters),xs=12,xl=4)],className='g-3 overview-primary-analytics')

def ranked(frame,key):
    return frame.sort_values(['total_startups',key],ascending=[False,True]).reset_index(drop=True)

@profile_overview
def create_regional_leaderboard(data):
    d=ranked(data['states'],'state'); total=d.total_startups.sum()
    if d.empty or not total: return create_empty_state()
    if len(d)==1:
        r=d.iloc[0]
        return create_overview_chart_card('Regional Profile','Single state in selected cohort','bi-geo-alt',focus_panel('SELECTED STATE',str(r.state),'Recognition records matching global filters',[('Records',format_number(r.total_startups)),('Financial years',format_number(data['yearly'].recognition_financial_year.nunique())),('Industries',format_number(data['industries'].shape[0]))],CYAN),'Ranking requires multiple categories.')
    top=d.head(6); maximum=top.total_startups.max()
    rows=[]
    for i,r in enumerate(top.itertuples(index=False),1):
        rows.append(html.Div([html.Div([html.Span(f'{i:02d}',className='overview-rank-number'),html.Span(r.state,className='overview-rank-name'),html.Span(format_number(r.total_startups),className='overview-rank-value')],className='overview-rank-heading'),html.Div(html.Div(style={'width':f'{100*r.total_startups/maximum:.3f}%'}),className='overview-rank-track'),html.Div(f'{100*r.total_startups/total:.2f}% of selected records',className='overview-rank-share')],className='overview-rank-row'))
    return create_overview_chart_card('Regional Leaderboard','Top six states and UTs by recognition volume','bi-geo-alt',html.Div(rows,className='overview-rank-list'),f'Top six regions account for {100*top.total_startups.sum()/total:.2f}% of selected records. Bars are relative to the leading region.')

@profile_overview
def create_industry_ranking(data):
    d=ranked(data['industries'],'industry'); total=d.total_startups.sum()
    if d.empty or not total: return create_empty_state()
    if len(d)==1:
        r=d.iloc[0]
        return create_overview_chart_card('Industry Profile','Single industry in selected cohort','bi-buildings',focus_panel('SELECTED INDUSTRY',str(r.industry),'Recognition records matching global filters',[('Records',format_number(r.total_startups)),('Financial years',format_number(data['yearly'].recognition_financial_year.nunique())),('States & UTs',format_number(data['states'].shape[0]))],VIOLET),'Ranking requires multiple categories.')
    top=d.head(6); maximum=top.total_startups.max()
    rows=[]
    for i,r in enumerate(top.itertuples(index=False),1):
        rows.append(html.Div([html.Div([html.Span(f'{i:02d}',className='overview-rank-number'),html.Span(r.industry,className='overview-rank-name'),html.Span(format_number(r.total_startups),className='overview-rank-value')],className='overview-rank-heading'),html.Div(html.Div(style={'width':f'{100*r.total_startups/maximum:.3f}%'}),className='overview-rank-track'),html.Div(f'{100*r.total_startups/total:.2f}% of selected records',className='overview-rank-share')],className='overview-rank-row'))
    return create_overview_chart_card('Industry Landscape','Top six industries by recognition volume','bi-buildings',html.Div(rows,className='overview-rank-list'),f'Top six industries account for {100*top.total_startups.sum()/total:.2f}% of selected records. Bars are relative to the leading industry.')

@profile_overview
def create_secondary_analytics(data,filters=None):
    return dbc.Row([dbc.Col(create_regional_leaderboard(data),xs=12,xl=6),dbc.Col(create_industry_ranking(data),xs=12,xl=6)],className='g-3 overview-secondary-analytics')

@profile_overview
def create_executive_insights(data,filters=None):
    s=data['overview'].iloc[0]; total=int(s.total_startups); states=ranked(data['states'],'state'); industries=ranked(data['industries'],'industry'); yearly=data['yearly']; growth,period=calculate_latest_growth(yearly)
    items=[]
    if len(states)>1:
        r=states.iloc[0]; items.append(('bi-geo-alt','Regional concentration',f'{r.state} leads the selected cohort with {format_number(r.total_startups)} records ({100*r.total_startups/total:.2f}%).'))
    if len(industries)>1:
        r=industries.iloc[0]; items.append(('bi-buildings','Industry concentration',f'{r.industry} represents {100*r.total_startups/total:.2f}% of selected records.'))
    if len(states)>6:
        items.append(('bi-map','Regional diversity',f'{len(states)} states and UTs represented; the top six account for {100*states.head(6).total_startups.sum()/total:.2f}% of selected records.'))
    if not status_selected(filters):
        items.append(('bi-shield-check','Recognition profile',f'{100*s.approved_startups/total:.2f}% approved; {100*(s.cancelled_startups+s.expired_startups)/total:.2f}% cancelled or expired.'))
    if growth is not None: items.append(('bi-graph-up','Growth momentum',f'Recognition volume changed by {growth:+.2f}% ({period}).'))
    if yearly.recognition_financial_year.ge(PARTIAL_FY).any(): items.append(('bi-calendar3','Reporting coverage','The latest partial financial year is included in record totals but excluded from completed-year growth comparisons.'))
    if len(yearly)==1:
        r=yearly.iloc[0]; items.append(('bi-calendar3','Reporting period',f'FY {r.recognition_financial_year} contains {format_number(r.total_startups)} matching records. No annual growth comparison is available.'))
    if status_selected(filters):
        items.append(('bi-shield-check','Status filter','Counts reflect only the selected recognition status. Clear the status filter to compare approval, cancellation and expiry rates.'))
    if not items:
        items.append(('bi-info-circle','Cohort coverage',f'{format_number(total)} recognition records match the current filters. Broaden filters to compare categories.'))
    return create_overview_chart_card('Executive Insights','Data-driven observations for the selected cohort','bi-lightbulb',dbc.Row([dbc.Col(html.Div([html.I(className=f'bi {icon}'),html.H6(title),html.P(body)],className='overview-insight-item'),xs=12,md=6,xl=12 if len(items)==1 else 4 if len(items)%3==0 else 6) for icon,title,body in items],className='g-3'))

@profile_overview
def create_overview_page(data,filters=None):
    """Render from the existing get_filtered_dashboard_data result; no SQL calls."""
    if data['overview'].empty or not data['overview'].iloc[0].total_startups:
        return html.Div(create_empty_state(),className='overview-page')
    return html.Div([create_executive_hero(data),create_recognition_kpis(data,filters),create_primary_analytics(data,filters),create_secondary_analytics(data,filters),create_executive_insights(data,filters)],className='overview-page')
