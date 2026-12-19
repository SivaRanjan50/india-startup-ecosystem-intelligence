from dash import html, dcc, dash_table
import dash_bootstrap_components as dbc
import pandas as pd
import plotly.io as pio
from functools import lru_cache
import numpy as np
from data import get_growth_trends_data

from time import perf_counter
from functools import wraps


def _profile_growth(func):
    @wraps(func)
    def wrapped(*args, **kwargs):
        start = perf_counter()
        try:
            return func(*args, **kwargs)
        finally:
            label = func.__name__
            if label == 'annual':
                label += '.' + str(args[1] if len(args) > 1 else kwargs.get('mode'))
            elif label == 'ranking':
                label += '.' + str(args[1] if len(args) > 1 else kwargs.get('key'))
                label += '.' + str(args[2] if len(args) > 2 else kwargs.get('metric', 'absolute_growth'))
            print(f'[GROWTH PROFILE] {label}={(perf_counter()-start)*1000:.2f} ms', flush=True)
    return wrapped


get_growth_trends_data = _profile_growth(get_growth_trends_data)


CYAN, TEAL, RED, VIOLET, MUTED = '#22D3EE','#2DD4BF','#FB7185','#A78BFA','#94A3B8'
YEAR = 'recognition_financial_year'

def fmt(v, percent=False, signed=False):
    if pd.isna(v): return 'N/A'
    return format(float(v), ('+' if signed else '') + (',.2f' if percent else ',.0f')) + ('%' if percent else '')

@lru_cache(maxsize=1)
def _dark_template():
    return pio.templates['plotly_dark'].to_plotly_json()


def _trace(kind, **kwargs):
    # Plain JSON-compatible arrays, avoiding graph-object validation per request.
    for key, value in list(kwargs.items()):
        if isinstance(value, (pd.Series, np.ndarray)):
            kwargs[key] = value.tolist()
    if 'marker_color' in kwargs:
        kwargs.setdefault('marker', {})['color'] = kwargs.pop('marker_color')
    return dict(type=kind, **kwargs)


class _Figure(dict):
    """Small dictionary builder for the layout operations used in this module."""
    def __init__(self, traces=None):
        super().__init__(data=[] if traces is None else traces if isinstance(traces, list) else [traces], layout={})

    def update_layout(self, **kwargs):
        self['layout'].update(kwargs)
        return self

    def update_xaxes(self, **kwargs):
        self['layout'].setdefault('xaxis', {}).update(kwargs)
        return self

    def update_yaxes(self, **kwargs):
        self['layout'].setdefault('yaxis', {}).update(kwargs)
        return self

    def add_annotation(self, **kwargs):
        self['layout'].setdefault('annotations', []).append(kwargs)
        return self


@_profile_growth
def theme(f, height=310):
    f.update_layout(template=_dark_template(), paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)', height=height, margin=dict(l=15,r=20,t=20,b=45), font=dict(family='Segoe UI',size=11,color='#CBD5E1'), hoverlabel=dict(bgcolor='#142238'), showlegend=False)
    f.update_xaxes(automargin=True,gridcolor='rgba(148,163,184,.10)')
    f.update_yaxes(automargin=True,gridcolor='rgba(148,163,184,.10)')
    return f

@_profile_growth
def empty(height=310, message='No comparable records'):
    f=_Figure(); f.add_annotation(text=message,x=.5,y=.5,xref='paper',yref='paper',showarrow=False,font=dict(color=MUTED)); f.update_xaxes(visible=False); f.update_yaxes(visible=False); return theme(f,height)

@_profile_growth
def graph(f):
    return dcc.Graph(figure=f,config={'displayModeBar':False,'responsive':True},style={'height':f"{f['layout']['height']}px",'width':'100%'},responsive=True)

def panel(title, subtitle, content):
    return html.Section([html.H5(title),html.P(subtitle,className='growth-subtitle'),content],className='glass-panel growth-panel h-100')

@_profile_growth
def annual(d, mode):
    if d.empty or not d.total_startups.sum(): return empty()
    x=[y+('*' if p=='PARTIAL_YEAR' else '') for y,p in zip(d[YEAR],d.reporting_period)]
    if mode=='volume':
        f=_Figure(_trace('bar', x=x,y=d.total_startups,marker_color=[MUTED if p=='PARTIAL_YEAR' else CYAN for p in d.reporting_period],hovertemplate='%{x}<br>%{y:,} records<extra></extra>'))
    elif mode=='cumulative':
        f=_Figure(_trace('scatter', x=x,y=d.cumulative_startups,mode='lines+markers',line=dict(color=CYAN,width=3),fill='tozeroy',fillcolor='rgba(34,211,238,.12)',hovertemplate='%{x}<br>%{y:,} cumulative records<extra></extra>'))
    else:
        if d.yoy_growth_percentage.isna().all(): return empty(message='No valid prior-year denominator')
        valid=d.dropna(subset=['yoy_growth_percentage'])
        recent=valid[valid[YEAR]!='2017-18']
        if recent.empty: recent=valid
        def trace(frame,visible):
            v=frame.yoy_growth_percentage
            return _trace('bar', x=frame[YEAR],y=v,visible=visible,marker_color=[TEAL if n>=0 else RED for n in v],text=[f'{n:.1f}%' for n in v],textposition='outside',cliponaxis=False,hovertemplate='%{x}<br>%{y:.2f}%<extra></extra>')
        f=_Figure([trace(recent,True),trace(valid,False)])
        f.update_layout(
            updatemenus=[
                dict(
                    type='buttons',
                    direction='right',
                    pad=dict(l=4, r=4, t=0, b=0),
                    x=0,
                    y=1.20,
                    active=0,
                    showactive=True,

                    buttons=[
                        dict(
                            label='Recent growth',
                            method='update',
                            args=[
                                {'visible': [True, False]},
                                {'yaxis.autorange': True}
                            ]
                        ),
                        dict(
                            label='Full history',
                            method='update',
                            args=[
                                {'visible': [False, True]},
                                {'yaxis.autorange': True}
                            ]
                        )
                    ],

                    bgcolor='#24364b',
                    bordercolor='#35465b',
                    borderwidth=1,

                    font=dict(
                        color='#CBD5E1',
                        size=12
                    )
                )
            ]
        )
        f.update_yaxes(ticksuffix='%')
        return theme(f,350).update_layout(margin=dict(t=70,b=45,l=20,r=25)).update_xaxes(type='category',tickangle=-30,showgrid=False)

    f.update_xaxes(type='category',tickangle=-30,showgrid=False)
    return theme(f)

@_profile_growth
def spark(d):
    d=d[d.reporting_period=='COMPLETED_YEAR']
    if d.empty or not d.total_startups.sum(): return empty(190)
    f=_Figure(_trace('scatter', x=d[YEAR],y=d.total_startups,mode='lines+markers',line=dict(color=CYAN,width=3),marker=dict(size=5),fill='tozeroy',fillcolor='rgba(34,211,238,.13)',hovertemplate='%{x}<br>%{y:,} records<extra></extra>'))
    f.update_xaxes(type='category',tickangle=-30,showgrid=False); f.update_yaxes(rangemode='tozero'); return theme(f,190)

@_profile_growth
def ranking(d, key, metric='absolute_growth'):

    d = d.dropna(subset=[metric]).copy()

    if d.empty:
        return empty(360)

    if metric == 'share_change_pp':
        d = d.loc[d[metric].abs().nlargest(10).index]
    else:
        d = d.sort_values(
            metric,
            ascending=False
        ).head(10)

    d = d.sort_values(metric)

    # Dynamic axis padding to prevent label overlap
    min_value = min(0, float(d[metric].min()))
    max_value = max(0, float(d[metric].max()))

    span = max_value - min_value

    if span == 0:
        span = 1

    left_padding = span * 0.22 if min_value < 0 else 0
    right_padding = span * 0.22

    colors = [
        (
            VIOLET
            if key == 'industry' and metric == 'absolute_growth'
            else CYAN if key == 'state'
            else TEAL
        )
        if v >= 0 else RED
        for v in d[metric]
    ]

    f = _Figure(
        _trace('bar', 
            x=d[metric],
            y=d[key],
            orientation='h',
            marker_color=colors,

            text=[
                f'{v:+,.2f}'
                if metric == 'share_change_pp'
                else f'{v:+,.0f}'
                for v in d[metric]
            ],

            textposition='outside',

            textfont=dict(
                size=11,
                color='#CBD5E1'
            ),

            cliponaxis=False,

            customdata=d[
                [
                    'previous_year_startups',
                    'current_year_startups'
                ]
            ].values,

            hovertemplate=(
                '%{y}<br>'
                'Change: %{x:,.2f}<br>'
                'Previous: %{customdata[0]:,}<br>'
                'Current: %{customdata[1]:,}'
                '<extra></extra>'
            )
        )
    )

    f = theme(f, 360)

    f.update_xaxes(
        title=(
            'Percentage points'
            if metric == 'share_change_pp'
            else 'Record change'
        ),
        range=[
            min_value - left_padding,
            max_value + right_padding
        ],
        zeroline=True
    )

    f.update_yaxes(
        showgrid=False,
        automargin=True,
        ticksuffix='  '
    )

    f.update_layout(
        margin=dict(
            l=20,
            r=35,
            t=20,
            b=45
        )
    )

    return f

@_profile_growth
def matrix(data):
    d=data['cohorts'].copy()
    if d.empty:return empty(450)
    states=data['states'].nlargest(10,'current_year_startups').state.tolist(); industries=data['industries'].nlargest(10,'current_year_startups').industry.tolist()
    d=d[d.state.isin(states)&d.industry.isin(industries)]
    d.loc[~d.eligible_for_growth_comparison,'yoy_growth_percentage']=float('nan')
    z=d.pivot(index='state',columns='industry',values='yoy_growth_percentage').reindex(index=states,columns=industries)
    if z.empty or z.isna().all().all():return empty(450,'No cohorts with at least 100 prior-year records')
    f=_Figure(_trace('heatmap', x=z.columns.tolist(),y=z.index.tolist(),z=z.values,colorscale=[[0,RED],[.5,'#17263a'],[1,TEAL]],zmid=0,hoverongaps=False,colorbar=dict(title='YoY %'),hovertemplate='%{y}<br>%{x}<br>%{z:.2f}%<extra></extra>')); f.update_xaxes(tickangle=-35,showgrid=False); f.update_yaxes(autorange='reversed',showgrid=False)
    f['data'][0].update(xgap=2,ygap=2)
    annotations = [
        dict(x=industry, y=state,
             text='—' if pd.isna(v) else f'{v:.1f}%',
             showarrow=False,
             font=dict(size=10, color='#94A3B8' if pd.isna(v)
                       else '#071827' if abs(v)>=100 else '#F1F5F9'))
        for state, row in z.iterrows()
        for industry, v in row.items()
    ]
    f.update_layout(annotations=annotations)
    return theme(f,480)

GROWTH_COLUMNS = [
        'state',
        'industry',
        'previous_year_startups',
        'current_year_startups',
        'absolute_growth',
        'yoy_growth_percentage',
        'growth_contribution_percentage',
        'share_change_pp',
        'growth_category',
        'eligible_for_growth_comparison'
    ]



@_profile_growth
def prepare_growth_rows(d):
    cols = GROWTH_COLUMNS
    if d.empty:
        return pd.DataFrame(columns=cols)
    d = d[cols].copy()

    # Safe string conversion
    d['growth_category'] = (
        d['growth_category']
        .astype("string")
        .str.replace('_', ' ', regex=False)
        .str.title()
    )

    d['eligible_for_growth_comparison'] = (
        d['eligible_for_growth_comparison']
        .map({True: 'Yes', False: 'No'})
    )

    d = d.round(2).astype(object).where(pd.notna(d), None)

    return d


@_profile_growth
def select_growth_rows(d, search=None, sort_by=None):
    d = prepare_growth_rows(d)
    if search and search.strip():
        term = search.strip()
        mask = pd.Series(False, index=d.index)
        for col in GROWTH_COLUMNS:
            mask |= d[col].astype("string").str.contains(term, case=False, regex=False, na=False)
        d = d.loc[mask]
    sorts = [s for s in (sort_by or []) if s.get("column_id") in GROWTH_COLUMNS and s.get("direction") in ("asc", "desc")]
    if sorts:
        d = d.sort_values([s["column_id"] for s in sorts], ascending=[s["direction"] == "asc" for s in sorts], na_position="last", kind="stable")
    return d


@_profile_growth
def explorer(d):
    cols = GROWTH_COLUMNS
    # Handle empty cohorts safely
    if d.empty:
        return html.Div(
            [
                html.I(
                    className="bi bi-inbox",
                    style={
                        "fontSize": "42px",
                        "color": "#22d3ee"
                    }
                ),

                html.H5(
                    "No matching growth cohorts",
                    className="mt-3"
                ),

                html.P(
                    "No comparable recognition records are available "
                    "for the selected filters.",
                    style={"color": "#94A3B8"}
                ),

                html.P(
                    "Adjust the global filters to explore available data.",
                    style={"color": "#22d3ee"}
                )
            ],
            style={
                "textAlign": "center",
                "padding": "45px 20px"
            }
        )

    cohort_count = len(d)
    d = prepare_growth_rows(d.head(10))
    labels = [
        'State',
        'Industry',
        'Previous FY',
        'Current FY',
        'Net Change',
        'YoY %',
        'Contribution %',
        'Share Change (pp)',
        'Growth Category',
        'Eligible'
    ]

    column_labels = dict(zip(cols, labels))

    table = dash_table.DataTable(
        id="growth-performance-table",

        data=d.head(10).to_dict('records'),

        columns=[
            dict(
                name=column_labels[c],
                id=c,
                type='text' if c in (
                    'state',
                    'industry',
                    'growth_category',
                    'eligible_for_growth_comparison'
                ) else 'numeric'
            )
            for c in cols
        ],

        page_size=10,
        page_current=0,
        page_count=(cohort_count+9)//10,
        page_action='custom',

        sort_action='custom',
        sort_mode='multi',
        sort_by=[],
        filter_action='none',

        style_table={
            'overflowX': 'auto'
        },

        style_header={
            'backgroundColor': '#17263A',
            'color': '#22D3EE',
            'fontWeight': '600',
            'border': '1px solid #26384D'
        },

        style_cell={
            'backgroundColor': '#101B2B',
            'color': '#E2E8F0',
            'border': '1px solid #263449',
            'padding': '12px',
            'fontSize': 13,
            'fontFamily': 'Segoe UI, Arial, sans-serif',
            'textAlign': 'right',
            'minWidth': '90px',
            'whiteSpace': 'normal',
            'height': 'auto'
        },

        style_cell_conditional=[
            {"if": {"column_id": col}, "textAlign": "left", "minWidth": "160px"}
            for col in ("state", "industry", "growth_category", "eligible_for_growth_comparison")
        ],
        style_data_conditional=[
            {
                'if': {'row_index': 'odd'},
                'backgroundColor': '#152235'
            },
            {
                'if': {
                    'filter_query': '{absolute_growth} > 0',
                    'column_id': 'absolute_growth'
                },
                'color': TEAL
            },
            {
                'if': {
                    'filter_query': '{absolute_growth} < 0',
                    'column_id': 'absolute_growth'
                },
                'color': RED
            },
            {
                'if': {
                    'filter_query': '{yoy_growth_percentage} > 0',
                    'column_id': 'yoy_growth_percentage'
                },
                'color': TEAL
            },
            {
                'if': {
                    'filter_query': '{yoy_growth_percentage} < 0',
                    'column_id': 'yoy_growth_percentage'
                },
                'color': RED
            }
        ]
    )
    return html.Div([
        html.Div([
            dbc.Input(id="growth-table-search", placeholder="Search records...", type="search", debounce=True, value="", className="pe-search"),
            dbc.Button([html.I(className="bi bi-download me-2"), "Download CSV"], id="growth-table-export", n_clicks=0, className="pe-download"),
        ], className="pe-toolbar"),
        dcc.Download(id="growth-table-download"),
        html.Div(f"{cohort_count:,} matching records", id="growth-table-count", className="pe-count"),
        table,
    ], className="performance-explorer")


@_profile_growth
def create_growth_page(filters=None):
    data=get_growth_trends_data(filters); s=data['summary'].iloc[0]; d=data['yearly']; total=int(s.cumulative_startups)
    comparison=s.comparison_financial_year or 'N/A'; previous=s.previous_financial_year or 'N/A'
    growth=s.yoy_growth_percentage
    hero=html.Section(dbc.Row([dbc.Col([html.Div('ANNUAL GROWTH INTELLIGENCE',className='growth-eyebrow'),html.H2(fmt(growth,True,True) if total else 'N/A',className='growth-hero-value',style={'color':RED if pd.notna(growth) and growth<0 else TEAL}),html.P(f'YoY recognition growth · {comparison} vs {previous}'),html.Div([html.Div([html.Small('NET RECORD CHANGE'),html.H4(fmt(s.absolute_growth,signed=True) if total else 'N/A')]),html.Div([html.Small('COMPLETED FY VOLUME'),html.H4(fmt(s.latest_completed_year_volume))])],className='growth-hero-stats')],xs=12,xl=5),dbc.Col([html.Small('COMPLETED-YEAR RECOGNITION TREND',className='growth-eyebrow'),graph(spark(d))],xs=12,xl=7)],align='center',className='g-3'),className='glass-panel growth-hero mb-3')
    cards=[]
    for r in data['cagr'].itertuples():
        label={'LONG_TERM':'Long-term CAGR','5_YEAR':'5-year CAGR','3_YEAR':'3-year CAGR'}[r.growth_period]
        period=f'{r.beginning_financial_year} to {r.ending_financial_year}' if pd.notna(r.beginning_financial_year) else 'Insufficient history'
        cards.append(dbc.Col(html.Div([html.Small(label),html.H3(fmt(r.cagr_percentage,True)),html.P(period,className='growth-subtitle mb-0')],className='glass-panel growth-stat'),xs=12,md=4))
    def chart(title,subtitle,f,w=6):return dbc.Col(panel(title,subtitle,graph(f)),xs=12,xl=w)
    insights=[]
    for key,label in [('states','Regions'),('industries','Industries')]:
        frame=data[key]; growing=frame[frame.absolute_growth>0]
        leader=growing.iloc[0] if not growing.empty else None
        name='state' if key=='states' else 'industry'
        insights.append(html.Div([html.Small(label.upper()),html.H3(f'{len(growing)} / {len(frame)}' if len(frame) else 'N/A'),html.P('Positive record growth'),html.P(f'Leading contributor: {leader[name]} ({fmt(leader.absolute_growth,signed=True)} records)' if leader is not None else 'No positive growth contributor')],className='growth-insight'))
    findings=[]
    for key,field in [('states','state'),('industries','industry')]:
        frame=data[key].dropna(subset=['absolute_growth'])
        positive=frame[frame.absolute_growth>0]
        if not positive.empty:
            r=positive.loc[positive.absolute_growth.idxmax()]
            findings.append(html.Div([html.Strong(f'Leading {field}: {r[field]}'),html.P(f'{fmt(r.absolute_growth,signed=True)} records · {fmt(r.growth_contribution_percentage,True)} of net growth')],className='growth-finding'))
    rates=d.dropna(subset=['yoy_growth_percentage'])
    if len(rates)>=2:
        delta=rates.yoy_growth_percentage.iloc[-1]-rates.yoy_growth_percentage.iloc[-2]
        findings.append(html.Div([html.Strong('Growth momentum change'),html.P(f'{delta:+.2f} percentage points between the latest two comparable growth rates.')],className='growth-finding'))
    insight_content=html.Div([html.Div(insights,className='growth-insight-grid'),html.Div(findings,className='growth-findings')])
    return html.Div([dbc.Alert('No historical records match these filters.',color='warning',is_open=not total),html.P('Financial year is a historical cutoff on this page. Partial FY 2026–27 is excluded from YoY and CAGR comparisons.',className='growth-note'),hero,dbc.Row(cards,className='g-3 mb-3'),dbc.Row([chart('Annual Recognition Expansion','Annual volumes · * partial year',annual(d,'volume'),7),chart('Cumulative Expansion',f'{total:,} historical recognition records',annual(d,'cumulative'),5)],className='g-3 mb-3'),dbc.Row([chart('Annual Growth Momentum','Recent view excludes FY 2017–18 when later rates exist · Full history restores it',annual(d,'yoy'),12)],className='g-3 mb-3'),dbc.Row([chart('Regional Growth Drivers',f'Largest net changes · {comparison} vs {previous}',ranking(data['states'],'state')),chart('Industry Growth Drivers',f'Largest net changes · {comparison} vs {previous}',ranking(data['industries'],'industry'))],className='g-3 mb-3'),dbc.Row([chart('Industry Concentration Shift','Largest absolute changes in selected-cohort share',ranking(data['industries'],'industry','share_change_pp')),dbc.Col(panel('Growth Intelligence Insights','Observed comparison-year cohorts',insight_content),xs=12,xl=6)],className='g-3 mb-3'),dbc.Row([chart('State × Industry Growth Matrix','Top 10 by current volume per dimension · minimum 100 prior-year records · — unavailable or ineligible',matrix(data),12)],className='g-3 mb-3'),panel('Growth Performance Explorer',f"{len(data['cohorts']):,} observed comparison cohorts · search, sort and export CSV",explorer(data['cohorts'])),html.P('Interpretation: growth refers to recognition record volume, not business revenue or survival. Zero prior-year volume makes percentage growth undefined. The 100-record threshold is a descriptive display rule, not a significance test. Status filters measure growth in the selected status only.',className='growth-note mt-3')],className='growth-page')
