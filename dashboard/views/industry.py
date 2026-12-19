"""Industry & Sector view. Callback wiring is intentionally separate."""
import math
from time import perf_counter
from functools import wraps
import hashlib
import pandas as pd
import plotly.graph_objects as go
from dash import html, dcc, dash_table
from dash.dash_table.Format import Format, Group, Scheme
import dash_bootstrap_components as dbc
from components.performance_explorer import create_performance_explorer
from data import get_industry_sector_data
from views.geography import COLORS, format_figure, create_geo_kpi, create_geo_chart, empty_geo_figure


def profile_industry(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        start = perf_counter()
        try:
            return fn(*args, **kwargs)
        finally:
            print(f"[INDUSTRY PROFILE] {fn.__name__}={(perf_counter()-start)*1000:.2f} ms", flush=True)
    return wrapped


def number(v):
    return f'{int(v):,}' if pd.notna(v) else 'N/A'


def rate(v):
    return f'{float(v):.2f}%' if pd.notna(v) else 'N/A'


@profile_industry
def bubble_positions(radii):
    # Same spiral and collision threshold as the original algorithm.
    occupied = []
    placed = []
    halo = max(radii[0]+.10, .43)
    for i, r in enumerate(radii):
        reserve = halo+.10 if i == 0 else r
        for x, y in _SPIRAL_POINTS:
            for u, v, threshold in occupied:
                dx, dy = x-u, y-v
                limit = reserve+threshold+.13
                if dx*dx + dy*dy < limit*limit:
                    break
            else:
                break
        else:
            x,y = max(u+t for u,v,t in occupied)+reserve+.15,0
        occupied.append((x,y,reserve)); placed.append((x,y,r))
    extent = max(max(abs(x)+r,abs(y)+r) for x,y,r in occupied)+.12
    return placed, halo, extent


# Precompute the deterministic candidate coordinates once per process.
_SPIRAL_POINTS = tuple(
    (.055*math.sqrt(k)*math.cos(k*2.39996323),
     .055*math.sqrt(k)*math.sin(k*2.39996323))
    for k in range(20000)
)


@profile_industry
def universe(frame, selected=None):
    if frame.empty:
        return empty_geo_figure(height=440)
    ranked = frame.sort_values(['total_startups', 'industry'], ascending=[False, True])
    focus = ranked[ranked.industry == selected]
    if focus.empty:
        focus = ranked.head(1)
    selected = str(focus.iloc[0].industry)
    rows = pd.concat([focus, ranked[ranked.industry != selected].head(19)], ignore_index=True)
    radii = [math.sqrt(float(v)/rows.total_startups.max()) for v in rows.total_startups]
    placed, halo, extent = bubble_positions(radii)
    figure_started = perf_counter()
    fig = go.Figure()
    palette = [COLORS[k] for k in ('cyan','purple','teal','yellow','red')]
    short = {'Healthcare & Lifesciences':'Healthcare', 'Professional & Commercial Services':'Professional<br>Services', 'Food & Beverages':'Food & Bev.', 'Technology Hardware':'Tech Hardware', 'Finance Technology':'FinTech', 'Renewable Energy':'Renewables'}
    # Fixed axes and stable point identities support Plotly transitions.
    scale = 424 / (2 * extent)
    ring = 2 * halo * scale
    fig.add_trace(go.Scatter(uid='industry-halo', x=[0], y=[0], mode='markers',
        marker=dict(size=ring, color='rgba(0,0,0,0)', line=dict(color=COLORS['cyan'], width=3)),
        hoverinfo='skip', showlegend=False))
    points = []
    for (_, row), (x,y,r) in zip(rows.iterrows(), placed):
        name = str(row.industry)
        color = palette[int(hashlib.sha256(name.encode('utf-8')).hexdigest()[:8],16) % len(palette)]
        label = short.get(name,name)
        if len(label.replace('<br>',''))>18 and name not in short:
            label=label[:15]+'…'
        diameter = 2*r*scale
        text = ''
        if max(map(len,label.split('<br>')))*5.5 < diameter*.85 and diameter>=36:
            text=label
            if diameter>=95: text+=f'<br>{int(row.total_startups):,}'
        points.append((name,x/extent,y/extent,diameter,color,text,int(row.total_startups),rate(row.approval_percentage)))
    points.sort(key=lambda p:p[0])
    fig.add_trace(go.Scatter(uid='industry-bubbles', ids=[p[0] for p in points],
        x=[p[1] for p in points], y=[p[2] for p in points], mode='markers+text',
        marker=dict(size=[p[3] for p in points], sizemode='diameter', color=[p[4] for p in points],
                    opacity=[.95 if p[0]==selected else .65 for p in points], line=dict(width=0)),
        text=[p[5] for p in points], textfont=dict(size=10,color=COLORS['text']),textposition='middle center',
        customdata=[[p[0],p[6],p[7]] for p in points],
        hovertemplate='%{customdata[0]}<br>Records: %{customdata[1]:,}<br>Approval: %{customdata[2]}<extra></extra>',showlegend=False))
    fig=format_figure(fig,440)
    fig.update_layout(margin=dict(l=8,r=8,t=8,b=8),clickmode='event',dragmode=False,showlegend=False,
                      transition=dict(duration=450,easing='cubic-in-out'))
    fig.update_xaxes(visible=False,range=[-1,1],constrain='domain',fixedrange=True)
    fig.update_yaxes(visible=False,scaleanchor='x',scaleratio=1,range=[-1,1],constrain='domain',fixedrange=True)
    print(f"[INDUSTRY PROFILE] universe_figure={(perf_counter()-figure_started)*1000:.2f} ms", flush=True)
    return fig


@profile_industry
def sankey(pairs, selected):
    rows = pairs[pairs.industry == selected].sort_values(
        ['total_startups', 'sector'], ascending=[False, True])
    if rows.empty:
        return empty_geo_figure(height=400)
    total = int(rows.total_startups.sum())
    if not total:
        return empty_geo_figure(height=400)
    counts = ['total_startups', 'approved_startups', 'cancelled_startups', 'expired_startups']
    groups = [(str(r.sector), [int(r[k]) for k in counts]) for _, r in rows.head(10).iterrows()]
    if len(rows) > 10:
        groups.append(('Remaining sector categories', [int(rows.iloc[10:][k].sum()) for k in counts]))
    palette = ['#22D3EE','#A78BFA','#2DD4BF','#FBBF24','#FB7185','#60A5FA','#C084FC','#34D399','#F472B6','#818CF8']
    colors = [('#64748B' if name == 'Remaining sector categories' else palette[int(hashlib.sha256(name.encode()).hexdigest(),16)%len(palette)]) for name, _ in groups]
    def rgba(h):
        return 'rgba(%d,%d,%d,0.38)' % tuple(int(h[i:i+2],16) for i in (1,3,5))
    labels = [f'{selected} | {total:,}'] + [f'{name} | {v[0]:,} ({100*v[0]/total:.2f}%)' for name,v in groups]
    details = [[name, f'{100*v[0]/total:.2f}%', f'{v[1]:,}', f'{v[2]:,}', f'{v[3]:,}'] for name,v in groups]
    fig = go.Figure(go.Sankey(
        arrangement='snap',
        node=dict(label=labels, pad=18, thickness=20, color=[COLORS['cyan']]+colors,
                  line=dict(color='rgba(255,255,255,0.2)',width=0.5),
                  hovertemplate='%{label}<extra></extra>'),
        link=dict(source=[0]*len(groups), target=list(range(1,len(groups)+1)),
                  value=[v[0] for _,v in groups], color=[rgba(c) for c in colors],
                  customdata=details,
                  hovertemplate='%{customdata[0]}<br>Records: %{value:,}<br>Industry share: %{customdata[1]}<br>Approved: %{customdata[2]}<br>Cancelled: %{customdata[3]}<br>Expired: %{customdata[4]}<extra></extra>')))
    fig = format_figure(fig,400)
    leading = groups[0]
    fig.add_annotation(x=0.5,y=-0.08,xref='paper',yref='paper',showarrow=False,
        text=f'{len(rows)} sector categories (including missing if present) | Leading category: {leading[0]} ({100*leading[1][0]/total:.2f}%)',
        font=dict(size=12,color=COLORS['text']))
    fig.update_layout(margin=dict(l=20,r=30,t=20,b=55))
    return fig


@profile_industry
def matrix(frame, benchmark, status, selected=None):
    if frame.empty or status or pd.isna(benchmark):
        return empty_geo_figure('Select All statuses to compare approval rates' if status else 'No comparable records')
    rows = frame.dropna(subset=['approval_percentage', 'total_startups']).copy()
    if rows.empty:
        return empty_geo_figure('No comparable records')
    benchmark = float(benchmark)
    median = float(rows.total_startups.median())
    xmin = 0
    xmax = max(float(rows.total_startups.max()) * 1.12, 1)
    ymin = max(0, min(float(rows.approval_percentage.min()), benchmark) - 4)
    ymax = 102
    fig = go.Figure()
    for lo, hi, high_volume in [(xmin, median, False), (median, xmax, True)]:
        for bottom, top, color in [(ymin, benchmark, '251,113,133'), (benchmark, ymax, '45,212,191')]:
            fig.add_shape(type='rect', x0=lo, x1=hi, y0=bottom, y1=top,
                          fillcolor=f'rgba({color},{0.10 if high_volume else 0.045})',
                          line_width=0, layer='below')
    for above in (True, False):
        group = rows[(rows.approval_percentage >= benchmark) == above]
        if group.empty:
            continue
        color = COLORS['teal'] if above else COLORS['red']
        names = group.industry.astype(str).tolist()
        fig.add_trace(go.Scatter(x=group.total_startups, y=group.approval_percentage,
            mode='markers', name='At / above benchmark' if above else 'Below benchmark',
            marker=dict(size=[17 if n == selected else 10 for n in names], color=color,
                        line=dict(color=[COLORS['cyan'] if n == selected else color for n in names],
                                  width=[3 if n == selected else 0 for n in names])),
            customdata=[[n, int(v), f'{float(r)-benchmark:+.2f} pp',
                         ('Higher' if v >= median else 'Lower') + ' volume / ' + ('at or above' if above else 'below') + ' benchmark']
                        for n,v,r in zip(names,group.total_startups,group.approval_percentage)],
            hovertemplate='%{customdata[0]}<br>Records: %{customdata[1]:,}<br>Approval: %{y:.2f}%<br>Gap: %{customdata[2]}<br>%{customdata[3]}<extra></extra>'))
    fig.add_hline(y=benchmark,line_dash='dash',line_color=COLORS['yellow'])
    fig.add_vline(x=median,line_dash='dot',line_color=COLORS['muted'])
    fig = format_figure(fig)
    fig.update_xaxes(title='Recognition records',range=[xmin,xmax])
    fig.update_yaxes(title='Approval (%)',range=[ymin,ymax])
    fig.update_layout(clickmode='event',showlegend=True,legend=dict(orientation='h',y=-.23),margin=dict(l=15,r=25,t=45,b=85))
    fig.add_annotation(x=.5,y=1.08,xref='paper',yref='paper',showarrow=False,
        text=f'Benchmark: {benchmark:.2f}% | Median volume: {median:,.1f}',font=dict(size=11,color=COLORS['text']))
    return fig


@profile_industry
def ranking(frame,key,metric,color,percent=False):
    if frame.empty: return empty_geo_figure()
    rows=frame.nlargest(10,metric).sort_values(metric)
    fig=go.Figure(go.Bar(x=rows[metric],y=rows[key],orientation='h',marker_color=color,
        customdata=rows.total_startups,hovertemplate='%{y}<br>Value: %{x:'+('.2f' if percent else ',')+'}'+('%' if percent else '')+'<br>Records: %{customdata:,}<extra></extra>'))
    fig.update_xaxes(title='Non-approval (%)' if percent else 'Recognition records',range=[0,100] if percent else [0,float(rows[metric].max())*1.1])
    return format_figure(fig)


@profile_industry
def non_approval_chart(frame, benchmark_row, status=False):
    if status:
        return empty_geo_figure('Select All statuses to compare non-approval')
    if frame.empty:
        return empty_geo_figure('No sectors with more than 100 records')
    rows = frame.sort_values(['non_approval_percentage', 'sector'], ascending=[False, True]).head(10).iloc[::-1]
    total = int(benchmark_row.national_total)
    benchmark = 100 * (total - int(benchmark_row.national_approved)) / total if total else None
    values = rows.non_approval_percentage.tolist()
    custom = [[int(r.total_startups), int(r.approved_startups), int(r.cancelled_startups), int(r.expired_startups), float(r.non_approval_percentage)-benchmark if benchmark is not None else None] for r in rows.itertuples()]
    hover = '%{y}<br>Non-approval: %{x:.2f}%<br>Records: %{customdata[0]:,}<br>Approved: %{customdata[1]:,}<br>Cancelled: %{customdata[2]:,}<br>Expired: %{customdata[3]:,}'
    if benchmark is not None:
        hover += '<br>National gap: %{customdata[4]:+.2f} pp'
    fig = go.Figure(go.Bar(x=values, y=rows.sector.tolist(), orientation='h',
        marker=dict(color=values, colorscale=[[0,'#FBC4CF'],[.25,'#FB7185'],[1,'#E11D48']], cmin=0,cmax=100,showscale=False),
        text=[f'{v:.2f}%' for v in values],textposition='outside',cliponaxis=False,
        customdata=custom,hovertemplate=hover+'<extra></extra>'))
    fig = format_figure(fig)
    fig.update_xaxes(title='Non-approval (%)',range=[0, max(100, max(values)*1.14)])
    fig.update_yaxes(automargin=True)
    if benchmark is not None:
        fig.add_vline(x=benchmark,line_dash='dash',line_color=COLORS['yellow'],line_width=2)
        leader=rows.iloc[-1]
        fig.add_annotation(x=.5,y=1.08,xref='paper',yref='paper',showarrow=False,
            text=f'National: {benchmark:.2f}% | Highest: {leader.non_approval_percentage:.2f}% ({leader.non_approval_percentage-benchmark:+.2f} pp)',font=dict(size=11,color=COLORS['text']))
    return fig


@profile_industry
def sector_concentration(frame, mode='named'):
    total = int(frame.total_startups.sum())
    rows = frame if mode == 'all' else frame[~frame.sector.isin(['Others', 'MISSING_SECTOR'])]
    if rows.empty:
        return empty_geo_figure('No matching sector categories')
    rows = rows.sort_values(['total_startups', 'sector'], ascending=[False, True]).head(10).iloc[::-1]
    values = rows.total_startups.tolist()
    fig = go.Figure(go.Bar(x=values, y=rows.sector.tolist(), orientation='h',
        marker_color=['#64748B' if n in ('Others', 'MISSING_SECTOR') else COLORS['purple'] for n in rows.sector],
        text=[number(v) for v in values], textposition='outside', cliponaxis=False,
        customdata=[100*v/total if total else 0 for v in values],
        hovertemplate='%{y}<br>Records: %{x:,}<br>Selected cohort share: %{customdata:.2f}%<extra></extra>'))
    fig = format_figure(fig)
    fig.update_xaxes(title='Recognition records', range=[0,max(values)*1.25])
    fig.update_yaxes(automargin=True)
    return fig


@profile_industry
def sector_summary(frame):
    total = int(frame.total_startups.sum())
    named = frame[~frame.sector.isin(['Others','MISSING_SECTOR'])].sort_values(['total_startups','sector'],ascending=[False,True])
    others = int(frame.loc[frame.sector=='Others','total_startups'].sum())
    leader = f'{named.iloc[0].sector} · {number(named.iloc[0].total_startups)} records' if not named.empty else 'N/A'
    return [html.Div('Leading named sector: '+leader), html.Div(f'Others: {number(others)} records · {rate(100*others/total) if total else "N/A"} of selected cohort')]


@profile_industry
def composition(summary):
    total = int(summary['total_startups'])
    if not total:
        return empty_geo_figure()
    labels = ['Approved', 'Cancelled', 'Expired']
    values = [int(summary[k]) for k in ('approved_startups', 'cancelled_startups', 'expired_startups')]
    status_selected = bool(summary['status_selected'])
    fig = go.Figure(go.Pie(
        labels=labels, values=values, hole=.70, sort=False,
        marker=dict(colors=[COLORS['teal'], COLORS['yellow'], COLORS['red']], line=dict(color='#111E30', width=2)),
        textinfo='percent', textposition='auto',
        hovertemplate='<b>%{label}</b><br>Records: %{value:,}<br>Selected cohort share: %{percent:.2%}<extra></extra>',
        showlegend=True,
        textfont=dict(size=13),
    ))
    fig = format_figure(fig)
    fig.update_traces(labels=[f'{label} · {value:,}' for label, value in zip(labels, values)])
    centre = 'Selected records' if status_selected else 'Recognition records'
    detail = 'Status filter active' if status_selected else f'{rate(summary["approval_percentage"])} approved'
    fig.update_layout(showlegend=True, legend=dict(orientation='h', x=.5, xanchor='center', y=-.12, font=dict(size=12)), margin=dict(l=12,r=12,t=15,b=65), annotations=[dict(x=.5,y=.5,xref='paper',yref='paper',showarrow=False,align='center',text=f'<span style="font-size:13px;color:#94A3B8">{centre}</span><br><b>{total:,}</b><br><span style="font-size:13px;color:#2DD4BF">{detail}</span>',font=dict(size=26,color=COLORS['text']))])
    return fig


@profile_industry
def spotlight(frame,pairs,selected,benchmark):
    rows=frame[frame.industry==selected]
    if rows.empty: return [html.H5('No matching records')]
    r=rows.iloc[0]; total=frame.total_startups.sum()
    metrics=[('Recognition records',number(r.total_startups),'cyan'),('Sector categories',number(pairs.loc[(pairs.industry==selected)&(pairs.sector!='MISSING_SECTOR'),'sector'].nunique()),'purple'),('Approval rate',rate(r.approval_percentage),'teal'),('Selected cohort share',rate(100*r.total_startups/total),'yellow'),('National benchmark gap',f'{r.benchmark_gap:+.2f} pp' if pd.notna(r.benchmark_gap) else 'N/A','teal' if pd.notna(r.benchmark_gap) and r.benchmark_gap>=0 else 'red' if pd.notna(r.benchmark_gap) else 'muted')]
    return [html.Div('INDUSTRY SPOTLIGHT',className='geo-spot-label'),html.H4(selected,className='geo-spot-name'),html.P('Explore the selected industry',className='chart-subtitle')]+[html.Div([html.Div(k,className='geo-spot-label'),html.Div(v,className='geo-spot-value',style={'color':COLORS[c]})],className='geo-spot-metric') for k,v,c in metrics]


@profile_industry
def explorer(frame):
    fields=[('Industry','industry'),('Sector','sector'),('Records','total_startups'),('Approved','approved_startups'),('Cancelled','cancelled_startups'),('Expired','expired_startups'),('Approval (%)','approval_percentage'),('Non-approval (%)','non_approval_percentage')]
    columns=[]
    for label,key in fields:
        if key not in frame: continue
        col=dict(name=label,id=key)
        if key not in ('industry','sector'):
            col.update(type='numeric',format=Format(precision=2 if 'percentage' in key else 0,scheme=Scheme.fixed,group=Group.yes,nully='N/A'))
        columns.append(col)
    records=frame.astype(object).where(pd.notna(frame),None).to_dict('records')
    return create_performance_explorer("ind", "ind-performance-table", records, columns)


@profile_industry
def insights(data):
    s = data['summary'].iloc[0]
    if not s.total_startups:
        return [dbc.Alert('No matching records. Change the global filters to explore insights.', color='warning', className='mb-0')]

    def card(label, headline, metric, detail, icon, color, extra=None):
        children = [html.I(className=f'bi {icon} fs-3', style={'color': COLORS[color]}),
                    html.Div(label, className='geo-spot-label mt-2 mb-2'),
                    html.H4(headline, style={'color': COLORS[color], 'overflowWrap':'anywhere'}, className='ind-insight-headline mb-2'),
                    html.H3(metric, className='ind-insight-metric mb-2'),
                    html.P(detail, className='chart-subtitle mb-0')]
        if extra is not None:
            children.append(extra)
        return dbc.Col(dbc.Card(dbc.CardBody(children), className='glass-panel h-100 ind-insight-card', style={'borderTop':f'2px solid {COLORS[color]}'}), xs=12, md=6, xxl=3)

    cards = [card('INDUSTRY LEADERSHIP', str(s.leading_industry), number(s.leading_industry_count),
                  f'{rate(s.leading_industry_share)} of recognition records in the selected cohort.', 'bi-trophy', 'cyan')]
    has_sector = pd.notna(s.leading_named_sector_count) and s.leading_named_sector_count > 0
    cards.append(card('SECTOR LEADERSHIP', str(s.leading_named_sector) if has_sector else 'No named sector',
                      number(s.leading_named_sector_count) if has_sector else 'N/A',
                      (f'{100*float(s.leading_named_sector_count)/float(s.total_startups):.2f}% of selected cohort. Excludes Others and missing sector.' if has_sector else 'No specifically named sector in this cohort.'), 'bi-layers', 'purple'))
    if bool(s.status_selected) or pd.isna(s.approval_percentage):
        cards.append(card('RECOGNITION PERFORMANCE', 'Status filter active', number(s.total_startups),
                          'Selected recognition records. Choose All statuses to compare approval rates.', 'bi-shield-check', 'teal'))
    else:
        cards.append(card('RECOGNITION PERFORMANCE', rate(s.approval_percentage),
                          number(s.approved_startups), 'Approved records within the selected cohort.',
                          'bi-shield-check', 'teal', dbc.Progress(value=float(s.approval_percentage), color='success', className='mt-3 ind-approval-progress', style={'height':'6px'})))
    outliers = data['sector_non_approval']
    if bool(s.status_selected) or outliers.empty:
        cards.append(card('NON-APPROVAL OUTLIER', 'No comparison' if bool(s.status_selected) else 'No qualifying sectors', 'N/A',
                          'Choose All statuses to compare rates.' if bool(s.status_selected) else 'No qualifying sectors with more than 100 records.', 'bi-info-circle', 'muted'))
    else:
        r = outliers.iloc[0]
        benchmark = data['benchmark'].iloc[0].national_approval_percentage
        gap = f' {float(r.non_approval_percentage)-(100-float(benchmark)):+.2f} pp vs national.' if pd.notna(benchmark) else ''
        cards.append(card('NON-APPROVAL OUTLIER', str(r.sector), rate(r.non_approval_percentage),
                          f'Sector · {number(r.total_startups)} records.{gap} Highest rate among qualifying sectors.', 'bi-exclamation-triangle', 'red'))
    return [dbc.Row(cards, className='g-3'), html.P('Insights describe recognition patterns, not business success or failure.', className='chart-subtitle mt-3 mb-0')]


@profile_industry
def create_industry_page(filters=None, data=None, selection=None, table_mode="industries", sector_mode="named"):
    if data is None:
        data=get_industry_sector_data(filters or {})
    s=data['summary'].iloc[0]; industries=data['industries']; pairs=data['industry_sector']; sectors=data['sectors']; status=bool(s.status_selected)
    benchmark=data['benchmark'].iloc[0].national_approval_percentage
    leader=str(s.leading_industry) if not industries.empty else None
    selected=selection if selection in set(industries.industry) else leader
    if table_mode not in ('industries','sectors','industry_sector'): table_mode='industries'
    specs=[('ACTIVE INDUSTRIES',number(s.active_industries),'Industry categories','bi-buildings','cyan','industries'),('ACTIVE SECTORS',number(s.active_sectors),'Excluding missing sector','bi-layers','purple','sectors'),('LEADING INDUSTRY',leader or 'N/A',number(s.leading_industry_count)+' recognition records','bi-trophy','teal','leader'),('INDUSTRY CONCENTRATION',rate(s.leading_industry_share) if s.total_startups else 'N/A','Leading industry / selected cohort','bi-pie-chart','yellow','share')]
    kpis=dbc.Row([dbc.Col(create_geo_kpi(t,v,d,i,COLORS[c],component_id='ind-kpi-'+key),xs=12,sm=6,xl=3) for t,v,d,i,c,key in specs],className='g-3 mb-4')
    def chart(t,sub,fig,key,height=400): return create_geo_chart(t,sub,fig,height,component_id='ind-'+key)
    def row(*children): return dbc.Row(list(children),className='g-3 mb-4')
    def col(child,width=6): return dbc.Col(child,xs=12,xl=width)
    options=[{'label':str(n),'value':str(n)} for n in industries.industry]
    return html.Div([
        dbc.Alert('No industry records match the selected filters.',id='ind-empty-alert',color='warning',is_open=industries.empty),kpis,
        row(col(dbc.Card(dbc.CardBody([html.H5('Industry Universe',className='chart-title'),html.P('Select an industry to centre it. Bubble area represents recognition volume; hover for details.',className='chart-subtitle'),dbc.Select(id='ind-selection',options=options,value=selected,disabled=not options,className='dashboard-select mb-2'),dcc.Graph(id='ind-universe',figure=universe(industries,selected),config={'displayModeBar':False},responsive=True,animate=True,animation_options={'frame':{'duration':450,'redraw':False},'transition':{'duration':450,'ease':'cubic-in-out'}},className='dashboard-chart',style={'height':'440px'}),html.Div('Bubble area = recognition volume · Cyan ring = selected industry',className='chart-subtitle text-center mb-0')]),className='chart-card glass-panel h-100'),8),col(dbc.Card(dbc.CardBody(spotlight(industries,pairs,selected,benchmark),id='ind-spotlight-body'),className='glass-panel geo-spotlight h-100'),4)),
        row(col(chart('Industry-Sector Relationship','Selected industry; counts and share of industry records · top 10 categories plus remainder',sankey(pairs,selected),'sankey'),12)),
        row(col(chart('Industry Performance Matrix','Click a point to explore · median volume and national approval benchmark',matrix(industries,benchmark,status,selected),'matrix')),col(dbc.Card(dbc.CardBody([html.H5('Sector Concentration',className='chart-title'),html.P('Top 10 categories · shares use all filtered records',className='chart-subtitle'),dbc.Select(id='ind-sector-mode',options=[{'label':'Named Sectors','value':'named'},{'label':'All Categories','value':'all'}],value=sector_mode,className='dashboard-select mb-2'),dcc.Graph(id='ind-sectors',figure=sector_concentration(sectors,sector_mode),responsive=True,config={'displayModeBar':False},className='dashboard-chart',style={'height':'340px','width':'100%'}),html.Div(sector_summary(sectors),id='ind-sector-summary',className='chart-subtitle mb-0')]),className='chart-card glass-panel h-100'))),
        row(col(chart('Recognition Composition','Status counts within global filters',composition(s),'composition')),col(chart('Sector Non-Approval','More than 100 records; requires All statuses',non_approval_chart(data['sector_non_approval'],data['benchmark'].iloc[0],status),'outliers'))),
        dbc.Card(dbc.CardBody([html.H5('Business Intelligence Insights',className='section-title'),html.P('Automatically generated from the selected data cohort.',className='chart-subtitle'),html.Div(insights(data),id='ind-insights')]),className='glass-panel insight-panel mb-4'),
        dbc.Card(dbc.CardBody([html.H5('Industry & Sector Performance Explorer',className='section-title'),html.P('Search, sort and export recognition metrics.',className='section-description mb-3'),dbc.Select(id='ind-table-mode',options=[{'label':'Industry','value':'industries'},{'label':'Sector','value':'sectors'},{'label':'Industry-sector','value':'industry_sector'}],value=table_mode,className='dashboard-select mb-3'),html.Div(explorer(data[table_mode]),id='ind-table-container')]),className='glass-panel mb-4'),
        dbc.Card(dbc.CardBody([html.H5('Data Interpretation',className='chart-title'),html.P('National benchmark respects financial year only. Industry concentration uses the selected cohort. Others is retained; missing sector is excluded from the active sector KPI. Approval rates are unavailable under a specific status filter. Recognition status does not measure business success or failure.',className='mb-0')]),className='glass-panel')],id='industry-page-root',className='geography-page industry-page')
