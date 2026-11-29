import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.io as pio
pio.templates.default = "plotly_dark"
pio.templates["plotly_dark"].layout.paper_bgcolor = "#151F30"
pio.templates["plotly_dark"].layout.plot_bgcolor = "#151F30"
pio.templates["plotly_dark"].layout.font.color = "#E8EDF5"
import json,re,itertools,copy
from engine import search_pubmed,full_text,evidence_check,comparison,compatible,incremental,budget_model,build_query,screen,recover_passage,direct_contrast,normalize_source,canonical_outcome,verified_contrasts,brief_from_verified
from ai import ask,numeric_extract,retry_extract
st.set_page_config(page_title='TheraValue',layout='wide')
st.markdown("""<style>
.stApp{background:#0B1220;color:#E8EDF5}
[data-testid="stHeader"]{background:#0B1220}
.block-container{max-width:1240px;padding:4.5rem 2rem 2.5rem!important}
h1,h2,h3{color:#E8EDF5;letter-spacing:-.035em;overflow-wrap:anywhere}
h1{font-size:2.25rem!important} h2{font-size:1.5rem!important} h3{font-size:1.12rem!important}
.hero{background:linear-gradient(120deg,#17283D,#142D35);border:1px solid #30475A;padding:30px 32px;border-radius:18px;margin:12px 0 18px;position:relative}
.hero h1{color:#F3F7FC;font-size:2.8rem!important;margin:0;padding:0;line-height:1.2}.hero p{color:#B7C8D9;margin:10px 0 0;line-height:1.5}.hero .kicker{color:#79D5C7;font-size:.75rem;letter-spacing:.15em;font-weight:600;margin-bottom:12px}
.eyebrow{font-size:12px;letter-spacing:.13em;font-weight:700;color:#79D5C7;margin:6px 0 8px}
[data-testid="stVerticalBlockBorderWrapper"]{border-radius:14px;background:#151F30;border-color:#304052}
[data-testid="stMetric"]{background:#151F30;border:1px solid #304052;padding:14px 16px;border-radius:12px}
.stButton button,.stDownloadButton button{border-radius:9px;font-weight:600;min-height:44px;height:auto;white-space:normal;line-height:1.35;padding:.55rem .7rem}
.stButton button[kind="primary"]{background:#54C6B5;color:#0B1220;border-color:#54C6B5}.stButton button[kind="primary"] p{color:#0B1220}
[data-testid="stExpander"]{background:#151F30;border-radius:10px}
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p{color:#B0BED0}
[data-testid="stSidebar"]{background:#151F30}
.stPlotlyChart{border:1px solid #304052;border-radius:12px}
a{color:#79D5C7!important} div[data-testid="stVerticalBlock"]{gap:.9rem}
[data-testid="stHorizontalBlock"]{align-items:stretch}
@media(max-width:700px){.block-container{padding:4.5rem 1rem 2rem!important}.hero{padding:22px}.hero h1{font-size:2.1rem!important}}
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
def workspace(key):return S.work.setdefault(key,dict(stage=0,papers=[],rows=[],audit=[],notes=[]))
def advance(w,n):w['stage']=n;st.rerun()
nav=st.columns([3,2,2,2,2,2]);nav[0].button('TheraValue',on_click=go,args=('Overview',),use_container_width=True)
for col,p in zip(nav[1:],PAGES[1:]):col.button(p,on_click=go,args=(p,),type='primary' if S.page==p else 'secondary',use_container_width=True)
if S.page!='Overview':st.button('← Home',on_click=go,args=('Overview',))
def retrieve(w,key,default='',objective=0):
    st.subheader('Find relevant studies')
    st.caption(['Find clinical efficacy and safety evidence.','Find clinical and published economic evidence.','Model population expenditure.','Find clinical, economic and access evidence.'][objective])
    q=st.text_area('Research question or PMID',value=default,placeholder=EX[objective],key=key+'q')
    if st.button('Find studies',key=key+'search',type='primary',disabled=not q.strip()):
        w.update(papers=[],rows=[],audit=[],notes=[],question=q);w.pop('economic_result',None);w.pop('budget_result',None);w.pop('brief',None)
        try:
            with st.spinner('Planning and screening literature…'):
                terms=build_query(q)
                hits=search_pubmed(terms,20);
                if '[PMID]' not in terms:
                    rq='('+terms+') AND (randomized controlled trial[pt] OR random*[tiab])'; trialhits=search_pubmed(rq,20);w['audit'].append({'query':rq,'retrieved':len(trialhits)});hits=list({p['PMID']:p for p in trialhits+hits}.values())
                w['audit'].append({'query':terms,'retrieved':len(hits)})
                if objective in (1,3) and '[PMID]' not in terms:
                    try:
                        eq='('+terms+') AND (economic[tiab] OR cost[tiab] OR budget[tiab])'; extra=search_pubmed(eq,10);w['audit'].append({'query':eq,'retrieved':len(extra)});hits=list({p['PMID']:p for p in hits+extra}.values())
                    except Exception:w['audit'].append({'economic search':'failed'})
                for p in hits:
                    category,reason=screen(p,q);p.update(relevance=category,reason=reason)
                w['papers']=hits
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
        with st.expander(f'{category} evidence · {len(group)}',expanded=category in ('Direct','Uncertain')):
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
                    source=normalize_source(source)
                    rr,nn=numeric_extract(KEY,p,source,url)
                    for r in rr:
                        # Source passage is selected by index; no generated quote recovery.
                        r.update(source_text=source,source_scope=scope,relevance=p['relevance']);r['check']=evidence_check(r);r['decision']='Pending';r['raw_extraction']=copy.deepcopy({k:v for k,v in r.items() if k!='source_text'})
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
                    source=normalize_source(p['Abstract']);rr,nn=retry_extract(KEY,p,source,p['URL'])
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
    cols=['arm','outcome','value','unit','weeks','measure','comparator','check','decision']
    for pmid in dict.fromkeys(r['PMID'] for r in rows):
        indices=[i for i,r in enumerate(rows) if r['PMID']==pmid]
        with st.expander('Study '+pmid,expanded=True):
            st.markdown(f"[Original publication](https://pubmed.ncbi.nlm.nih.gov/{pmid}/)")
            st.dataframe(pd.DataFrame([rows[i] for i in indices]).reindex(columns=cols),hide_index=True)
            for i in indices:
                r=rows[i]
                with st.expander(f"{r['arm']} · {r['outcome']} · {r['value']} {r['unit']} · {r['measure']}"):
                    st.write(r.get('quote'));st.caption(str(r.get('check'))+' · Comparator: '+str(r.get('comparator'))); checked=st.checkbox('I checked the arm, dose, outcome, value, unit and comparator against this passage',key=key+'attest'+str(i))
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
        st.plotly_chart(px.bar(df,x='arm',y='value',text_auto=True,title=title,labels={'value':k[2],'arm':'Treatment'},color='arm',color_discrete_sequence=['#54C6B5','#91A9CF','#B7A0E3','#E0B77C'],**kwargs).update_layout(height=330,margin=dict(l=20,r=20,t=55,b=35),showlegend=False),key=key+'group'+str(i),use_container_width=True)
        st.markdown(f"[Study source]({rr[0]['source']})")
    st.caption('Study-level descriptive results only; no cross-trial pooling. Between-arm estimates are separate from baseline changes.')
    return rows,pairs
def economic_display(result,ca,cb,da,db,weeks,effect,key):
    a,b,c=st.columns(3);a.metric('Incremental medication cost',f"${result['Incremental cost']:,.0f}");b.metric('Additional HbA1c reduction',f'{effect:.2f} pp');ratio=result['Cost per additional pp'];c.metric('Cost / additional pp',f'${ratio:,.0f}' if ratio is not None else 'Not applicable')
    if effect>0 and result['Incremental cost']<0:st.success('Lower modeled medication cost and greater observed HbA1c reduction.')
    st.dataframe(pd.DataFrame([result]),hide_index=True)
    df=pd.DataFrame([{'Intervention price change (%)':x,'Incremental cost ($)':incremental(ca*(1+x/100),cb,da,db,weeks,effect)['Incremental cost']} for x in range(-30,31,5)])
    st.plotly_chart(px.line(df,x='Intervention price change (%)',y='Incremental cost ($)',markers=True,title='Sensitivity to intervention price',color_discrete_sequence=['#91A9CF']),key=key+'sensitivity',use_container_width=True)
    st.caption('One-way scenario sensitivity; comparator price and trial effect held constant.')

def economics(w,key,pairs):
    w.pop("economic_result",None)
    published=[r for r in w.get("verified",[]) if any(x in str(r.get("outcome")).lower() for x in ("cost","icer","qaly","budget"))]
    st.subheader("Published economic evidence")
    if published:st.dataframe(pd.DataFrame(published).reindex(columns=["PMID","arm","outcome","value","unit","perspective","price_year"]),hide_index=True)
    else:st.caption("No verified published economic estimates in this assessment.")
    st.subheader('Medication cost per additional HbA1c reduction')
    pairs=[(a,b) for a,b in pairs if compatible(a,b) and a['outcome']=='HbA1c' and a['unit']=='pp' and a.get('estimand') not in ('unknown',None,'') and a.get('manual_reference') and b.get('manual_reference')]
    if not pairs:
        contrasts=[r for r in verified_contrasts(w.get('verified',[])) if r['outcome']=='HbA1c']
        if not contrasts:st.info('Select a verified randomized HbA1c contrast or document a matched pair in Verify.');return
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
        a,b,c=st.columns(3);a.metric('Current expenditure',f"${r['Current expenditure']:,.0f}");b.metric('Scenario expenditure',f"${r['Scenario expenditure']:,.0f}");c.metric('Expenditure change',f"${r['Change']:,.0f}");st.plotly_chart(px.bar(x=['Current','Scenario'],y=[r['Current expenditure'],r['Scenario expenditure']],labels={'x':'Scenario','y':'USD'},color_discrete_sequence=['#54C6B5']).update_layout(height=320,margin=dict(l=20,r=20,t=30,b=30)),use_container_width=True);st.caption('Constant population, prices, switching proportion and full persistence; excludes other medical costs.')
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
    if not contrasts:st.info('No verified published direct contrast for the selected priorities. The descriptive arm results above remain available; do not interpret them as adjusted treatment effects.')
    if p.get('current'):st.write('Current therapy: '+p['current']+' — review duplication, interactions and need for adjustment.')
    for flag, guidance in {'Insulin or sulfonylurea use':'Review hypoglycemia risk and whether background therapy requires adjustment.','CKD':'Review kidney function, product-specific renal guidance and dehydration risk.','ASCVD':'Review product-specific cardiovascular outcomes evidence and indications.','Pancreatitis history':'Review pancreatitis history and product-specific warnings before selection.','Severe GI disease':'Review gastrointestinal tolerability and product-specific restrictions.'}.items():
        if flag in history:st.warning(guidance)
    st.caption('Clinical review prompts are not patient-specific predictions or prescribing instructions.')
    st.write('Treatment selection requires review of individual contraindications, comorbidities, tolerability, coverage and preferences. No overall preferred therapy is established by these results alone.')
    if st.button('Save clinical assessment'):save('Clinical review',dict(profile=p,evidence=rows,contrasts=contrasts))

def workflow(w,key,objective=0,default=''):
    st.caption(['01 / Find evidence','02 / Verify findings','03 / Assess results'][w['stage']])
    if w['stage']==0:retrieve(w,key,default,objective)
    elif w['stage']==1:review(w,key)
    else:
        rows,pairs=clinical_results(w,key)
        if key=='clinical':
            clinical_assessment(w,rows,pairs)
        elif objective==1:economics(w,key,pairs)
        elif objective==3:
            st.subheader('Formulary decision brief')
            economic=[r for r in rows if any(x in str(r.get('outcome')).lower() for x in ['cost','icer','qaly','budget'])]
            st.write('Published economic findings')
            if economic:st.dataframe(pd.DataFrame(economic).reindex(columns=['PMID','arm','outcome','value','unit','perspective','price_year']),hide_index=True)
            else:st.info('No verified economic findings. A preferred formulary position cannot be established from clinical evidence alone.')
            a=st.text_area('Documented coverage criteria and source (optional)');e=st.text_area('Additional documented cost evidence (optional)')
            c=''
            if st.button('Generate formulary brief'):
                try:
                    payload=[{k:v for k,v in r.items() if k not in ('source_text','raw_extraction')} for r in rows]
                    w['brief']=ask(KEY,'Return JSON with clinical_efficacy, safety, economic_value, access, conditional_position, uncertainty. Cite PMID for every evidence claim. Use only supplied verified findings and documented inputs. Missing evidence is unknown. No unconditional preference; do not invent prices or coverage.',json.dumps(dict(evidence=payload,coverage=a,cost=e)))
                except Exception as ex:st.error(str(ex))
            for label,value in w.get('brief',{}).items():st.markdown('**'+label.replace('_',' ').title()+'**');st.write(value)
            c=st.text_area('Reviewer conclusion (optional)')
            if st.button('Save formulary assessment'):save('Formulary assessment',dict(evidence=rows,economics=e,access=a,conclusion=c))
        elif st.button('Save evidence assessment'):save('Clinical evidence assessment',dict(evidence=rows,comparison_count=len(pairs)))
        if st.button('← Review evidence'):advance(w,1)
        if st.button('Start another search'):advance(w,0)
if S.page=='Overview':
    st.markdown('<div class="hero"><div class="kicker">GLP-1 THERAPIES · TYPE 2 DIABETES</div><h1>TheraValue</h1><p>Clinical Evidence &amp; Health Economics</p></div>',unsafe_allow_html=True)
    st.markdown('<div class="eyebrow">ANALYSIS WORKSPACE</div>',unsafe_allow_html=True)
    descriptions=['Compare trial efficacy, safety and tolerability.','Explore published economics and incremental medication value.','Model uptake, expenditure and price sensitivity.','Integrate clinical evidence, affordability and plan criteria.']
    colors=['#54C6B5','#91A9CF','#91A9CF','#54C6B5']
    for j in (0,2):
        for col,i in zip(st.columns(2),range(j,j+2)):
            with col:
                with st.container(border=True):
                    st.markdown(f'<div style="height:3px;background:{colors[i]};border-radius:8px;margin-bottom:12px"></div>',unsafe_allow_html=True);st.subheader(OBJ[i]);st.caption(descriptions[i]);st.button('Open '+OBJ[i].lower()+' →',key='home'+str(i),on_click=launch,args=(i,),use_container_width=True)
    with st.container(border=True):
        st.subheader('Patient-specific clinical review');st.caption('Explore clinical priorities, safety considerations and affordability for a de-identified case.');st.button('Open clinical review →',on_click=go,args=('Clinical Review',),type='primary')
elif S.page==PAGES[1]:
    i=S.objective
    cols=st.columns(4)
    for j,col in enumerate(cols):col.button(OBJ[j],key='mode'+str(j),on_click=select_mode,args=(j,),type='primary' if i==j else 'secondary',use_container_width=True)
    st.title(OBJ[i]);st.caption(['Clinical evidence intelligence','HEOR · Economic evidence and scenario analysis','Population expenditure modeling','Formulary & access decision support'][i])
    w=workspace('heor'+str(i));key='heor'+str(i)
    if i==2:budget(w)
    elif w['stage']<2:workflow(w,key,i)
    else:
        rows=w.get('verified',[]);pairs=[(a,b) for a,b in itertools.combinations(rows,2) if comparison(a,b)]
        if i==0:
            clinical_results(w,key)
            if st.button('Save clinical comparison'):save('Clinical comparison',dict(evidence=rows,question=w.get('question'),audit=w.get('audit')))
        elif i==1:economics(w,key,pairs)
        else:
            st.subheader('Formulary decision brief')
            payer=st.selectbox('Coverage context',['Commercial','Medicare','Medicaid','Health system','Other / unknown'])
            access=st.text_area('Verified coverage criteria, patient cost, source and date',placeholder='Enter plan-specific information; unknown is acceptable.')
            saved_budget=[r for r in S.reports if r['type']=='Budget scenario']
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
        if st.button('Start focused clinical review',disabled=len(drugs)<2 or not goals,type='primary'):
            w.clear();w.update(stage=0,papers=[],rows=[],audit=[],notes=[],profile=profile);S['clinicalq']='Compare '+' and '.join(drugs)+' in adults with type 2 diabetes for '+', '.join(goals);st.rerun()
    if w.get('profile'):
        st.caption('Assessment profile: '+', '.join(w['profile']['drugs'])+' · '+', '.join(w['profile']['goals']))
        if profile!=w['profile']:st.warning('Profile changed. Start a new focused review to apply changes.')
        workflow(w,'clinical',default=S.get('clinicalq',''))
    else:st.info('Select at least two therapies and a clinical priority to begin.')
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
            data=copy.deepcopy(r);st.download_button('Export assessment',json.dumps(data,indent=2,default=str),f'assessment_{i+1}.json',key='report'+str(i));st.write('Saved research record; export includes source and review information.')
    if not S.reports:st.info('No saved assessments.')
else:
    st.title('Research methodology');st.caption('Research prototype · preliminary validation');st.graphviz_chart('digraph { rankdir=LR; bgcolor="transparent"; edge [color="#91A9CF"]; node [shape=box style="rounded,filled" fillcolor="#151F30" fontcolor="#E8EDF5" color="#54C6B5"]; Retrieval -> Screening -> Extraction -> Verification -> Analysis; }');st.caption('Human verification is required before analysis. Limited searches and accessible text; no automated insurance coverage, full cost-utility analysis, persistent storage or prescribing recommendations.')
