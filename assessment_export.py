"""Standalone readable report exporter. No Streamlit or network dependencies."""
from html import escape
from collections.abc import Mapping
from math import isfinite
import re

LABELS = {'hba1c':'Current HbA1c (%)','target':'HbA1c goal (%)','drugs':'Selected therapies','goals':'Clinical priorities','current':'Background medication','history':'Safety and comorbidities','access':'Access concern','pmid':'PubMed ID','quote':'Supporting source passage','URL':'Publication link','Title':'Publication title','finding':'Evidence finding','applicability':'Applicability to this case','recommendation':'Pharmacist considerations — verify before use','limitations':'Evidence limitations','results':'Key results','evidence':'Reviewed evidence','audit':'Search audit','brief':'Decision brief','basis':'Cost basis','source':'Source','payer':'Payer context','coverage':'Coverage documentation','cost':'Economic documentation','errors':'Retrieval and synthesis limitations'}

def esc(value):
    return escape(str(value), quote=True)

def label(key):
    return LABELS.get(key, str(key).replace('_',' ').capitalize())

def value_html(value):
    if value is None or (isinstance(value,float) and not isfinite(value)):
        return 'Not recorded'
    if isinstance(value,bool):
        return 'Yes' if value else 'No'
    if isinstance(value,Mapping):
        return '<dl>'+''.join('<dt>'+esc(label(k))+'</dt><dd>'+value_html(v)+'</dd>' for k,v in value.items() if k not in ('Abstract','abstract','source_text','raw_extraction'))+'</dl>' if value else 'Not recorded'
    if isinstance(value,(list,tuple)):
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
            parts.append(section(label(k),value_html(v)))
        for k in data:
            if k not in ('question','results','inputs','costs','basis','source','payer','coverage','cost','brief','evidence','audit'): add(k)
    css='''body{font:15px/1.55 Arial,sans-serif;color:#142b40;max-width:880px;margin:36px auto;padding:0 24px}header{border-bottom:4px solid #167d80;padding-bottom:12px}h1{font-size:27px}h2{font-size:20px;color:#146e73;border-bottom:1px solid #d7e5e8;padding-bottom:6px}h3{font-size:15px;margin-bottom:4px}section{margin:24px 0}dt{font-weight:bold;margin-top:8px}dd{margin:0 0 10px 16px;overflow-wrap:anywhere}li{margin:8px 0}a{color:#146e73;overflow-wrap:anywhere}aside{background:#fff4e8;border-left:4px solid #b46c24;padding:12px;margin:20px 0}blockquote{border-left:3px solid #c5d2db;margin:10px 0;padding-left:14px}footer{font-size:12px;border-top:1px solid #d7e5e8;padding-top:12px}@media print{body{margin:0;padding:0}h2,h3{break-after:avoid}aside{break-inside:avoid}}'''
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8"><title>TheraValue — '+esc(kind)+'</title><style>'+css+'</style></head><body><header><strong>TheraValue</strong><h1>'+esc(kind)+'</h1><p>Saved research assessment</p></header>'+''.join(parts)+'<footer>Research prototype. Saved findings and assumptions are not independently validated; verify clinical interpretations, supporting sources and economic inputs before use. Retrieved abstracts do not constitute a systematic review.</footer></body></html>').encode('utf-8')
