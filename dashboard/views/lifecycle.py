"""Lifecycle dashboard view; callback registration is separate."""
import pandas as pd
import plotly.graph_objects as go
from dash import html, dcc
from components.performance_explorer import create_performance_explorer
from dash.dash_table.Format import Format, Group, Scheme
import dash_bootstrap_components as dbc
from data import get_lifecycle_data
from views.geography import create_geo_kpi, create_geo_chart, format_figure, empty_geo_figure

from time import perf_counter
from functools import wraps

def _profile_lifecycle(func):
    @wraps(func)
    def wrapped(*args, **kwargs):
        start = perf_counter()
        try:
            return func(*args, **kwargs)
        finally:
            print(f"[LIFECYCLE PROFILE] {func.__name__}={(perf_counter()-start)*1000:.2f} ms", flush=True)
    return wrapped

AGE='startup_age_category_completed'
STAGE='development_stage'
INC='incorporation_timing_category'
REC='recognition_timing_category'
LABELS={'LESS_THAN_1_YEAR':'Under 1 year','1_TO_3_YEARS':'1–3 years','4_TO_5_YEARS':'4–5 years','6_TO_10_YEARS':'6–10 years','ABOVE_10_YEARS':'Over 10 years','REVIEW_REQUIRED':'Review required','MISSING_STAGE':'Missing stage','BEFORE_FINANCIAL_YEAR':'Before FY','WITHIN_FINANCIAL_YEAR':'Within FY','AFTER_FINANCIAL_YEAR':'After FY (review)','INCORPORATED_BEFORE_RECOGNITION_YEAR':'Before recognition year','SAME_YEAR':'Same year','INCORPORATED_AFTER_RECOGNITION_YEAR':'After recognition year'}
AGES=list(LABELS)[:6]
STAGES=['Ideation','Validation','Early Traction','Scaling','MISSING_STAGE']
PALETTE=['#22D3EE','#A78BFA','#2DD4BF','#FBBF24','#94A3B8','#FB7185']
MODES={'ages':'Age categories','stages':'Development stages','age_stage':'Age and stage','incorporation_timing':'Incorporation timing','recognition_timing':'Recognition timing'}
def label(v): return LABELS.get(v,str(v))
def num(v): return f'{int(v):,}' if pd.notna(v) else 'N/A'
def pct(v): return f'{float(v):.2f}%' if pd.notna(v) else 'N/A'
def share(n,total): return 100*n/total if total else float('nan')
def count(frame,key,value): return int(frame.loc[frame[key]==value,'total_startups'].sum())
def finish(fig,height=300):
    format_figure(fig,height)
    fig.update_layout(uirevision='lifecycle',margin=dict(l=25,r=25,t=25,b=45))
    return fig

@_profile_lifecycle
def maturity_ring(data):
    total=int(data['summary'].iloc[0].total_startups)
    young=sum(count(data['ages'],AGE,a) for a in AGES[:2])
    if not total: return empty_geo_figure(height=250)
    fig=go.Figure(go.Pie(values=[young,total-young],labels=['Under four completed years','Other / review'],hole=.76,sort=False,direction='clockwise',marker=dict(colors=[PALETTE[0],PALETTE[1]],line=dict(width=0)),textinfo='none',hovertemplate='%{label}<br>Records: %{value:,}<br>Share: %{percent:.2%}<extra></extra>'))
    finish(fig,250)
    fig.update_layout(showlegend=False,margin=dict(l=20,r=20,t=20,b=20),annotations=[dict(text=f'<b>{pct(share(young,total))}</b><br><span style="font-size:11px">EARLY MATURITY</span>',x=.5,y=.5,showarrow=False,font=dict(size=25))])
    return fig


def maturity_details(young,total):
    insight=(f'Approximately {young/total*10:.1f} out of 10 recognition records are associated with startups under four completed years old.' if total else 'No matching records. Change the global filters.')
    return [
        dbc.Row([
            dbc.Col([html.Div('TOTAL RECORDS',className='geo-spot-label'),html.H4(num(total),className='mb-0')],width=6),
            dbc.Col([html.Div('OTHER / REVIEW',className='geo-spot-label'),html.H4(num(total-young),style={'color':PALETTE[1]},className='mb-0')],width=6),
        ],className='g-3 life-maturity-metrics'),
        html.Div([html.I(className='bi bi-lightbulb'),html.Div([html.Strong('Maturity insight'),html.P(insight,className='mb-0')])],className='life-maturity-insight')
    ]


@_profile_lifecycle
def stage_spectrum(frame):
    if frame.empty: return empty_geo_figure(height=260)
    f=frame.set_index(STAGE).reindex(STAGES).dropna(subset=['total_startups']).reset_index()
    fig=go.Figure()
    for _,r in f.iterrows():
        i=STAGES.index(r[STAGE]); n=int(r.total_startups)
        fig.add_trace(go.Scatter(x=[i],y=[0],mode='markers',name=label(r[STAGE]),marker=dict(size=[n],sizemode='area',sizeref=2*float(f.total_startups.max())/95**2,color=PALETTE[i],opacity=.8,line=dict(color=PALETTE[i],width=3)),customdata=[[num(n),pct(r.share_percentage),pct(r.approval_percentage)]],hovertemplate='%{fullData.name}<br>Records: %{customdata[0]}<br>Share: %{customdata[1]}<br>Approval: %{customdata[2]}<extra></extra>'))
        fig.add_annotation(x=i,y=-.88,text=f'{label(r[STAGE])}<br><b>{num(n)}</b><br>{pct(r.share_percentage)}',showarrow=False,font=dict(size=11,color=PALETTE[i]))
    finish(fig,260); fig.update_layout(showlegend=False,xaxis=dict(range=[-.65,4.65],visible=False),yaxis=dict(range=[-1,1],visible=False)); return fig

@_profile_lifecycle
def volume_chart(frame,key,height=300):
    if frame.empty: return empty_geo_figure(height=height)
    fig=go.Figure(go.Bar(x=[label(v) for v in frame[key]],y=frame.total_startups,marker_color=[PALETTE[i%6] for i in range(len(frame))],text=[num(v) for v in frame.total_startups],textposition='outside',cliponaxis=False,customdata=[[pct(v)] for v in frame.share_percentage],hovertemplate='%{x}<br>Records: %{y:,}<br>Share: %{customdata[0]}<extra></extra>'))
    finish(fig,height); fig.update_yaxes(range=[0,max(frame.total_startups)*1.22],title='Records'); return fig

@_profile_lifecycle
def maturity_matrix(frame,mode='volume',status=False):
    if frame.empty: return empty_geo_figure(height=360)
    if mode=='approval' and status: return empty_geo_figure(height=360)
    lookup={(r[AGE],r[STAGE]):r for _,r in frame.iterrows()}
    z=[]; texts=[]; hover=[]
    for a in AGES:
        zr=[]; tr=[]; hr=[]
        for s in STAGES:
            r=lookup.get((a,s)); n=int(r.total_startups) if r is not None else 0
            p=r.approval_percentage if r is not None else float('nan')
            zr.append(n if mode=='volume' else (float(p) if pd.notna(p) else None))
            tr.append(num(n) if mode=='volume' else pct(p))
            hr.append(f'{label(a)} · {label(s)}<br>Records: {num(n)}<br>Approval: {pct(p)}')
        z.append(zr); texts.append(tr); hover.append(hr)
    fig=go.Figure(go.Heatmap(x=[label(s) for s in STAGES],y=[label(a) for a in AGES],z=z,text=texts,customdata=hover,hovertemplate='%{customdata}<extra></extra>',colorscale=[[0,'#172437'],[.5,'#0E7490'],[1,'#2DD4BF']],zmin=0,zmax=100 if mode=='approval' else None,xgap=3,ygap=3,colorbar=dict(title='Approval %' if mode=='approval' else 'Records',thickness=10)))
    finish(fig,360)
    peak=100 if mode=='approval' else max(1,max(max(row) for row in z))
    annotations = []
    for i,a in enumerate(AGES):
        for j,stage in enumerate(STAGES):
            v=z[i][j]
            annotations.append(dict(x=label(stage),y=label(a),text=texts[i][j],showarrow=False,font=dict(size=12,color='#071923' if v is not None and v/peak>=.72 else '#E2E8F0')))
    fig.update_layout(annotations=annotations)
    fig.update_yaxes(autorange='reversed'); return fig

@_profile_lifecycle
def status_chart(frame,status=False):
    if frame.empty: return empty_geo_figure(height=300)
    fig=go.Figure()
    for name,key,c in [('Approved','approved_startups',PALETTE[2]),('Cancelled','cancelled_startups',PALETTE[3]),('Expired','expired_startups',PALETTE[5])]:
        fig.add_bar(name=name,x=[label(v) for v in frame[AGE]],y=frame[key],marker_color=c,hovertemplate='%{x}<br>%{fullData.name}: %{y:,}<extra></extra>')
    finish(fig); fig.update_layout(barmode='stack',showlegend=True,legend=dict(orientation='h',y=1.08,x=0),margin=dict(l=25,r=25,t=48,b=45)); return fig

@_profile_lifecycle
def timing_donut(frame):
    if frame.empty: return empty_geo_figure(height=300)
    fig=go.Figure(go.Pie(labels=[label(v) for v in frame[INC]],values=frame.total_startups,hole=.68,sort=False,marker=dict(colors=[{'BEFORE_FINANCIAL_YEAR':PALETTE[0],'WITHIN_FINANCIAL_YEAR':PALETTE[1],'AFTER_FINANCIAL_YEAR':PALETTE[5]}.get(v,PALETTE[4]) for v in frame[INC]]),textinfo='percent',texttemplate='%{percent:.2%}',hovertemplate='%{label}<br>%{value:,} records<extra></extra>'))
    finish(fig); fig.update_layout(showlegend=True,legend=dict(orientation='h',y=-.08,x=.5,xanchor='center',font=dict(size=10)),margin=dict(l=15,r=15,t=10,b=65),annotations=[dict(text=f'<b>{num(frame.total_startups.sum())}</b><br>Records',x=.5,y=.5,showarrow=False,font=dict(size=18))]); return fig

@_profile_lifecycle
def table_payload(frame):
    fields=[(AGE,'Age'),(STAGE,'Stage'),(INC,'Incorporation timing'),(REC,'Recognition timing'),('total_startups','Records'),('approved_startups','Approved'),('cancelled_startups','Cancelled'),('expired_startups','Expired'),('approval_percentage','Approval (%)'),('non_approval_percentage','Non-approval (%)')]
    f=frame.copy(); cols=[]
    for k,title in fields:
        if k not in f: continue
        col=dict(id=k,name=title)
        if k in (AGE,STAGE,INC,REC): f[k]=f[k].map(label)
        else: col.update(type='numeric',format=Format(precision=2 if 'percentage' in k else 0,scheme=Scheme.fixed,group=Group.yes,nully='N/A'))
        cols.append(col)
    return f.astype(object).where(pd.notna(f),None).to_dict('records'),cols

@_profile_lifecycle
def insights(data):
    s=data['summary'].iloc[0]; total=int(s.total_startups)
    if not total: return dbc.Alert('No matching records. Change the global filters.',color='warning')
    known=data['stages'].loc[data['stages'][STAGE]!='MISSING_STAGE']; leaders=known.loc[known.total_startups==known.total_startups.max(),STAGE].tolist(); leader=' / '.join(map(label,leaders)) if leaders else 'N/A'
    specs=[('LEADING STAGE',leader,num(s.leading_stage_count),'Joint leaders' if len(leaders)>1 else 'Largest known stage',PALETTE[0]),('EARLY STAGES',pct(share(s.early_stage_records,total)),num(s.early_stage_records),'Ideation and validation',PALETTE[1]),('MISSING STAGE',num(s.missing_stage_records),pct(share(s.missing_stage_records,total)),'Records without stage information',PALETTE[3]),('DATE QUALITY',num(s.review_required_records),'Review required','Age classification requires review',PALETTE[5])]
    cards=dbc.Row([dbc.Col(dbc.Card(dbc.CardBody([html.Div(t,className='geo-spot-label'),html.H4(v,style={'color':c}),html.H5(m),html.P(d,className='chart-subtitle mb-0')]),className='glass-panel h-100 life-insight-card',style={'borderTop':f'2px solid {c}'}),xs=12,md=6,xxl=3) for t,v,m,d,c in specs],className='g-3')
    return html.Div([dbc.Alert('Small cohort (fewer than 50 records): interpret percentages cautiously.',color='warning',className='life-cohort-alert') if total<50 else None,cards])

@_profile_lifecycle
def kpi_specs(data):
    s=data['summary'].iloc[0]; total=int(s.total_startups); same=count(data['recognition_timing'],REC,'SAME_YEAR')
    return [('Recognition records',num(total),'Selected cohort','bi-database',PALETTE[0],'total'),('Leading age group',label(s.leading_age_category),num(s.leading_age_count)+' records','bi-hourglass-split',PALETTE[1],'age'),('Leading stage',label(s.leading_stage),num(s.leading_stage_count)+' records','bi-bar-chart',PALETTE[2],'stage'),('Same-year recognition',pct(share(same,total)),num(same)+' records','bi-calendar-check',PALETTE[3],'same')]

@_profile_lifecycle
def create_lifecycle_page(filters=None,data=None,matrix_mode='volume',table_mode='ages'):
    data=get_lifecycle_data(filters) if data is None else data
    s=data['summary'].iloc[0]; status=bool(s.status_selected); total=int(s.total_startups)
    young=sum(count(data['ages'],AGE,a) for a in AGES[:2]); matrix_mode='volume' if status else matrix_mode
    table_mode=table_mode if table_mode in MODES else 'ages'; records,columns=table_payload(data[table_mode])
    def row(*items): return dbc.Row(list(items),className='g-3 mb-3')
    def col(item,w=6): return dbc.Col(item,xs=12,xl=w)
    def panel(children): return dbc.Card(dbc.CardBody(children),className='glass-panel chart-card h-100')
    def chart(title,sub,fig,key,height=300): return create_geo_chart(title,sub,fig,height,component_id='life-'+key)
    hero=panel([
        html.Div([html.H5([html.I(className='bi bi-pie-chart me-2'), 'Ecosystem Maturity Intelligence'],className='chart-title mb-0'),html.Span('COHORT ANALYSIS',className='geo-spot-label')],className='life-maturity-heading'),
        dbc.Row([
            dbc.Col([
                html.Div('EARLY MATURITY RECORDS',className='geo-spot-label'),
                html.H2(num(young),id='life-maturity-value',className='life-maturity-number'),
                html.P('Recognition records associated with startups under four completed years old.',className='chart-subtitle'),
                html.Div(maturity_details(young,total),id='life-maturity-detail')
            ],xs=12,md=7,className='align-self-center'),
            dbc.Col([
                html.Div(dcc.Graph(id='life-ring',figure=maturity_ring(data),config={'displayModeBar':False},style={'height':'250px','width':'100%'}),className='life-maturity-donut'),
                html.Div([html.Span([html.I(style={'background':PALETTE[0]}),'Under 4 years']),html.Span([html.I(style={'background':PALETTE[1]}),'Other / review'])],className='life-maturity-legend')
            ],xs=12,md=5,className='align-self-center')
        ],className='g-4 align-items-center')
    ])
    matrix=panel([html.H5('Lifecycle Maturity Matrix',className='chart-title'),html.P('Completed age × recorded development stage',className='chart-subtitle'),dbc.Select(id='life-matrix-mode',options=[{'label':'Recognition volume','value':'volume'},{'label':'Approval rate','value':'approval','disabled':status}],value=matrix_mode,className='dashboard-select mb-2'),dcc.Graph(id='life-matrix',figure=maturity_matrix(data['age_stage'],matrix_mode,status),config={'displayModeBar':False},style={'height':'360px'})])
    table=create_performance_explorer('life', 'life-performance-table', records, columns)
    return html.Div([html.Div(dbc.Alert('No matching records. Change the global filters.',color='warning') if not total else None,id='life-empty'),row(col(html.Div(hero,className='life-hero'),12)),row(*[dbc.Col(create_geo_kpi(t,v,d,i,c,component_id='life-kpi-'+k),xs=12,sm=6,xl=3) for t,v,d,i,c,k in kpi_specs(data)]),row(col(chart('Development Stage Spectrum','Bubble area represents recognition volume; stages are not transitions.',stage_spectrum(data['stages']),'stages',260),12)),row(col(chart('Startup Maturity Spectrum','Completed age at financial year end',volume_chart(data['ages'],AGE),'ages')),col(chart('Recognition Status by Age','Recognition counts by recorded status',status_chart(data['ages'],status),'status'))),row(col(matrix,12)),row(col(chart('Incorporation Timing','Relative to recognition financial year',timing_donut(data['incorporation_timing']),'incorporation')),col(chart('Recognition Timing','Calendar-year categories, not exact elapsed duration',volume_chart(data['recognition_timing'],REC),'recognition'))),dbc.Card(dbc.CardBody([html.H5('Lifecycle Intelligence Insights',className='section-title'),html.Div(insights(data),id='life-insights')]),className='glass-panel mb-4'),dbc.Card(dbc.CardBody([html.H5('Lifecycle Performance Explorer',className='section-title'),dbc.Select(id='life-table-mode',options=[{'label':v,'value':k} for k,v in MODES.items()],value=table_mode,className='dashboard-select mb-3'),table]),className='glass-panel mb-4'),panel([html.H5('Data Interpretation',className='chart-title'),html.P('Age is measured at financial year end. Missing stages and review-required dates are retained. Recognition status does not measure business survival. Rates are unavailable when a specific status is selected. Small cohorts require caution.',className='mb-0')])],id='lifecycle-page-root',className='geography-page lifecycle-page')
