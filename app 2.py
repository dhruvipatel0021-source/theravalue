import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.io as pio
pio.templates.default = "plotly_white"
pio.templates["plotly_white"].layout.paper_bgcolor = "#FFFFFF"
pio.templates["plotly_white"].layout.plot_bgcolor = "#FFFFFF"
pio.templates["plotly_white"].layout.font.color = "#243249"
import json,re,itertools,copy
import importlib
import engine
importlib.reload(engine)
from engine import retrieve_ranked,search_pubmed,full_text,evidence_check,comparison,compatible,incremental,budget_model,build_query,screen,recover_passage,direct_contrast,normalize_source,canonical_outcome,verified_contrasts,brief_from_verified,relevant_rows,drugs_in
from ai import ask,numeric_extract,retry_extract,economic_extract
st.set_page_config(page_title='TheraValue',layout='wide')
st.markdown("""<style>
 .stApp{background:#F7F9FA;color:#142B40}
[data-testid="stHeader"]{background:#F7F9FA}
.block-container{max-width:1450px;padding:3.5rem 2rem 2.5rem!important}
h1,h2,h3{color:#142B40;letter-spacing:-.035em;overflow-wrap:anywhere} h1{font-size:2.25rem!important} h2{font-size:1.5rem!important} h3{font-size:1.15rem!important}
.brand{display:flex;align-items:center;gap:10px;color:#142B40;font-size:25px;font-weight:750;letter-spacing:-.04em}.brand svg{flex:none}.brand em,.mission-brand em{font-style:normal;color:#167D80}
.mission{position:relative;overflow:hidden;display:flex;align-items:center;gap:30px;padding:32px 30px 48px;border:1px solid #D7E5E8;border-radius:18px;background:linear-gradient(115deg,#FFFFFF 40%,#E2F1F2);margin:8px 0 14px;isolation:isolate}.mission-wave{position:absolute;bottom:0;left:0;width:100%;height:72px;z-index:-1;opacity:.7}.mission-brand{display:flex;align-items:center;gap:14px;font-size:clamp(25px,3.1vw,46px);font-weight:800;letter-spacing:-.045em;white-space:nowrap}.mission-copy{border-left:1px solid #B5CFD4;padding-left:28px;max-width:700px}.mission-copy p{font-size:1.04rem;line-height:1.6;color:#18364A;margin:8px 0 0}.eyebrow{font-size:12px;letter-spacing:.14em;font-weight:750;color:#146E73;margin:5px 0 8px}.section-intro{padding:8px 4px 4px}.section-intro h1{margin:0;padding:0;line-height:1.2}.section-intro p{color:#526579;margin:10px 0 0}.section-intro .rule{width:72px;height:4px;background:#167D80;border-radius:4px;margin-top:12px}
[data-testid="stVerticalBlockBorderWrapper"]{border-radius:14px;background:#FFFFFF;border-color:#D7E1E7}
[data-testid="stMetric"]{background:#FFFFFF;border:1px solid #D7E1E7;padding:14px 16px;border-radius:12px}
.stButton button,.stDownloadButton button{border-radius:9px;font-weight:600;min-height:44px;height:auto;white-space:normal;line-height:1.35;padding:.55rem .7rem;background:#FFFFFF!important;color:#142B40!important;border:1px solid #C5D2DB!important}
.stButton button p,.stDownloadButton button p{color:inherit!important}.stButton button[kind="primary"]{background:#146E73!important;color:#FFFFFF!important;border-color:#146E73!important}
.stButton button:hover:not(:disabled),.stDownloadButton button:hover:not(:disabled){border-color:#167D80!important;box-shadow:0 0 0 1px #167D80}.stButton button:disabled,.stDownloadButton button:disabled{background:#E9EDF2!important;color:#59677A!important}
.st-key-topnav{background:#11283C;border-radius:14px;padding:10px 12px}.st-key-topnav .stButton button{background:#11283C!important;color:#F5FAFC!important;border-color:#11283C!important}.st-key-topnav .stButton button[kind="primary"]{background:#176B73!important;color:#FFFFFF!important;border-color:#176B73!important}
.feature-icon{width:48px;height:48px;border-radius:12px;display:grid;place-items:center;margin-bottom:8px}.feature-icon svg{width:28px;height:28px}.feature-desc{color:#354D61;font-size:.94rem;line-height:1.5;min-height:66px;margin:0}
.st-key-feature0,.st-key-feature1,.st-key-feature2,.st-key-feature3{padding:16px;border:1px solid #D7E1E7;border-radius:15px;height:100%}.st-key-feature0{background:#EDF6F5}.st-key-feature1{background:#F3EFF8}.st-key-feature2{background:#EDF4FA}.st-key-feature3{background:#EFF5F0}
.st-key-feature0 button{background:#155762!important;color:white!important}.st-key-feature1 button{background:#504364!important;color:white!important}.st-key-feature2 button{background:#204D70!important;color:white!important}.st-key-feature3 button{background:#315D48!important;color:white!important}
[data-testid="stMarkdownContainer"] p{overflow-wrap:anywhere}[data-testid="stExpander"]{background:#FFFFFF;border-radius:10px}[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p{color:#536579}[data-testid="stSidebar"]{background:#FFFFFF}.stPlotlyChart{border:1px solid #D7E1E7;border-radius:12px}a{color:#146E73!important}div[data-testid="stVerticalBlock"]{gap:.8rem}[data-testid="stHorizontalBlock"]{align-items:stretch}
@media(max-width:850px){.block-container{padding:3.5rem 1rem 2rem!important}.mission{flex-direction:column;align-items:flex-start;gap:14px;padding:22px 22px 42px}.mission-copy{border-left:0;padding-left:0}.feature-desc{min-height:0}}
</style>""",unsafe_allow_html=True)
S=st.session_state
for k,v in dict(page='Overview',objective=0,work={},library={},reports=[],verified_library={}).items():
    if k not in S:S[k]=v
try:KEY=st.secrets.get('GROQ_API_KEY','')
except Exception:KEY=''
PAGES=['Overview','HEOR & Formulary','Clinical Review','Evidence Library','My Assessments','Methodology']
OBJ=['Compare therapies','Evaluate economic value','Estimate budget impact','Conduct a formulary review']
EX=['How do Drug A and Drug B compare for glycemic control and tolerability?','What is the additional medication cost per additional HbA1c reduction?','How would changing treatment uptake affect pharmacy expenditure?','What clinical, economic and access evidence supports a formulary change?']
DRUGS=['tirzepatide','semaglutide','liraglutide','dulaglutide','exenatide','lixisenatide']
def go(p):S.page=p
def launch(i):S.objective=i;S.page=PAGES[1]
def select_mode(i):S.objective=i
def save(kind,data):S.reports.append(dict(type=kind,data=copy.deepcopy(data)));st.success('Saved for this session. Export from My Assessments.')
def assessment_report(record, number):
    """Self-contained printable report; no scripts or external assets."""
    from html import escape
    from datetime import datetime, timezone
    def esc(value):return escape(str(value),quote=True)
    labels={'PMID':'PubMed ID','hba1c':'Current HbA1c (%)','target':'Target HbA1c (%)','drugs':'Therapies','goals':'Clinical priorities','current':'Background therapy','history':'Safety and comorbidities','access':'Access concern','quote':'Supporting passage','weeks':'Trial duration (weeks)','economic_horizon':'Economic horizon','source_scope':'Source scope','check':'Verification check','decision':'Review decision','price_year':'Price year','URL':'Publication link','Title':'Publication title','Design':'Publication type','source':'Source','value':'Reported value'}
    def label(k):return labels.get(k,str(k).replace('_',' ').capitalize())
    def val(x):
        if x is None or x=='':return '<span class="muted">Not recorded</span>'
        if isinstance(x,bool):return 'Yes' if x else 'No'
        if isinstance(x,(float,int)):
            import math
            if not math.isfinite(x):return 'Not recorded'
            return esc(format(x,',.12g') if abs(x)<1000 else format(x,',.12g'))
        if isinstance(x,str):
            if re.fullmatch(r'https?://[^\s<>]+',x):return '<a href="'+esc(x)+'">'+esc(x)+'</a>'
            # Saved formulary briefs sometimes embed budget inputs as JSON.
            if x.lstrip().startswith(('{','[')):
                try:
                    obj=json.loads(x)
                    if isinstance(obj,(dict,list)):return render(obj)
                except (ValueError,TypeError):pass
            return esc(x).replace('\n','<br>')
        return esc(x)
    omit={'source_text','raw_extraction','Abstract','abstract'}
    def render(x):
        if isinstance(x,dict):
            return '<table class="kv"><tbody>'+''.join('<tr><th>'+esc(label(k))+'</th><td>'+render(v)+'</td></tr>' for k,v in x.items() if k not in omit)+'</tbody></table>' if x else '<p class="muted">No information recorded.</p>'
        if isinstance(x,(list,tuple)):
            if not x:return '<p class="muted">No information recorded.</p>'
            if all(isinstance(v,dict) for v in x):return ''.join('<div class="entry">'+render(v)+'</div>' for v in x)
            return '<ul>'+''.join('<li>'+render(v)+'</li>' for v in x)+'</ul>'
        return val(x)
    def section(title,body):return '<section><h2>'+esc(title)+'</h2>'+body+'</section>'
    data=record.get('data') or {};kind=record.get('type','Assessment');parts=[]
    def add(k,title=None):
        if k in data:parts.append(section(title or label(k),render(data[k])))
    if kind=='Clinical review':
        p=data.get('profile') or {};add('profile','Patient profile')
        blocked=any(x in p.get('history',[]) for x in ['Pregnancy','MTC/MEN2 history'])
        if blocked:parts.append('<aside><strong>Priority safety concern</strong><p>Treatment preference and initiation recommendations are deferred pending clinician review of pregnancy or potential contraindications.</p></aside>')
        if isinstance(p.get('hba1c'),(int,float)) and isinstance(p.get('target'),(int,float)):
            parts.append(section('Glycemic gap',esc(f"{p['hba1c']-p['target']:.1f} percentage points above stated goal" if p['hba1c']>=p['target'] else f"{p['target']-p['hba1c']:.1f} percentage points below stated goal")))
        sections=data.get('sections') or {};papers=data.get('papers') or {};coverage=data.get('coverage') or {}
        for domain in dict.fromkeys([*coverage,*sections]):
            s=sections.get(domain);body=''
            if not s:body='<p>Insufficient retrieved or passage-matched evidence for a comparative conclusion.</p>'
            else:
                for key,title in [('finding','Evidence finding'),('applicability','Patient applicability'),('recommendation','Pharmacist considerations'),('limitations','Evidence limitations')]:
                    if key=='recommendation' and blocked:continue
                    body+='<h3>'+title+'</h3><p>'+render(s.get(key))+'</p>'
                for ref in s.get('sources',[]):
                    pmid=str(ref.get('pmid',''));paper=papers.get(pmid,{})
                    body+='<div class="entry"><strong>'+esc(paper.get('Title','Publication'))+'</strong><p>'+render('https://pubmed.ncbi.nlm.nih.gov/'+pmid+'/') if pmid.isdigit() else '<div class="entry"><p>Publication identifier unavailable'
                    body+='</p><p>'+render(ref.get('quote'))+'</p></div>'
            parts.append(section(domain,body))
        add('evidence','Reviewed evidence');add('contrasts','Reported contrasts');add('errors','Retrieval or synthesis limitations');add('audit','Search audit')
        if papers:parts.append(section('Retrieved publications (not necessarily included evidence)',render(list(papers.values()))))
    else:
        if 'question' in data:add('question','Research question')
        if 'results' in data:
            results=data['results'];formatted={}
            for k,v in results.items():
                if isinstance(v,(int,float)) and ('cost' in k.lower() or 'expenditure' in k.lower() or k=='Change'):formatted[k]=f'${v:,.2f}'
                else:formatted[k]=v
            parts.append(section('Key results',render(formatted)))
        if 'inputs' in data:
            names=['Current treatment','Alternative treatment','Current supply cost (USD)','Alternative supply cost (USD)','Current supply days','Alternative supply days','Eligible patients','Switching proportion (%)','Years','Cost source and perspective']
            parts.append(section('Scenario inputs',render(dict(zip(names,data['inputs'])) if kind=='Budget scenario' and len(data['inputs'])==len(names) else data['inputs'])))
        if 'costs' in data:parts.append(section('Medication cost inputs',render(dict(zip(['Intervention supply cost (USD)','Comparator supply cost (USD)','Intervention supply days','Comparator supply days'],data['costs'])))))
        for k,title in [('basis','Cost perspective'),('source','Cost source'),('payer','Coverage context'),('coverage','Coverage documentation'),('cost','Economic documentation'),('brief','Decision brief'),('evidence','Reviewed evidence and source passages'),('audit','Search audit')]:add(k,title)
    limits={'Budget scenario':'Medication-only scenario; assumes constant prices, population, switching and full persistence. Excludes other medical costs.','Economic assessment':'Trial-duration medication-only analysis; not a full cost-effectiveness or cost-utility analysis.','Economic literature assessment':'Reported estimates only; do not pool different perspectives, currencies or horizons.','Clinical review':'AI-assisted abstract synthesis; passage matching does not verify clinical accuracy. Product labeling requires independent review.','Clinical comparison':'Study-level results are not individual response predictions.','Formulary brief':'Committee discussion support; not an approved coverage policy.'}
    parts.append(section('Interpretation and limitations','<p>'+esc(limits.get(kind,'Research assessment.'))+' Clinical judgment and source verification are required. This report reflects saved session data, not a new evidence search.</p>'))
    return '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>TheraValue — '+esc(kind)+'</title><style>body{font:15px/1.55 system-ui,Arial,sans-serif;color:#142b40;background:#eef3f5;margin:0}main{max-width:850px;margin:24px auto;background:white;padding:36px;box-sizing:border-box}header{border-bottom:3px solid #167d80;padding-bottom:20px}h1{font-size:28px;margin:8px 0}h2{font-size:19px;color:#155762;border-bottom:1px solid #d7e5e8;padding-bottom:6px}h3{font-size:15px;margin-bottom:4px}p{margin:7px 0 12px}section{margin:24px 0}table{border-collapse:collapse;width:100%;table-layout:fixed}th,td{border-bottom:1px solid #dce5e8;text-align:left;vertical-align:top;padding:8px;overflow-wrap:anywhere}th{width:32%;background:#f3f7f8;font-weight:600}td{width:68%}.entry{border:1px solid #dce5e8;border-radius:7px;padding:10px;margin:10px 0}.muted,small{color:#526579}a{color:#146e73;overflow-wrap:anywhere}aside{padding:14px;border-left:4px solid #a65a22;background:#faf4eb}ul{padding-left:20px}footer{border-top:1px solid #dce5e8;padding-top:12px} @media print{body{background:white}main{max-width:none;margin:0;padding:0}h2,h3{break-after:avoid}tr{break-inside:avoid}a{color:#142b40} @page{margin:15mm}} </style></head><body><main><header><strong style="color:#167d80;font-size:23px">TheraValue</strong><h1>'+esc(kind)+'</h1><small>Research assessment '+esc(number)+' · Exported '+esc(datetime.now(timezone.utc).strftime('%Y-%m-%d UTC'))+'</small></header>'+''.join(parts)+'<footer><small>Research decision support · For healthcare professional review · Print / Save as PDF from your browser.</small></footer></main></body></html>'

def workspace(key):return S.work.setdefault(key,dict(stage=0,papers=[],rows=[],audit=[],notes=[]))
def advance(w,n):w['stage']=n;st.rerun()
LOGO='<svg viewBox="0 0 90 90" width="{size}" height="{size}" role="img" aria-label="TheraValue logo"><path d="M9 62C9 28 34 8 62 12" fill="none" stroke="#18364A" stroke-width="4" stroke-linecap="round"/><path d="M67 13C87 25 88 48 73 65" fill="none" stroke="#167D80" stroke-width="5" stroke-linecap="round"/><rect x="15" y="54" width="12" height="18" rx="2" fill="#18364A"/><rect x="30" y="44" width="12" height="28" rx="2" fill="#348F94"/><rect x="45" y="32" width="12" height="40" rx="2" fill="#23878B"/><rect x="60" y="20" width="12" height="40" rx="2" fill="#167D80"/><g transform="rotate(42 66 67)"><rect x="55" y="45" width="22" height="43" rx="11" fill="#F7FAFA" stroke="#155762" stroke-width="3"/><path d="M55 66V56A11 11 0 0 1 77 56V66Z" fill="#155762"/></g></svg>'
st.markdown('<div class="brand">'+LOGO.format(size=42)+'<span>Thera<em>Value</em></span></div>',unsafe_allow_html=True)
with st.container(key='topnav'):
    nav=st.columns([1,1.6,1.25,1.35,1.35,1.2])
    for col,p in zip(nav,PAGES):col.button('Home' if p=='Overview' else p,on_click=go,args=(p,),type='primary' if S.page==p else 'secondary',use_container_width=True)
if S.page!='Overview':st.button('← Home',on_click=go,args=('Overview',))
def retrieve(w,key,default='',objective=0):
    st.subheader('Find relevant studies')
    st.caption(['Find clinical efficacy and safety evidence.','Find clinical and published economic evidence.','Model population expenditure.','Find clinical, economic and access evidence.'][objective])
    q=st.text_area('Research question or PMID',value=default,placeholder=EX[objective],key=key+'q')
    if st.button('Find studies',key=key+'search',type='primary',disabled=not q.strip()):
        w.update(papers=[],rows=[],audit=[],notes=[],question=q);w.pop('economic_result',None);w.pop('budget_result',None);w.pop('brief',None)
        try:
            with st.spinner('Planning and screening literature…'):
                hits,audit=retrieve_ranked(q,objective)
                w['audit']=audit
                w['papers']=hits
                if not hits:st.warning('No matching publications retrieved. Try a direct PMID or revise the query.')
                # Preliminary local screening avoids multiple AI calls before extraction.
        except Exception as e:st.error('Search failed: '+str(e)+' Try a direct PMID or retry.')
    if S.verified_library:
        reuse=st.multiselect('Reuse previously reviewed studies',list(S.verified_library),key=key+'reuse')
        if st.button('Review saved findings',key=key+'reusebutton',disabled=not reuse):
            w.update(rows=copy.deepcopy([r for pmid in reuse for r in S.verified_library[pmid]]),question='Reused reviewed studies: '+', '.join(reuse),audit=[],notes=[]);advance(w,1)
    papers=w['papers']
    if not papers:return
    st.caption('Rule-based screening is preliminary; confirm eligibility. Search is limited, not systematic.')
    with st.expander('Search audit'):st.dataframe(pd.DataFrame(w['audit']),hide_index=True)
    selected=[]
    for category in ['Direct','Indirect','Supporting','Uncertain','Unscreened','Excluded']:
        group=[p for p in papers if p['relevance']==category]
        if not group:continue
        with st.expander(f'{category} evidence · {len(group)}',expanded=category=='Direct'):
            for p in group:
                with st.container(border=True):
                    st.markdown(f"**[{p['Title']}]({p['URL']})**");st.caption(p['reason']);st.caption(p['Design'])
                    with st.expander('Abstract'):st.write(p['Abstract'])
                    a,b=st.columns(2)
                    decision=a.radio('Study screening',['Pending','Include','Exclude'],horizontal=True,key=key+'screen'+p['PMID']);p['screen_decision']=decision
                    p['review_reason']=st.text_input('Screening reason (optional)',key=key+'reason'+p['PMID'])
                    if decision=='Include':selected.append(p)
                    if b.button('Save article',key=key+'save'+p['PMID']):S.library[p['PMID']]=copy.deepcopy(p);st.toast('Article saved')
    if not any(p['relevance']=='Direct' for p in papers):st.info('No study automatically classified as direct. Review candidate publications and confirm eligibility.')
    if st.button('Extract selected evidence →',type='primary',key=key+'extract',disabled=not 0<len(selected)<=3):
        rows=[];notes=[]
        for p in selected:
            try:
                with st.spinner('Extracting PMID '+p['PMID']):
                    source=p['Abstract'];url=p['URL'];scope='Abstract'
                    is_econ=objective==1 or (objective==3 and p.get('evidence_domain')=='economic')
                    if is_econ:
                        try:
                            ft=full_text(p['PMID'])
                            if ft and ft[0]:
                                source=source+'\n'+ft[0][:35000];url=ft[1];scope='Abstract + accessible full text (up to 35,000 characters)'
                        except Exception:
                            st.warning('Full text unavailable; using abstract only.')
                    source=normalize_source(source)
                    rr,nn=(economic_extract if is_econ else numeric_extract)(KEY,p,source,url)
                    for r in rr:
                        # Source passage is selected by index; no generated quote recovery.
                        r.update(source_text=source,source_scope=scope,relevance=p['relevance'],publication_types=p['Design']);r['check']=evidence_check(r);r['decision']='Pending';r['raw_extraction']=copy.deepcopy({k:v for k,v in r.items() if k!='source_text'})
                    rows.extend(rr);notes.append({'PMID':p['PMID'],'limitations':nn})
            except Exception as e:st.error('Extraction failed for '+p['PMID']+': '+str(e))
        if rows:w.update(rows=rows,notes=notes);w.pop('clinical_summary',None);S.pop(key+'editor',None);advance(w,1)
        else:st.warning('No numerical results extracted.')
    st.caption('Select up to three studies per batch.')
def review(w,key):
    st.subheader('Verify extracted results');rows=w['rows']
    if not rows:st.info('Retrieve studies first.');return
    st.caption('Check source context, arm, dose and units. Automated checks are not scientific verification.')
    for note in w.get('notes',[]):
        if note.get('limitations'):
            with st.expander('Extraction completeness and limitations · '+str(note['PMID']),expanded=True):
                for item in note['limitations']:st.write(item)
    if any(n.get('limitations') for n in w.get('notes',[])):
        if st.button('Retry incomplete extraction',key=key+'retry_missing'):
            for note in w.get('notes',[]):
                if not note.get('limitations'):continue
                p=next((p for p in w.get('papers',[]) if p['PMID']==note['PMID']),None)
                if not p:continue
                try:
                    source=normalize_source(p['Abstract']);rr,nn=(economic_extract if key=='heor1' else retry_extract)(KEY,p,source,p['URL'])
                    fields=('arm','outcome','value','unit','measure','weeks','comparator')
                    def identity(r):return tuple(str(r.get(f)).lower().strip() for f in fields)
                    seen={identity(r) for r in rows if r['PMID']==p['PMID']}
                    for r in rr:
                        if identity(r) in seen:continue
                        r.update(source_text=source,source_scope='Abstract',relevance=p['relevance']);r['check']=evidence_check(r);r['decision']='Pending';r['raw_extraction']=copy.deepcopy({k:v for k,v in r.items() if k!='source_text'});rows.append(r);seen.add(identity(r))
                    note['limitations']=nn
                except Exception as e:st.error(str(e));st.stop()
            st.rerun()
    st.caption('Check that every requested outcome and treatment arm is represented; missing rows are not evidence of no effect.')
    cols=['arm','outcome','value','unit','measure','comparator','check','decision']+(['economic_horizon','trial_duration','perspective','price_year'] if key=='heor1' else ['weeks'])
    for pmid in dict.fromkeys(r['PMID'] for r in rows):
        indices=[i for i,r in enumerate(rows) if r['PMID']==pmid]
        with st.expander('Study '+pmid,expanded=True):
            st.markdown(f"[Original publication](https://pubmed.ncbi.nlm.nih.gov/{pmid}/)")
            st.dataframe(pd.DataFrame([rows[i] for i in indices]).reindex(columns=cols),hide_index=True)
            for i in indices:
                r=rows[i]
                with st.expander(f"{r['arm']} · {r['outcome']} · {r['value']} {r['unit']} · {r['measure']}"):
                    st.write(r.get('quote'));st.caption(str(r.get('check'))+' · Comparator: '+str(r.get('comparator'))); checked=st.checkbox('I checked the arm, dose, outcome, value, unit and comparator against this passage',key=key+'attest'+str(i))
                    if r.get('measure')=='between-arm difference' and r.get('design')!='direct randomized trial':
                        r['randomized_confirmed']=st.checkbox('I verified this is a published randomized head-to-head contrast',value=bool(r.get('randomized_confirmed')),key=key+'random'+str(i))
                    if r.get('comparator_inferred'):st.warning('Comparator proposed from comparison group; verify explicitly against source.')
                    st.write('Methods: '+str(r.get('methods_quote') or 'Not extracted'))
                    x,y,z=st.columns(3)
                    if x.button('Accept result',key=key+'accept'+str(i),disabled=not checked or r['check'] not in ['Number located','Arithmetic consistent','Manually documented'] or (r.get('measure')=='between-arm difference' and not r.get('comparator'))):r['decision']='Confirm';st.rerun()
                    if y.button('Reject result',key=key+'reject'+str(i)):r['decision']='Exclude';st.rerun()
                    if z.button('Needs correction',key=key+'correctflag'+str(i)):r['decision']='Needs correction';st.rerun()
            x,y=st.columns(2)
            if x.button('Accept individually reviewed results',key=key+'studyaccept'+pmid,disabled=not any(st.session_state.get(key+'attest'+str(i),False) and rows[i]['decision']=='Pending' for i in indices)):
                for i in indices:
                    r=rows[i]
                    if st.session_state.get(key+'attest'+str(i),False) and r['decision']=='Pending' and r['check'] in ['Number located','Arithmetic consistent'] and not r.get('comparator_inferred') and (r.get('measure')!='between-arm difference' or r.get('comparator')):r['decision']='Confirm'
                st.rerun()
            if y.button('Exclude entire study',key=key+'studyreject'+pmid):
                for i in indices:rows[i]['decision']='Exclude'
                st.rerun()
    idx=st.selectbox('Inspect or correct a result',range(len(rows)),format_func=lambda i:f"{i+1} · {rows[i]['arm']} · {rows[i]['outcome']}",key=key+'inspect');r=rows[idx]
    with st.container(border=True):
        st.write(r.get('quote') or 'No supporting passage');st.markdown(f"[Original publication]({r['source']})");st.caption(r['source_scope']+' · '+r['check'])
        with st.expander('Source text'):st.text(r['source_text'])
        with st.expander('Correct evidence / advanced methodology'):
            with st.form(key+f'correct{idx}'):
                val=st.number_input('Correct value',value=float(r['value']));unit=st.text_input('Unit',value=str(r.get('unit') or ''));arm=st.text_input('Treatment arm',value=str(r.get('arm') or ''));comparator=st.text_input('Explicit comparator (for between-arm differences)',value=str(r.get('comparator') or ''));group=st.text_input('Randomized comparison group',value=str(r.get('comparison_group') or 'unknown'));est=st.text_input('Reported estimand',value=str(r.get('estimand') or 'unknown'));quote=st.text_area('Supporting passage',value=r.get('quote') or '');ref=st.text_input('Source location / methods citation',value=r.get('manual_reference',''));attest=st.checkbox('I checked the original publication and confirm the corrected fields')
                if st.form_submit_button('Save correction'):
                    if not (quote.strip() and ref.strip() and attest):st.error('Document source and confirm review.')
                    else:r.update(value=val,unit=unit,arm=arm,comparator=comparator or None,comparison_group=group,estimand=est,quote=quote,manual_reference=ref,manual_verified=True,decision='Confirm',check='Manually documented');st.rerun()
    valid=[r for r in rows if r['decision']=='Confirm' and (r['check'] in ['Number located','Arithmetic consistent'] or r.get('manual_verified'))]
    st.metric('Confirmed usable results',len(valid));st.caption('Unresolved source checks require documented correction before use.')
    st.download_button('Export draft and review decisions',pd.DataFrame(rows).drop(columns=['source_text'],errors='ignore').to_csv(index=False),key+'.csv',key=key+'csv')
    a,b=st.columns(2)
    if a.button('← Search',key=key+'back'):advance(w,0)
    if b.button('Continue to assessment →',key=key+'next',type='primary',disabled=not valid):
        w['verified']=copy.deepcopy(valid)
        for r in valid:S.verified_library.setdefault(r['PMID'],[]);
        for pmid in {r['PMID'] for r in valid}:
            merged={tuple(str(r.get(f)) for f in ('arm','outcome','measure','comparator','weeks')):r for r in S.verified_library.get(pmid,[])}
            for r in valid:
                if r['PMID']==pmid:merged[tuple(str(r.get(f)) for f in ('arm','outcome','measure','comparator','weeks'))]=r
            S.verified_library[pmid]=copy.deepcopy(list(merged.values()))
        advance(w,2)
def clinical_results(w,key):
    rows=w.get('verified',[]);pairs=[(a,b) for a,b in itertools.combinations(rows,2) if comparison(a,b)]
    st.subheader('Evidence findings')
    if rows:st.dataframe(pd.DataFrame(rows).reindex(columns=['PMID','arm','outcome','value','unit','weeks','measure','comparator','ci_low','ci_high']),hide_index=True)
    groups={}
    for r in rows:
        if r.get('measure') not in ('change from baseline','between-arm difference','event rate'):continue
        k=tuple(str(r.get(x)) for x in ['PMID','outcome','unit','weeks','measure','population'])+(str(r.get('comparator')) if r.get('measure')=='between-arm difference' else '',)
        groups.setdefault(k,[]).append(r)
    for i,(k,rr) in enumerate(groups.items()):
        if len(rr)<2:continue
        if len({r['arm'] for r in rr})!=len(rr):continue
        df=pd.DataFrame(rr);title=f'{k[1]} · {k[4]} · {k[3]} weeks · PMID {k[0]}'
        if k[-1]:title+=' · vs '+k[-1]
        kwargs={}
        if all(isinstance(r.get('ci_low'),(int,float)) and isinstance(r.get('ci_high'),(int,float)) and r['ci_low']<=r['value']<=r['ci_high'] for r in rr):
            df['upper']=df.ci_high-df.value;df['lower']=df.value-df.ci_low;kwargs=dict(error_y='upper',error_y_minus='lower')
        st.plotly_chart(px.bar(df,x='arm',y='value',text_auto=True,title=title,labels={'value':k[2],'arm':'Treatment'},color='arm',color_discrete_sequence=['#24665F','#526B83','#8B9BA8','#B5C5C2'],**kwargs).update_layout(height=330,margin=dict(l=20,r=20,t=55,b=35),showlegend=False),key=key+'group'+str(i),use_container_width=True)
        st.markdown(f"[Study source]({rr[0]['source']})")
    st.caption('Study-level descriptive results only; no cross-trial pooling. Between-arm estimates are separate from baseline changes.')
    return rows,pairs
def economic_display(result,ca,cb,da,db,weeks,effect,key):
    a,b,c=st.columns(3);a.metric('Incremental medication cost',f"${result['Incremental cost']:,.0f}");b.metric('Additional HbA1c reduction',f'{effect:.2f} pp');ratio=result['Cost per additional pp'];c.metric('Cost / additional pp',f'${ratio:,.0f}' if ratio is not None else 'Not applicable')
    if effect>0 and result['Incremental cost']<0:st.success('Lower modeled medication cost and greater observed HbA1c reduction.')
    st.dataframe(pd.DataFrame([result]),hide_index=True)
    df=pd.DataFrame([{'Intervention price change (%)':x,'Incremental cost ($)':incremental(ca*(1+x/100),cb,da,db,weeks,effect)['Incremental cost']} for x in range(-30,31,5)])
    st.plotly_chart(px.line(df,x='Intervention price change (%)',y='Incremental cost ($)',markers=True,title='Sensitivity to intervention price',color_discrete_sequence=['#526B83']),key=key+'sensitivity',use_container_width=True)
    st.caption('One-way scenario sensitivity; comparator price and trial effect held constant.')

def economics(w,key,pairs):
    w.pop("economic_result",None)
    st.subheader('Medication cost per additional HbA1c reduction')
    pairs=[(a,b) for a,b in pairs if compatible(a,b) and a['outcome']=='HbA1c' and a['unit']=='pp' and a.get('estimand') not in ('unknown',None,'') and a.get('manual_reference') and b.get('manual_reference')]
    if not pairs:
        contrasts=[r for r in verified_contrasts(w.get('verified',[])) if r['outcome']=='HbA1c']
        if not contrasts:
            candidates=[r for r in w.get('verified',[]) if r.get('decision')=='Confirm' and r.get('measure')=='between-arm difference' and r.get('outcome')=='HbA1c' and r.get('comparator')]
            if candidates:
                candidate=st.selectbox('Previously verified contrast — confirm study design',candidates,format_func=lambda r:f"{r['arm']} vs {r['comparator']} · PMID {r['PMID']}")
                st.markdown(f"[Original publication]({candidate['source']})")
                if st.checkbox('I verified that this reported contrast comes from a randomized head-to-head trial',key=key+'designattest'+str(candidate['PMID'])+str(candidate['arm'])):
                    if st.button('Confirm study design',key=key+'designsave'):
                        candidate['randomized_confirmed']=True;st.rerun()
            else:st.info('No verified HbA1c contrast available. Open clinical comparison and verify a reported contrast.')
            return
        r=st.selectbox('Reported randomized contrast',contrasts,format_func=lambda r:r['arm']+' vs '+r['comparator'])
        st.write('Reported difference:',r['value'],'pp');st.markdown(f"[Study]({r['source']})")
        basis=st.selectbox('Cost perspective',['Payer net cost','Acquisition benchmark','Cash price','Patient out-of-pocket'])
        a,b=st.columns(2);ca=a.number_input(r['arm']+' supply cost ($)',min_value=0.,value=None);cb=b.number_input(r['comparator']+' supply cost ($)',min_value=0.,value=None);da=a.number_input('Intervention supply days',min_value=1,value=28);db=b.number_input('Comparator supply days',min_value=1,value=28)
        src=st.text_input('Cost source, date and USD year');ok=st.checkbox('I verified the reported randomized contrast, its analysis method and comparable cost inputs')
        if ca is not None and cb is not None and src and ok:
            result=incremental(ca,cb,da,db,r['weeks'],-r['value']);w["economic_result"]=dict(results=result,basis=basis,source=src,costs=[ca,cb,da,db],evidence=r if "r" in locals() else [a,b]);economic_display(result,ca,cb,da,db,r['weeks'],-r['value'],key);st.caption('Trial-duration medication-only scenario, not full cost-effectiveness or cost-utility analysis.')
            if st.button('Save economic assessment'):save('Economic assessment',dict(results=result,evidence=r,source=src,basis=basis,costs=[ca,cb,da,db]))
        return
    a,b=st.selectbox('Comparison',pairs,format_func=lambda p:p[0]['arm']+' vs '+p[1]['arm'],key=key+'pair');basis=st.selectbox('Cost basis',['Payer net cost','Acquisition benchmark','Cash price','Patient out-of-pocket'],key=key+'basis');ca=st.number_input('First treatment supply cost ($)',min_value=0.,value=None);cb=st.number_input('Second treatment supply cost ($)',min_value=0.,value=None);da=st.number_input('First supply days',min_value=1,value=28);db=st.number_input('Second supply days',min_value=1,value=28);src=st.text_input('Dose-specific cost sources, dates and USD year');ok=st.checkbox('Confirm comparable cost basis and documented inputs')
    if ca is not None and cb is not None and src and ok:
        if b['value']<a['value']:a,b=b,a;ca,cb=cb,ca;da,db=db,da
        result=incremental(ca,cb,da,db,a['weeks'],b['value']-a['value']);w["economic_result"]=dict(results=result,basis=basis,source=src,costs=[ca,cb,da,db],evidence=r if "r" in locals() else [a,b]);economic_display(result,ca,cb,da,db,a['weeks'],b['value']-a['value'],key);st.caption('Medication-only, constant price and full persistence; not a QALY-based analysis.')
        if st.button('Save economic assessment'):save('Economic assessment',dict(results=result,evidence=[a,b],source=src,basis=basis,costs=[ca,cb,da,db]))
def budget(w=None):
    if w is not None:w.pop("budget_result",None)
    st.header('Pharmacy budget impact');st.caption('Medication-only scenario; no literature search required.')
    a,b=st.columns(2);old=a.text_input('Current treatment');new=b.text_input('Alternative treatment');ca=a.number_input('Current supply cost ($)',min_value=0.,value=None);cb=b.number_input('Alternative supply cost ($)',min_value=0.,value=None);da=a.number_input('Current supply days',min_value=1,value=28);db=b.number_input('Alternative supply days',min_value=1,value=28);n=st.number_input('Eligible patients',min_value=1,value=None);u=st.slider('Switching proportion (%)',0,100,0);y=st.selectbox('Years',[1,2,3,5]);src=st.text_input('Cost sources, perspective, date and USD year')
    if None not in (ca,cb,n) and src and old and new:
        r=budget_model(n,ca,cb,da,db,u,y);
        if w is not None:w['budget_result']=dict(results=r,inputs=[old,new,ca,cb,da,db,n,u,y,src])
        a,b,c=st.columns(3);a.metric('Current expenditure',f"${r['Current expenditure']:,.0f}");b.metric('Scenario expenditure',f"${r['Scenario expenditure']:,.0f}");c.metric('Expenditure change',f"${r['Change']:,.0f}");st.plotly_chart(px.bar(x=['Current','Scenario'],y=[r['Current expenditure'],r['Scenario expenditure']],labels={'x':'Scenario','y':'USD'},color_discrete_sequence=['#24665F']).update_layout(height=320,margin=dict(l=20,r=20,t=30,b=30)),use_container_width=True);st.caption('Constant population, prices, switching proportion and full persistence; excludes other medical costs.')
        st.plotly_chart(px.line(pd.DataFrame([{'Switching (%)':x,'Expenditure change ($)':budget_model(n,ca,cb,da,db,x,y)['Change']} for x in range(0,101,5)]),x='Switching (%)',y='Expenditure change ($)',title='Sensitivity to treatment uptake').update_layout(height=320,margin=dict(l=20,r=20,t=50,b=30)),use_container_width=True)
        if st.button('Save budget scenario'):save('Budget scenario',dict(results=r,inputs=[old,new,ca,cb,da,db,n,u,y,src]))
def clinical_assessment(w,rows,pairs):
    p=w.get('profile',{});st.subheader('Patient-specific treatment considerations')
    if p.get('hba1c') is not None and p.get('target') is not None:st.metric('HbA1c above stated goal',f"{p['hba1c']-p['target']:.1f} pp")
    history=p.get('history',[]);st.write('Clinical priorities: '+', '.join(p.get('goals',[])))
    if 'MTC/MEN2 history' in history or 'Pregnancy' in history:st.warning('Potential major safety restriction. Do not select a preferred therapy before product-specific clinical review.')
    if history:st.write('Safety review: '+', '.join(history))
    st.write('Access: '+p.get('access','Unknown')+' — confirm actual plan coverage and patient cost.')
    st.markdown('[Product labeling](https://dailymed.nlm.nih.gov/dailymed/) · [ADA Standards of Care](https://professional.diabetes.org/standards-of-care)')
    contrasts=[r for r in verified_contrasts(rows) if r['outcome'].lower() in [g.lower() for g in p.get('goals',[])]]
    st.markdown('**Evidence-informed clinical interpretation**')
    for r in contrasts:
        st.write(f"{r['arm']} vs {r['comparator']}: reported {r['outcome']} difference {r['value']} {r['unit']} at {r['weeks']} weeks. This is a group-level result, not a predicted patient response.")
        st.markdown(f"[Publication]({r['source']})")
    if not contrasts:st.info('No verified published direct contrast for the selected priorities. Use Compare therapies to verify additional evidence if needed.')
    if p.get('current'):st.write('Current therapy: '+p['current']+' — review duplication, interactions and need for adjustment.')
    for flag, guidance in {'Insulin or sulfonylurea use':'Review hypoglycemia risk and whether background therapy requires adjustment.','CKD':'Review kidney function, product-specific renal guidance and dehydration risk.','ASCVD':'Review product-specific cardiovascular outcomes evidence and indications.','Pancreatitis history':'Review pancreatitis history and product-specific warnings before selection.','Severe GI disease':'Review gastrointestinal tolerability and product-specific restrictions.'}.items():
        if flag in history or (flag=='Insulin or sulfonylurea use' and re.search(r'insulin|glipizide|glimepiride|glyburide|sulfonylurea',p.get('current',''),re.I)):st.warning(guidance)
    if 'CKD' in history and set(p.get('drugs',[])).intersection({'semaglutide','tirzepatide'}):
        st.write('For injectable semaglutide and tirzepatide, renal impairment alone generally does not require dose adjustment. Confirm formulation-specific labeling; monitor renal function if significant GI symptoms cause volume depletion.')
        st.markdown('[Ozempic labeling](https://dailymed.nlm.nih.gov/dailymed/search.cfm?query=Ozempic) · [Mounjaro labeling](https://dailymed.nlm.nih.gov/dailymed/search.cfm?query=Mounjaro)')
    if p.get('access')=='High patient cost':st.write('Before initiation, obtain actual copay and coverage for each candidate; assess whether ongoing treatment is affordable. Do not assume cash price equals patient cost.')
    st.caption('Clinical review prompts are not patient-specific predictions or prescribing instructions.')
    st.write('Treatment selection requires review of individual contraindications, comorbidities, tolerability, coverage and preferences. No overall preferred therapy is established by these results alone.')
    if st.button('Save clinical assessment'):save('Clinical review',dict(profile=p,evidence=rows,contrasts=contrasts))

def published_results(w,key):
    rows=w.get('verified',[])
    st.subheader('Published economic evaluation findings')
    st.dataframe(pd.DataFrame(rows).reindex(columns=['PMID','arm','comparator','outcome','value','unit','perspective','price_year','economic_horizon','trial_duration','measure','country','cost_basis','model_type']),hide_index=True)
    for (pmid,outcome,unit,measure),g in pd.DataFrame(rows).groupby(['PMID','outcome','unit','measure'],dropna=False):
        if len(g)>1 and g['arm'].is_unique and all(g[c].nunique(dropna=False)==1 for c in ['economic_horizon','perspective','comparator','country','price_year','currency','cost_basis','model_type','population'] if c in g):
            st.plotly_chart(px.bar(g,x='arm',y='value',title=f'{outcome} · PMID {pmid} (reported estimates; horizon may be unknown)',labels={'value':unit}),use_container_width=True)
    st.caption('Reported study estimates only. Do not pool different perspectives, currencies, price years or model horizons. Missing context remains unknown.')
    if st.button('Save economic literature assessment'):save('Economic literature assessment',dict(evidence=rows,audit=w.get('audit')))
    a,b=st.columns(2)
    if a.button('Review economic evidence',key=key+'econback'):advance(w,1)
    if b.button('New economic search',key=key+'econnew'):advance(w,0)

def workflow(w,key,objective=0,default=''):
    st.caption(['01 / Find evidence','02 / Verify findings','03 / Assess results'][w['stage']])
    if w['stage']==0:retrieve(w,key,default,objective)
    elif w['stage']==1:review(w,key)
    else:st.info('Open the selected assessment to view its results.')
if S.page=='Overview':
    st.markdown('<div class="mission"><div class="mission-brand">'+LOGO.format(size=88)+'<span>Thera<em>Value</em></span></div><div class="mission-copy"><div class="eyebrow">OUR MISSION</div><p>To translate clinical evidence into actionable economic and formulary insights for informed, value-based therapy decisions.</p></div><svg class="mission-wave" viewBox="0 0 1200 80" preserveAspectRatio="none"><path d="M0 60Q200 0 430 40T850 35T1200 0V80H0Z" fill="#C9E5E8"/><path d="M0 72Q220 28 460 62T900 45T1200 15V80H0Z" fill="#EAF5F5"/></svg></div>',unsafe_allow_html=True)
    st.markdown('<div class="section-intro"><div class="eyebrow">GLP-1 THERAPIES · TYPE 2 DIABETES</div><h1>Clinical Evidence &amp; Health Economics</h1><div class="rule"></div><p>A research-informed platform to compare therapies, evaluate value and support formulary decision-making.</p></div>',unsafe_allow_html=True)
    descriptions=['Compare clinical efficacy, safety and tolerability.','Explore published economics and incremental medication value.','Model uptake, expenditure and price sensitivity.','Integrate clinical evidence, affordability and plan criteria.']
    colors=['#155762','#504364','#204D70','#315D48']; backgrounds=['#D7EBE9','#E5DFF0','#DCEAF5','#DFEBE2']
    paths=['<path d="M12 3v18M4 7h16M3 21h18M5 7l-4 8h8L5 7zm14 0-4 8h8l-4-8z"/>','<ellipse cx="12" cy="5" rx="8" ry="3"/><path d="M4 5v5c0 4 16 4 16 0V5M4 10v5c0 4 16 4 16 0v-5M4 15v4c0 4 16 4 16 0v-4"/>','<circle cx="12" cy="7" r="3"/><path d="M5 21v-3a7 7 0 0 1 14 0v3M4 5a3 3 0 0 0 0 6m16-6a3 3 0 0 1 0 6M2 19v-3m20 3v-3"/>','<rect x="4" y="3" width="15" height="18" rx="2"/><path d="M8 7h7M8 11h7M8 15h3m3 2 3 3 5-6"/>']
    labels=['Open comparison','Open economic analysis','Open budget impact','Open formulary review']
    for col,i in zip(st.columns(4),range(4)):
        with col:
            with st.container(key='feature'+str(i)):
                st.markdown(f'<div class="feature-icon" style="background:{backgrounds[i]}"><svg viewBox="0 0 24 24" fill="none" stroke="{colors[i]}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">{paths[i]}</svg></div>',unsafe_allow_html=True)
                st.subheader(OBJ[i]);st.markdown(f'<p class="feature-desc">{descriptions[i]}</p>',unsafe_allow_html=True);st.button(labels[i]+' →',key='home'+str(i),on_click=launch,args=(i,),use_container_width=True)
    with st.container(border=True):
        st.subheader('Patient-specific clinical review');st.caption('Explore clinical priorities, safety considerations and affordability for a de-identified case.');st.button('Open clinical review →',on_click=go,args=('Clinical Review',),type='primary')
elif S.page==PAGES[1]:
    i=S.objective
    cols=st.columns(4)
    for j,col in enumerate(cols):col.button(OBJ[j],key='mode'+str(j),on_click=select_mode,args=(j,),type='primary' if i==j else 'secondary',use_container_width=True)
    st.title(OBJ[i]);st.caption(['Clinical evidence intelligence','HEOR · Economic evidence and scenario analysis','Population expenditure modeling','Formulary & access decision support'][i])
    w=workspace('heor'+str(i));key='heor'+str(i)
    if i==2:budget(w)
    elif i==1:
        st.subheader('Choose an economic task')
        mode=st.radio('Analysis type',['Trial-based medication value','Published economic evaluations'],key='econ_mode',horizontal=True)
        if mode=='Published economic evaluations':
            if w['stage']<2:workflow(w,key,1)
            else:published_results(w,key)
        else:
            st.caption('Reuse verified clinical evidence. No repeated literature search is required.')
            available=[r for rr in S.verified_library.values() for r in rr]
            if available:economics({'verified':available},key,[(a,b) for a,b in itertools.combinations(available,2) if comparison(a,b)])
            else:st.info('First verify a randomized HbA1c contrast in Compare therapies.')
            st.button('Open clinical evidence comparison',on_click=select_mode,args=(0,))
    elif i==3 and w['stage']==0:
        st.subheader('Build a formulary assessment')
        chosen=st.multiselect('Therapies to assess',DRUGS,default=['tirzepatide','semaglutide'],key='formdrugs')
        if st.button('Use verified evidence',disabled=not chosen):
            w['verified']=relevant_rows([r for rr in S.verified_library.values() for r in rr],chosen);w['formdrugs']=chosen;advance(w,2)
        with st.expander('Find additional evidence'):retrieve(w,key,objective=3)
    elif w['stage']<2:workflow(w,key,i)
    else:
        rows=w.get('verified',[]);pairs=[(a,b) for a,b in itertools.combinations(rows,2) if comparison(a,b)]
        if i==0:
            clinical_results(w,key)
            if st.button('Save clinical comparison'):save('Clinical comparison',dict(evidence=rows,question=w.get('question'),audit=w.get('audit')))
        elif i==1:
            published_results(w,key)
        else:
            st.subheader('Formulary decision brief')
            chosen=w.get('formdrugs') or drugs_in(w.get('question',''))
            if chosen:rows=relevant_rows([r for rr in S.verified_library.values() for r in rr],chosen)
            payer=st.selectbox('Coverage context',['Commercial','Medicare','Medicaid','Health system','Other / unknown'])
            access=st.text_area('Verified coverage criteria, patient cost, source and date',placeholder='Enter plan-specific information; unknown is acceptable.')
            saved_budget=[r for r in S.reports if r['type']=='Budget scenario' and set(drugs_in(' '.join(r['data']['inputs'][:2])))==set(chosen)]
            saved_cost=''
            if saved_budget and st.checkbox('Include latest saved budget scenario'):
                scenario=saved_budget[-1]['data'];saved_cost=json.dumps(scenario,default=str)
                st.caption('Saved scenario inputs and assumptions will be reproduced, not treated as published evidence.')
            cost=st.text_area('Documented economic evidence or cost inputs',placeholder='Enter source, perspective and date, or leave blank.')
            cost='\n'.join(x for x in (cost,saved_cost) if x)
            st.caption('Only verified findings and documented inputs are used. No automatic coverage claims.')
            with st.expander('Reviewed evidence'):st.dataframe(pd.DataFrame(rows).reindex(columns=['PMID','arm','outcome','value','unit','measure','comparator']),hide_index=True)
            if st.button('Generate decision brief',type='primary'):
                try:
                    payload=[{k:v for k,v in r.items() if k not in ('source_text','raw_extraction')} for r in rows]
                    w['brief']=brief_from_verified(rows,payer,access,cost)
                    contrasts=verified_contrasts(rows)
                    w['brief']['Comparative interpretation']='; '.join(f"{r['arm']} vs {r['comparator']}: {r['value']} {r['unit']} {r['outcome']} at {r['weeks']} weeks (PMID {r['PMID']})" for r in contrasts) or 'No confirmed randomized contrasts; comparative benefit remains uncertain.'
                    w['brief']['Budget implications']=f"Matched saved scenario: expenditure change ${scenario['results']['Change']:,.0f}; hypothetical or documented assumptions as entered, not a published estimate." if saved_cost else 'No matching budget scenario selected; run Budget Impact for these exact therapies and save it.'
                    w['brief']['Formulary positioning']='Defer a preferred-status decision until comparative safety, plan-specific net costs and coverage are reviewed. Consider nonpreferred or parity access as options for committee discussion, not established recommendations.'
                    w['brief']['Utilization management options']='For committee review: confirm labeled indication and eligibility; assess contraindications and continuity of therapy. Any step requirement needs clinical justification, exceptions and plan approval; no actual coverage policy inferred.'
                    w['brief']['Evidence gaps']='Check comparative safety, applicable US economic evidence, actual net prices, budget scenario and plan coverage; foreign economic estimates are not directly transferable.' 
                    w['brief_inputs']=[payer,access,cost]
                except Exception as e:st.error(str(e))
            if w.get('brief') and w.get('brief_inputs')==[payer,access,cost]:
                for label,value in w['brief'].items():
                    with st.container(border=True):st.markdown('**'+label.replace('_',' ').title()+'**');st.write(value)
                if st.button('Save formulary brief'):save('Formulary brief',dict(brief=w['brief'],evidence=rows,payer=payer,coverage=access,cost=cost))
        a,b=st.columns(2)
        if a.button('← Review evidence',key=key+'backresults'):advance(w,1)
        if b.button('New search',key=key+'new'):advance(w,0)
elif S.page=='Clinical Review':
    st.title('Clinical medication review');st.caption('Research decision support for healthcare professionals. Clinical judgment required. Do not enter identifiable patient information.')
    w=workspace('clinical')
    with st.expander('Patient profile',expanded=w['stage']==0):
        a,b=st.columns(2);drugs=a.multiselect('Therapies under consideration',DRUGS,max_selections=3);goals=b.multiselect('Clinical priorities',['HbA1c','Weight','Cardiovascular outcomes','Kidney outcomes','Tolerability','Hypoglycemia']);h=a.number_input('Current HbA1c (%)',min_value=3.,max_value=20.,value=None);target=b.number_input('HbA1c goal (%)',min_value=3.,max_value=15.,value=None);current=a.text_input('Current glucose-lowering therapy (no identifiers)');history=st.multiselect('Safety and comorbidity considerations',['MTC/MEN2 history','Pregnancy','Pancreatitis history','Severe GI disease','Insulin or sulfonylurea use','CKD','ASCVD','Unknown','None reported']);access=st.selectbox('Access concern',['Unknown','Coverage restrictions','High patient cost','Administration preference','None reported'])
        profile=dict(drugs=drugs,goals=goals,hba1c=h,target=target,current=current,history=history,access=access)
        if st.button('Start focused clinical review',disabled=not drugs or not goals,type='primary'):
            w.clear();w.update(stage=0,papers=[],rows=[],audit=[],notes=[],profile=profile);st.rerun()
    if w.get('profile'):
        st.caption('Assessment profile: '+', '.join(w['profile']['drugs'])+' · '+', '.join(w['profile']['goals']))
        if profile!=w['profile']:st.warning('Profile changed. Start a new focused review to apply changes.')
        if profile==w['profile']:
            from clinical_review import render
            render(st,w,profile,KEY,save)
    else:st.info('Select at least one therapy and a clinical priority to begin.')
elif S.page=='Evidence Library':
    st.title('Evidence library');st.caption('Only articles you explicitly save appear here. Session storage.')
    for pmid,p in list(S.library.items()):
        with st.container(border=True):st.markdown(f"**[{p['Title']}]({p['URL']})**");st.caption(p['reason']);
        if st.button('Remove',key='remove'+pmid):del S.library[pmid];st.rerun()
    if S.library:st.download_button('Export library',pd.DataFrame(S.library.values()).to_csv(index=False),'library.csv')
    else:st.info('Save articles from search results to build your library.')
elif S.page=='My Assessments':
    st.title('My assessments');st.caption('Session only. Export before closing the app.')
    for i,r in enumerate(S.reports):
        with st.expander(f"{i+1} · {r['type']}"):
            data=copy.deepcopy(r)
            filename='TheraValue_'+re.sub(r'[^A-Za-z0-9]+','_',r['type']).strip('_')+'_'+str(i+1)
            st.download_button('Download readable report',assessment_report(data,i+1).encode('utf-8'),filename+'.html',mime='text/html',key='reporthtml'+str(i))
            st.caption('Open the downloaded report in your browser. Use Print → Save as PDF to create a PDF copy.')
            st.download_button('Download raw research data (JSON)',json.dumps(data,indent=2,default=str),filename+'.json',mime='application/json',key='reportjson'+str(i))
    if not S.reports:st.info('No saved assessments.')
else:
    st.title('Research methodology');st.caption('Research prototype · preliminary validation');st.graphviz_chart('digraph { rankdir=LR; bgcolor="transparent"; edge [color="#526B83"]; node [shape=box style="rounded,filled" fillcolor="#FFFFFF" fontcolor="#243249" color="#24665F"]; Retrieval -> Screening -> Extraction -> Verification -> Analysis; }');st.caption('Human verification is required before analysis. Limited searches and accessible text; no automated insurance coverage, full cost-utility analysis, persistent storage or prescribing recommendations.')
