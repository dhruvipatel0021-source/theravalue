import time, requests, xml.etree.ElementTree as ET, math
def get(url, **kwargs):
    for i in range(3):
        try:
            r=requests.get(url, **kwargs)
            if r.status_code not in (429,500,502,503,504): return r
        except requests.RequestException:
            if i==2: raise
        time.sleep(1.5*(i+1))
    return r

BASE='https://eutils.ncbi.nlm.nih.gov/entrez/eutils/'
def search_pubmed(query,limit=30):
    r=get(BASE+'esearch.fcgi',params={'db':'pubmed','term':query,'retmode':'json','retmax':limit,'sort':'relevance','tool':'theravalue' },timeout=30);r.raise_for_status(); ids=r.json()['esearchresult']['idlist']
    if not ids:return []
    time.sleep(.4)
    r=get(BASE+'efetch.fcgi',params={'db':'pubmed','id':','.join(ids),'retmode':'xml'},timeout=30);r.raise_for_status();out=[]
    for a in ET.fromstring(r.content).findall('.//PubmedArticle'):
        pmid=a.findtext('.//PMID'); title=a.find('.//ArticleTitle'); types=[t.text for t in a.findall('.//PublicationType')]; abstract='\n'.join(''.join(t.itertext()) for t in a.findall('.//Abstract/AbstractText'))
        out.append(dict(PMID=pmid,Title=''.join(title.itertext()) if title is not None else '',Abstract=abstract,Design='; '.join(types),URL=f'https://pubmed.ncbi.nlm.nih.gov/{pmid}/'))
    return out

def full_text(pmid):
    r=requests.get('https://www.ebi.ac.uk/europepmc/webservices/rest/search',params={'query':f'EXT_ID:{pmid} AND SRC:MED','format':'json','resultType':'core'},timeout=25);r.raise_for_status(); records=r.json()['resultList']['result']; pmc=next((x.get('pmcid') for x in records if x.get('pmcid')),None)
    if not pmc:return None
    r=requests.get(f'https://www.ebi.ac.uk/europepmc/webservices/rest/{pmc}/fullTextXML',timeout=30)
    if r.status_code==404:return None
    r.raise_for_status(); root=ET.fromstring(r.content); body=root.find('.//body'); return ('\n'.join(' '.join(' '.join(x.itertext()).split()) for x in body.findall('.//p')+body.findall('.//table-wrap')) if body is not None else '',f'https://europepmc.org/articles/{pmc}')

def incremental(a,b,days_a,days_b,weeks,effect):
    if not all(math.isfinite(x) for x in (a,b,days_a,days_b,weeks,effect)) or min(a,b)<0 or min(days_a,days_b,weeks)<=0:raise ValueError('Invalid inputs')
    ca=a*weeks*7/days_a;cb=b*weeks*7/days_b;delta=ca-cb
    return {'Intervention cost':ca,'Comparator cost':cb,'Incremental cost':delta,'Additional HbA1c reduction (pp)':effect,'Cost per additional pp':delta/effect if effect>0 and delta>=0 else None}

def compatible(a,b):
    fields=['PMID','outcome','unit','measure','weeks','population','estimand']
    return all(a.get(k) not in (None,'','unknown') and a.get(k)==b.get(k) for k in fields) and a.get('arm')!=b.get('arm') and a.get('measure')=='change from baseline' and a.get('design')==b.get('design')=='direct randomized trial'


def passage_status(quote,source):
    import re, unicodedata
    def norm(x):return ' '.join(unicodedata.normalize('NFKC',x).split())
    if not isinstance(quote,str) or not quote.strip() or not source:return 'Source not located'
    q=norm(quote);src=norm(source)
    if q in src:return 'Exact source match'
    pieces=[x.strip() for x in re.split(r'\.{3,}|…',q) if x.strip()]
    if len(pieces)>1 and sum(map(len,pieces))>=25:
        pos=0
        for piece in pieces:
            idx=src.find(piece,pos)
            if idx<0:return 'Source not located'
            pos=idx+len(piece)
        return 'Partial source match'
    return 'Source not located'

def evidence_check(r):
    import re
    q=r.get('quote') or ''; source=r.get('source_text') or ''
    status=passage_status(q,source)
    if status!='Exact source match':return status
    nums=[float(x.replace('−','-')) for x in re.findall(r'[-−+]?\d+(?:\.\d+)?',q)]
    v=r['value']
    if r.get('value_origin')=='calculated':
        a,b=r.get('baseline'),r.get('followup')
        if isinstance(a,(int,float)) and isinstance(b,(int,float)) and a in nums and b in nums and abs(b-a-v)<1e-7:return 'Arithmetic consistent'
        return 'Calculation needs review'
    return 'Number located' if v in nums else 'Number needs review'

def comparison(a,b):
    fields=['PMID','outcome','unit','measure','weeks','population','comparison_group']
    return all(a.get(k) not in (None,'','unknown') and a.get(k)==b.get(k) for k in fields) and a.get('arm')!=b.get('arm') and a.get('design')==b.get('design')=='direct randomized trial'

def budget_model(n,a,b,da,db,uptake,years):
    if min(n,da,db,years)<=0 or min(a,b)<0 or not 0<=uptake<=100:raise ValueError('Invalid scenario')
    old=n*a/da*365*years; delta=n*uptake/100*(b/db-a/da)*365*years
    return {'Current expenditure':old,'Scenario expenditure':old+delta,'Change':delta,'Switching patients':n*uptake/100}

ALIASES={'tirzepatide':['tirzepatide','mounjaro','zepbound'],'semaglutide':['semaglutide','ozempic','rybelsus','wegovy'],'liraglutide':['liraglutide','victoza','saxenda'],'dulaglutide':['dulaglutide','trulicity'],'exenatide':['exenatide','byetta','bydureon'],'lixisenatide':['lixisenatide','adlyxin']}
def drugs_in(text):
    import re
    return [d for d,aliases in ALIASES.items() if any(re.search(r'\b'+a+r'\b',text.lower()) for a in aliases)]
def build_query(q):
    import re
    if re.fullmatch(r'\d+(?:\[PMID\])?',q.strip(),re.I):return q.split('[')[0].strip()+'[PMID]'
    if '[' in q:return q
    drugs=drugs_in(q)
    if not drugs:raise ValueError('Name at least one GLP-1 therapy or enter a PubMed query.')
    return ' AND '.join(['('+' OR '.join(a+'[tiab]' for a in ALIASES[d])+')' for d in drugs]+['("Diabetes Mellitus, Type 2"[MeSH Terms] OR "type 2 diabetes"[tiab] OR T2DM[tiab])'])
def screen(p,q):
    text=p['Title']+' '+p['Abstract']; t=text.lower(); design=p['Design'].lower(); drugs=drugs_in(q)
    if '[pmid]' in q.lower() or q.strip().isdigit():return 'Uncertain','Requested publication; confirm eligibility.'
    if not any(x in t for x in ['type 2 diabetes','type 2 diabetic','t2dm','type ii diabetes']):return 'Uncertain','Type 2 diabetes population not established in retrieved text.'
    if not all(d in drugs_in(text) for d in drugs):return 'Supporting','Not all requested therapies identified.'
    if any(x in t for x in ['network meta-analysis','systematic review','meta-analysis']) or 'review' in design:return 'Supporting','Evidence synthesis; may include indirect comparisons.'
    if 'randomized controlled trial' in design or 'randomised controlled trial' in design or ('random' in t and 'trial' in t):return 'Uncertain','Potential head-to-head trial; confirm randomized arms and population.'
    return 'Supporting','Other potentially relevant evidence; confirm design and outcomes.'
def recover_passage(row,source):
    import re,unicodedata
    def norm(s):return unicodedata.normalize('NFKC',s).replace('−','-').replace('–','-')
    v=row['value']; quote=row.get('quote') or ''
    if passage_status(quote,source)=='Exact source match':return quote
    # Candidate passages are not automatically verified. Require numerical match and rank by arm/outcome terms.
    chunks=re.split(r'(?<=[.!?])\s+|\n+',source)
    tokens=set(re.findall(r'[a-z]{4,}',(row.get('arm') or '').lower()+' '+(row.get('outcome') or '').lower()))
    candidates=[]
    for c in chunks:
        nums=[float(x) for x in re.findall(r'[-+]?\d+(?:\.\d+)?',norm(c))]
        if v in nums:
            score=sum(t in c.lower() for t in tokens)
            if score:candidates.append((score,c))
    return max(candidates,key=lambda x:x[0])[1] if candidates else quote

def direct_contrast(r):
    return r.get('design')=='direct randomized trial' and r.get('measure')=='between-arm difference' and bool(r.get('comparator')) and bool(r.get('arm')) and r.get('weeks') and r.get('outcome') in ('HbA1c','weight') and r.get('unit') in ('pp','kg')

# Normalize typography, not scientific meaning.
def normalize_source(s):
    import re, unicodedata
    s=unicodedata.normalize('NFKC',str(s)).replace('−','-').replace('–','-')
    return re.sub(r'(?<=\d)[·∙](?=\d)', '.', s)

def screen(p,q):
    import re
    t=normalize_source(p['Title']+' '+p['Abstract']).lower(); title=p['Title'].lower(); drugs=drugs_in(q)
    if not drugs:return 'Uncertain','Confirm eligibility for requested publication.'
    if not all(d in drugs_in(t) for d in drugs):return 'Supporting','Not all requested therapies identified.'
    if not re.search(r'type[ -]?(?:2|ii) diabet|\bt2dm\b',t):return 'Uncertain','Population not established.'
    if re.search(r'meta.analysis|systematic review',title):return 'Supporting','Evidence synthesis; inspect direct and indirect estimates.'
    randomized='randomized controlled trial' in p['Design'].lower() or bool(re.search(r'randomi[sz]',t))
    if len(drugs)>=2 and randomized and all(d in drugs_in(title) for d in drugs) and re.search(r'\bversus\b|\bvs\.?\b|\bcompar',title):
        return 'Direct','Candidate randomized head-to-head study; confirm requested outcomes and arms.'
    return 'Uncertain','Confirm study design, treatment arms and requested outcomes.'

def evidence_check(r):
    import re
    q=r.get('quote') or ''; src=r.get('source_text') or ''
    if passage_status(q,src)!='Exact source match':return 'Source not located'
    q=normalize_source(q).lower(); arm=normalize_source(r.get('arm') or '').lower()
    drugs=drugs_in(arm)
    if not drugs or not all(d in drugs_in(q) for d in drugs):return 'Arm needs review'
    doses=re.findall(r'\b\d+(?:\.\d+)?\s*mg\b',arm)
    if any(not re.search(r'(?<![\d.])'+re.escape(d.replace(' ', '').removesuffix('mg'))+r'\s*mg\b',q) for d in doses):return 'Dose needs review'
    outcome=str(r.get('outcome') or '').lower()
    patterns={'hba1c':r'hba\s*1c|glycat\w* h[ae]emoglobin|glycated hemoglobin','weight':r'weight','nausea':r'nausea','vomiting':r'vomit','diarrhea':r'diarrh','discontinuation':r'discontinu','gastrointestinal adverse events':r'gastrointestinal'}
    if not re.search(patterns.get(outcome,re.escape(outcome) if outcome else r'(?!)'),q):return 'Outcome needs review'
    nums=[float(x) for x in re.findall(r'[-+]?\d+(?:\.\d+)?',q)]
    v=r['value']; signed=v in nums or (v<0 and -v in nums and bool(re.search(r'reduc|decreas|loss|lower',q)))
    if not signed:return 'Number needs review'
    if r.get('measure')=='between-arm difference' and (not r.get('comparator') or not all(d in drugs_in(q) for d in drugs_in(r['comparator']))):return 'Comparator needs review'
    return 'Number located' # candidate only; individual human semantic review required


def canonical_outcome(outcome, unit):
    name=str(outcome or '').lower().replace('_',' ').strip()
    if name in ('hba1c','hba1c change','change in hba1c','glycated hemoglobin change'):
        return 'HbA1c', 'pp' if str(unit).lower() in ('pp','percentage point','percentage points','percent','%') else unit
    if name in ('weight','body weight','body weight change','weight change','change in body weight'):
        return 'weight',unit
    return outcome,unit

def verified_contrasts(rows):
    return [r for r in rows if r.get('decision')=='Confirm' and direct_contrast(r) and r.get('weeks') and isinstance(r.get('value'),(int,float)) and ((r['outcome']=='HbA1c' and r['unit']=='pp') or (r['outcome']=='weight' and r['unit']=='kg'))]

def brief_from_verified(rows, payer, access, cost):
    result={k:[] for k in ('Clinical value','Safety','Published economics')}
    for r in rows:
        if r.get('decision')!='Confirm':continue
        o=str(r.get('outcome','')); low=o.lower()
        category='Published economics' if any(x in low for x in ('cost','icer','qaly','budget')) else 'Safety' if any(x in low for x in ('adverse','nausea','vomit','diarr','death','hypogly','discontinu')) else 'Clinical value'
        comparator=' vs '+str(r['comparator']) if r.get('comparator') else ''
        result[category].append(f"{r['arm']}{comparator}: {o}, {r['value']} {r['unit']} ({r['measure']}; {r.get('weeks') or 'unknown'} weeks; PMID {r['PMID']}).")
    return {**{k:'\n\n'.join(v) if v else 'No verified findings in this assessment.' for k,v in result.items()},'Access':payer+': '+(access or 'Plan-specific coverage and patient costs not verified.'),'Documented cost inputs':cost or 'No cost inputs supplied.','Decision considerations':'Review efficacy, tolerability, actual coverage and comparable cost inputs before determining formulary position. No automatic step-therapy or prior-authorization criteria are proposed.','Evidence gaps':'This assessment is limited to reviewed findings; absence of evidence here does not establish absence in the literature.'}

# Task-specific retrieval and conservative preliminary screening.
ECON_TERMS='("Cost-Benefit Analysis"[MeSH Terms] OR "Economics, Pharmaceutical"[MeSH Terms] OR cost-effectiveness[tiab] OR cost-effective[tiab] OR cost-utility[tiab] OR cost-benefit[tiab] OR pharmacoeconomic*[tiab] OR QALY*[tiab] OR ICER[tiab] OR "budget impact"[tiab] OR "cost per"[tiab] OR "cost to target"[tiab] OR "cost-to-target"[tiab] OR "economic evaluation"[tiab] OR "economic analysis"[tiab] OR "pharmacy cost"[tiab])'
T2D='("Diabetes Mellitus, Type 2"[MeSH Terms] OR "type 2 diabetes"[tiab] OR "type II diabetes"[tiab] OR T2DM[tiab] OR T2D[tiab])'

def search_plan(q, objective=0):
    import re
    q=q.strip()
    if re.fullmatch(r'\d+(?:\[PMID\])?',q,re.I):return [q.split('[')[0]+'[PMID]']
    if '[' in q or re.search(r'\b(?:AND|OR|NOT)\b',q):
        return ['('+q+') AND '+ECON_TERMS] if objective==1 else [q]
    drugs=drugs_in(q)
    if not drugs:raise ValueError('Name a GLP-1 therapy or enter a PubMed query or PMID.')
    base=' AND '.join('('+' OR '.join(a+'[tiab]' for a in ALIASES[d])+')' for d in drugs)
    # T2D is the platform scope; explicit obesity-only requests are not silently converted.
    if re.search(r'without diabetes|non.?diabetic|obesity only',q,re.I):raise ValueError('This platform is scoped to type 2 diabetes; use an explicit PubMed query for other populations.')
    base+=' AND '+T2D
    if objective==1:return [base+' AND '+ECON_TERMS]
    trial=base+' AND (randomized controlled trial[pt] OR random*[tiab])'
    if objective==3:return [trial,base+' AND '+ECON_TERMS,base]
    return [trial,base]

def task_screen(p,q,objective=0):
    import re
    title=p['Title'].lower(); t=(title+' '+p['Abstract'].lower()); design=p['Design'].lower(); drugs=drugs_in(q)
    if re.fullmatch(r'\d+(?:\[PMID\])?',q.strip(),re.I):return 'Uncertain','Requested PMID; confirm eligibility.',100
    if 'editorial' in design or 'comment' in design:return 'Excluded','Editorial or commentary.',0
    if re.search(r'without (?:type 2 )?diabetes|non.?diabetic',title) and not re.search(r'with and without',title):return 'Excluded','Title indicates population without diabetes.',0
    if drugs and not all(d in drugs_in(t) for d in drugs):return 'Excluded','Not all requested therapies identified in title or abstract.',5
    pop=bool(re.search(r'type[ -]?(?:2|ii) diabet|\bt2dm\b|\bt2d\b',t))
    econ=r'cost.effectiv|cost.utility|cost.benefit|pharmacoeconomic|\bqaly|\bicer\b|budget impact|cost per|cost.to.target|economic (?:evaluation|analysis)|pharmacy cost'
    if objective==1:
        if not re.search(econ,t):return 'Excluded','No targeted economic analysis identified.',10
        if not pop:return 'Uncertain','Economic evidence; T2D population not confirmed.',35
        if 'review' in design or re.search(r'systematic review|meta.analysis',title):return 'Supporting','Economic evidence synthesis; inspect included studies.',60
        return 'Direct','Candidate comparative economic evaluation; confirm population, perspective and methods.',90+10*bool(re.search(econ,title))
    if not pop:return 'Uncertain','T2D population not established.',25
    cat,reason=screen(p,q)
    return cat,reason,{'Direct':100,'Supporting':60,'Uncertain':45}.get(cat,10)

def retrieve_ranked(q,objective=0):
    audit=[]; unique={}
    for query in search_plan(q,objective):
        hits=search_pubmed(query,80 if objective==1 else 40)
        audit.append({'query':query,'retrieved':len(hits)})
        for p in hits:unique[p['PMID']]=p
    for p in unique.values():
        cat,reason,score=task_screen(p,q,objective);p.update(relevance=cat,reason=reason,rank_score=score)
    return sorted(unique.values(),key=lambda p:p['rank_score'],reverse=True),audit

# Conservative title-first classification: publication tags alone do not establish design.
def task_screen(p,q,objective=0):
    import re
    title=normalize_source(p['Title']).lower(); abstract=normalize_source(p['Abstract']).lower(); t=title+' '+abstract; design=p['Design'].lower(); drugs=drugs_in(q)
    if re.fullmatch(r'\d+(?:\[PMID\])?',q.strip(),re.I):return 'Uncertain','Requested PMID; verify eligibility.',100
    if 'editorial' in design or 'comment' in design:return 'Excluded','Editorial or commentary.',0
    pop=r'type[ -]?(?:2|ii) diabet|\bt2dm?\b'
    if re.search(r'without (?:type 2 )?diabetes|non.?diabetic|type 1 diabetes',title) and not re.search(r'with and without',title):return 'Excluded','Different population.',0
    if re.search(r'obesity|overweight|weight.loss',title) and not re.search(pop,title):return 'Uncertain','Obesity-focused population; confirm T2D subgroup before inclusion.',15
    if drugs and not all(d in drugs_in(t) for d in drugs):return 'Excluded','Requested therapies not all identified.',0
    if not re.search(pop,t):return 'Uncertain','T2D population not confirmed.',15
    econ=r'cost.effectiv|cost.utility|cost.benefit|pharmacoeconomic|\bqaly|\bicer\b|budget impact|cost per|cost.to.target|economic (?:evaluation|analysis)|pharmacy cost'
    review='review' in design or bool(re.search(r'meta.analysis|systematic review',title))
    if objective==1:
        if not re.search(econ,title):return 'Supporting' if re.search(econ,abstract) else 'Excluded','Economic objective not established in title; inspect methods.',30 if re.search(econ,abstract) else 0
        if review:return 'Supporting','Economic synthesis, not a primary model.',50
        if drugs and not all(d in drugs_in(title) for d in drugs):return 'Uncertain','Confirm both therapies are modeled comparators.',45
        return 'Direct','Candidate comparative economic evaluation; confirm model and population.',100
    if re.search(r'indirect|network meta',title):return 'Indirect','Indirect comparison; do not treat as head-to-head.',80
    if review:return 'Supporting','Evidence synthesis; inspect eligible comparisons.',40
    if re.search(r'post.hoc|secondary analysis|exploratory|subgroup',title):return 'Supporting','Secondary analysis; avoid double counting parent trial.',45
    if 'observational' in design or re.search(r'real.world|retrospective|cohort',title):return 'Supporting','Observational evidence; not randomized.',50
    if 'randomized controlled trial' in design and len(drugs)>=2 and all(d in drugs_in(title) for d in drugs) and re.search(r'versus|\bvs\b|compar',title):return 'Direct','Candidate head-to-head randomized trial; confirm arms and outcomes.',100
    return 'Uncertain','Confirm design, population and requested outcomes.',25

# Economic source context is distinct from clinical trial timing.
def economic_check(r):
    import re
    q=normalize_source(r.get('quote') or '')
    if passage_status(q,r.get('source_text') or '')!='Exact source match':return 'Source not located'
    nums=[float(x.replace(',','')) for x in re.findall(r'[-+]?\d[\d,]*(?:\.\d+)?',q)]
    if r['value'] not in nums:return 'Number needs review'
    return 'Number located'

_original_evidence_check=evidence_check
def evidence_check(r):
    return economic_check(r) if r.get('evidence_type')=='economic' else _original_evidence_check(r)


# Require explicit human confirmation of randomized design when AI metadata is ambiguous.
def verified_contrasts(rows):
    out=[]
    for r in rows:
        if r.get('decision')!='Confirm' or r.get('measure')!='between-arm difference' or not r.get('arm') or not r.get('comparator'):continue
        if r.get('design')!='direct randomized trial' and not r.get('randomized_confirmed'):continue
        if not isinstance(r.get('weeks'),(int,float)) or r['weeks']<=0 or not isinstance(r.get('value'),(int,float)) or not math.isfinite(r['value']):continue
        if (r.get('outcome'),r.get('unit')) in [('HbA1c','pp'),('weight','kg')]:out.append(r)
    return out

def economic_check(r):
    import re
    q=normalize_source(r.get('quote') or '')
    if passage_status(q,r.get('source_text') or '')!='Exact source match':return 'Source not located'
    nums=[float(x.replace(',','')) for x in re.findall(r'[-+]?\d+(?:,\d{3})*(?:\.\d+)?',q)]
    return 'Number located' if r['value'] in nums else 'Number needs review'

def relevant_rows(rows, drugs):
    return [r for r in rows if r.get('decision')=='Confirm' and set(drugs_in(str(r.get('arm'))+' '+str(r.get('comparator')))).issubset(set(drugs)) and set(drugs_in(str(r.get('arm'))+' '+str(r.get('comparator'))))]


_previous_task_screen=task_screen
def task_screen(p,q,objective=0):
    if objective==3:
        econ=_previous_task_screen(p,q,1)
        if econ[0]=='Direct':
            p['evidence_domain']='economic'
            return econ
    p['evidence_domain']='economic' if objective==1 else 'clinical'
    return _previous_task_screen(p,q,objective)
