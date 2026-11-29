"""Standalone readable report exporter. No Streamlit or network dependencies."""
from html import escape
from collections.abc import Mapping
from math import isfinite
from collections import defaultdict
import re

LABELS = {'hba1c':'Current HbA1c (%)','target':'HbA1c goal (%)','drugs':'Selected therapies','goals':'Clinical priorities','current':'Background medication','history':'Safety and comorbidities','access':'Access concern','pmid':'PubMed ID','quote':'Supporting source passage','URL':'Publication link','Title':'Publication title','finding':'Evidence finding','applicability':'Applicability to this case','recommendation':'Pharmacist considerations — verify before use','limitations':'Evidence limitations','results':'Key results','evidence':'Reviewed evidence','audit':'Search audit','brief':'Decision brief','basis':'Cost basis','source':'Source','payer':'Payer context','coverage':'Coverage documentation','cost':'Economic documentation','errors':'Retrieval and synthesis limitations'}

def esc(value):
    return escape(str(value), quote=True)

def label(key):
    return LABELS.get(key, str(key).replace('_',' ').capitalize())


HIDDEN = {'Abstract','abstract','source_text','raw_extraction'}
PREFERRED = ['PMID','arm','outcome','value','unit','weeks','measure','comparator','ci_low','ci_high','population','perspective','price_year','economic_horizon','trial_duration','country','cost_basis','model_type']

def table_html(rows):
    keys=list(dict.fromkeys(k for r in rows for k in r if k not in HIDDEN))
    keys=[k for k in PREFERRED if k in keys]+[k for k in keys if k not in PREFERRED]
    if not keys: return 'None recorded'
    # Split wide tables into readable panels; repeated row number preserves linkage.
    panels=[keys[i:i+6] for i in range(0,len(keys),6)]
    return ''.join('<div class="table-wrap"><table><thead><tr><th>Row</th>'+''.join('<th>'+esc(label(k))+'</th>' for k in panel)+'</tr></thead><tbody>'+''.join('<tr><th scope="row">'+str(i+1)+'</th>'+''.join('<td>'+value_html(r.get(k))+'</td>' for k in panel)+'</tr>' for i,r in enumerate(rows))+'</tbody></table></div>' for panel in panels)

def finite_number(v):
    return isinstance(v,(int,float)) and not isinstance(v,bool) and isfinite(v)

def bar_chart(title, items, unit):
    # Offline, print-friendly SVG; negative values extend left of zero.
    if not items or not all(finite_number(v) for _,v in items): return ''
    lo=min(0,min(v for _,v in items)); hi=max(0,max(v for _,v in items))
    if hi==lo: hi=lo+1
    x0=350; width=400; scale=lambda v:x0+(v-lo)/(hi-lo)*width
    zero=scale(0); height=50+46*len(items)
    out=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 {height}" role="img" aria-label="{esc(title)}">',f'<line x1="{zero}" y1="12" x2="{zero}" y2="{height-20}" stroke="#8696a5"/>']
    for i,(name,v) in enumerate(items):
        y=16+46*i; x=scale(v); color=['#24665F','#526B83','#8B9BA8','#B5C5C2'][i%4]
        # Long names remain fully visible in the accompanying table.
        name=str(name); short=name if len(name)<=45 else name[:42]+'…'
        out.append(f'<text x="8" y="{y+17}" font-size="13" fill="#142b40">{esc(short)}</text><rect x="{min(x,zero)}" y="{y}" width="{abs(x-zero)}" height="24" fill="{color}"/><text x="765" y="{y+17}" font-size="13" fill="#142b40">{esc(format(v,",.6g"))} {esc(unit)}</text>')
    out.append('</svg>')
    return '<figure><figcaption>'+esc(title)+'</figcaption>'+''.join(out)+'</figure>'

def saved_charts(kind,data):
    out=[]
    if kind=='Clinical comparison':
        groups=defaultdict(list)
        for r in data.get('evidence') or []:
            if not isinstance(r,Mapping) or r.get('measure') not in ('change from baseline','between-arm difference','event rate') or not finite_number(r.get('value')): continue
            k=tuple(str(r.get(x,'')) for x in ('PMID','outcome','unit','weeks','measure','population'))+(str(r.get('comparator','')) if r.get('measure')=='between-arm difference' else '',)
            groups[k].append(r)
        for k,rr in groups.items():
            if len(rr)<2 or len({r.get('arm') for r in rr})!=len(rr): continue
            title=f'{k[1]} · {k[4]} · {k[3]} weeks · PMID {k[0]}' + (f' · vs {k[6]}' if k[6] else '')
            out.append(bar_chart(title,[(r.get('arm',''),r['value']) for r in rr],k[2]))
    elif kind=='Budget scenario':
        r=data.get('results') or {}
        if all(finite_number(r.get(k)) for k in ('Current expenditure','Scenario expenditure')):
            out.append(bar_chart('Modeled medication expenditure',[(k,r[k]) for k in ('Current expenditure','Scenario expenditure')],'USD'))
    return section('Charts reconstructed from saved results',''.join(out)+'<p>Charts reproduce saved point estimates; confidence intervals, where saved, are reported in the evidence tables. No cross-study pooling.</p>') if out else ''

def value_html(value):
    if value is None or (isinstance(value,float) and not isfinite(value)):
        return 'Not recorded'
    if isinstance(value,bool):
        return 'Yes' if value else 'No'
    if isinstance(value,Mapping):
        return '<dl>'+''.join('<dt>'+esc(label(k))+'</dt><dd>'+value_html(v)+'</dd>' for k,v in value.items() if k not in ('Abstract','abstract','source_text','raw_extraction'))+'</dl>' if value else 'Not recorded'
    if isinstance(value,(list,tuple)):
        if value and all(isinstance(v,Mapping) for v in value): return table_html(value)
        return '<ol>'+''.join('<li>'+value_html(v)+'</li>' for v in value)+'</ol>' if value else 'None recorded'
    s=str(value)
    if re.fullmatch(r'https?://[^\s<>]+',s):
        return '<a href="'+esc(s)+'">'+esc(s)+'</a>'
    return esc(s).replace('\n','<br>') or 'Not recorded'

def section(title,body):
    return '<section><h2>'+esc(title)+'</h2>'+body+'</section>'

def make_report(record):
    kind=str(record.get('type','Assessment'))
    data=record.get('data',{})
    if not isinstance(data,Mapping): data={'Saved data':data}
    parts=[]
    def add(k,title=None):
        if k in data: parts.append(section(title or label(k),value_html(data[k])))
    if kind=='Clinical review' and isinstance(data.get('profile'),Mapping):
        p=data['profile']; history=p.get('history') or []; blocked=any(x in history for x in ('Pregnancy','MTC/MEN2 history'))
        add('profile','Patient profile')
        if 'Pregnancy' in history:
            parts.append('<aside><b>Priority safety concern: Pregnancy</b><p>Do not use this review to initiate GLP-1 therapy. Confirm pregnancy status and discuss pregnancy-appropriate diabetes management with the treating clinician.</p><a href="https://professional.diabetes.org/standards-of-care">ADA Standards of Care</a></aside>')
        if 'MTC/MEN2 history' in history:
            parts.append('<aside><b>Potential major product-specific contraindication</b><p>Confirm history and current product labeling before treatment selection.</p></aside>')
        a,b=p.get('hba1c'),p.get('target')
        if isinstance(a,(int,float)) and isinstance(b,(int,float)) and isfinite(a) and isfinite(b): parts.append(section('HbA1c minus stated goal',esc(f'{a-b:+.1f} percentage points')))
        sections=data.get('sections') or {}; papers=data.get('papers') or {}; coverage=data.get('coverage') or {}
        if isinstance(sections,Mapping) and isinstance(papers,Mapping) and isinstance(coverage,Mapping):
            domains=list(dict.fromkeys([*history,*(p.get('goals') or []),*coverage,*sections]))
            for domain in domains:
                if domain in ('Unknown','None reported'): continue
                s=sections.get(domain)
                if not isinstance(s,Mapping):
                    parts.append(section(domain,'No passage-matched synthesis saved for this domain.')); continue
                body=''.join('<h3>'+esc(label(k))+'</h3><p>'+value_html(s[k])+'</p>' for k in ('finding','applicability','limitations','recommendation') if k in s and (k!='recommendation' or not blocked))
                if blocked: body+='<p><b>Treatment preference deferred because of the priority safety concern.</b></p>'
                for ref in s.get('sources') or []:
                    if not isinstance(ref,Mapping): continue
                    pmid=str(ref.get('pmid','')); paper=papers.get(pmid,{})
                    body+='<h3>'+esc(paper.get('Title','Supporting publication'))+'</h3>'
                    if pmid.isdigit(): body+='<p><a href="https://pubmed.ncbi.nlm.nih.gov/'+pmid+'/">PMID '+pmid+'</a></p>'
                    body+='<blockquote>'+value_html(ref.get('quote'))+'</blockquote>'
                parts.append(section(domain,body))
            if papers:
                parts.append(section('Retrieved candidate publications (not all necessarily supporting conclusions)',value_html(list(papers.values()))))
        access=p.get('access')
        access_notes={'High patient cost':'Obtain actual copays, deductible status and ongoing affordability. Do not infer patient cost from list price.','Coverage restrictions':'Check plan-specific eligibility, prior authorization, alternatives and exceptions.','Administration preference':'Clarify route, frequency and ability to administer.'}
        parts.append(section('Access and medication reconciliation',value_html(access)+'<p>'+esc(access_notes.get(access,'Confirm coverage and preferences before selection.'))+'</p><p>Background therapy: '+value_html(p.get('current'))+'</p><p><a href="https://dailymed.nlm.nih.gov/dailymed/">Review current product-specific labeling in DailyMed</a> (manual verification required).</p>'))
        for k in ('evidence','contrasts','errors','audit'): add(k)
    else:
        for k in ('question','results','inputs','costs','basis','source','payer','coverage','cost','brief','evidence','audit'):
            if k not in data: continue
            v=data[k]
            names={'inputs':['Current treatment','Alternative treatment','Current supply cost (USD)','Alternative supply cost (USD)','Current supply days','Alternative supply days','Eligible patients','Switching proportion (%)','Years','Cost source and perspective'],'costs':['Intervention supply cost (USD)','Comparator supply cost (USD)','Intervention supply days','Comparator supply days']}.get(k)
            if names and isinstance(v,(list,tuple)) and len(v)==len(names): v=dict(zip(names,v))
            parts.append(section(label(k),table_html([v]) if k=='results' and isinstance(v,Mapping) else value_html(v)))
        for k in data:
            if k not in ('question','results','inputs','costs','basis','source','payer','coverage','cost','brief','evidence','audit'): add(k)
    charts=saved_charts(kind,data)
    if charts: parts.append(charts)
    css='''body{font:15px/1.55 Arial,sans-serif;color:#142b40;max-width:880px;margin:36px auto;padding:0 24px}header{border-bottom:4px solid #167d80;padding-bottom:12px}h1{font-size:27px}h2{font-size:20px;color:#146e73;border-bottom:1px solid #d7e5e8;padding-bottom:6px}h3{font-size:15px;margin-bottom:4px}section{margin:24px 0}dt{font-weight:bold;margin-top:8px}dd{margin:0 0 10px 16px;overflow-wrap:anywhere}li{margin:8px 0}a{color:#146e73;overflow-wrap:anywhere}aside{background:#fff4e8;border-left:4px solid #b46c24;padding:12px;margin:20px 0}blockquote{border-left:3px solid #c5d2db;margin:10px 0;padding-left:14px}table{width:100%;border-collapse:collapse;table-layout:fixed;font-size:12px;margin:12px 0 18px}th,td{border:1px solid #d7e5e8;padding:7px;vertical-align:top;overflow-wrap:anywhere}thead th{background:#e5eff2;text-align:left}th:first-child{width:32px}tbody tr:nth-child(even){background:#f7fafb}.table-wrap{margin-bottom:14px}figure{margin:18px 0;break-inside:avoid}figcaption{font-weight:bold;margin-bottom:8px}svg{width:100%;height:auto}footer{font-size:12px;border-top:1px solid #d7e5e8;padding-top:12px}@media print{body{margin:0;padding:0}h2,h3{break-after:avoid}aside{break-inside:avoid}thead{display:table-header-group}tr{break-inside:avoid}}'''
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8"><title>TheraValue — '+esc(kind)+'</title><style>'+css+'</style></head><body><header><strong>TheraValue</strong><h1>'+esc(kind)+'</h1><p>Saved research assessment</p></header>'+''.join(parts)+'<footer>Research prototype. Saved findings and assumptions are not independently validated; verify clinical interpretations, supporting sources and economic inputs before use. Retrieved abstracts do not constitute a systematic review.</footer></body></html>').encode('utf-8')
