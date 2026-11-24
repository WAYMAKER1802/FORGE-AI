"""Allowlisted read-only tools. No arbitrary paths, URLs, or eval()."""
import ast, csv, math, operator, re
from datetime import date
from pathlib import Path
import requests
from pydantic import Field
from ..schemas import Schema

class CSVArgs(Schema):
    document: str
    column: str
    value: str
class CalcArgs(Schema):
    expression: str = Field(max_length=200)
class WeatherArgs(Schema):
    latitude: float = Field(ge=-90,le=90)
    longitude: float = Field(ge=-180,le=180)
class DateArgs(Schema): pass

REGISTRY={
 'csv_lookup':(CSVArgs,'Find rows in an indexed CSV by exact column and case-insensitive value.','Use for explicit catalogue/table/CSV lookup; not for prose policies.'),
 'calculator':(CalcArgs,'Evaluate bounded numeric arithmetic.','Use for explicit calculations, costs, totals or quantities; not for ordinary policy Q&A.'),
 'http_api':(WeatherArgs,'Current weather at explicit coordinates from Open-Meteo.','Use only when live weather/forecast is explicitly requested; never for unrelated HTTP.'),
 'current_date':(DateArgs,'Return the current local calendar date of the runtime.','Use for explicitly date-relative or today/current-date tasks; not for static policies.')}

def registry_info():
    return [dict(name=n,description=d,use_when=u,parameters=s.model_json_schema()) for n,(s,d,u) in REGISTRY.items()]

# Conservative capability evidence, not a list of domain-specific keywords.
# Match intent in the brief, with structural corpus checks for table access.
PATTERNS={
 'csv_lookup':r"\b(?:look\s*up|find|retrieve|search|filter|match|identify|list|check|compare|which|what|answer|provide|show|return|display|tell|give|see)\b[^.;!?]{0,100}\b(?:rows?|records?|entries|items?|products?|parts?|part numbers?|skus?|catalog(?:ue)?|tables?|spreadsheets?|csv|prices?|unit costs?|rates?|model numbers?|models?|inventory|serial numbers?|codes?|identifiers?)\b|\b(?:csv|catalog(?:ue)?|table|spreadsheet)\s+(?:lookup|search|queries|questions|data)\b|\b(?:prices?|rates?|details?|specifications?)\s+(?:for|by|of)\s+(?:each|a|an|given|specific|selected)\b",
 'calculator':r"\b(?:calculat\w*|arithmetic|multiply|divide|sum|compute|conversion|convert|add up|work out|how much[^.;!?]{0,70}(?:cost|pay|spend|charge)|total(?:s|ling)? (?:costs?|prices?|amounts?|charges?|bills?|order values?|for|of)|order totals?|price totals?|totals\b|combined (?:cost|price|amount)|extended price|discounted (?:cost|price)|price after|cost after|final (?:bill|price|cost)|estimate (?:the )?(?:bill|cost|price)|cost of (?:buying|ordering)|budget estimates?|pricing math|quantity-based pricing|amount payable|what[^.;!?]{0,40}owe|apply[^.;!?]{0,50}(?:discounts?|markups?|tax(?:es)?|percentages?)|(?:hours|quantities|units)[^.;!?]{0,60}(?:rates?|unit prices?))\b|\b(?:prices?|costs?|amounts?)\b[^.;!?]{0,65}\b(?:quantities|quantity|units|discounts?|taxes|percentages)\b",
 'http_api':r"\b(?:live|current|real.time|today.s|up.to.date)\s+(?:local\s+)?weather|\bopen.meteo\b|\b(?:fetch|check|get|provide|report)\b[^.;!?]{0,35}\b(?:weather|weather conditions)\b",
 'current_date':r"\b(?:current date|today.s date|date today|what day is it|days (?:until|since|remaining)|as of (?:today|now)|date.relative|current day|how long (?:until|since)|from today)\b"}
_NEG=r"\b(?:no|not|never|without|exclude|refuse|avoid|prohibit|forbid|mustn.t|don.t|doesn.t|cannot|can.t|shouldn.t|rather than|instead of)\b"
_POST_NEG=r"\b(?:not (?:needed|required|allowed|permitted|supported)|unnecessary|(?:out of|outside) scope|prohibited|forbidden|excluded|disabled)\b"

def _csv_intent_pattern(corpus):
    # The CSV loader exposes each field name in a row segment. Use these real
    # corpus-specific fields to authorize unseen vocabularies (e.g. membership
    # status, pressure class, or room assignment), not just catalogue jargon.
    labels=set(); seen=set()
    for seg in getattr(corpus,'segments',()):
        if not seg.document.lower().endswith('.csv') or seg.document in seen:continue
        seen.add(seg.document)
        for field in seg.text.split(' | '):
            label=field.split(':',1)[0].strip()
            parts=re.findall(r'[^\W_]+',label,re.UNICODE)
            if parts and len(''.join(parts))>=3:
                labels.add(r'[\s_-]+'.join(re.escape(x) for x in parts))
        if len(labels)>=100:break
    if not labels:return PATTERNS['csv_lookup']
    action=r'\b(?:look up|find|retrieve|search|filter|match|identify|list|check|compare|which|what|answer|provide|show|return|display|tell|give|see)\b'
    fields=r'\b(?:'+'|'.join(sorted(labels))+r')\b'
    return PATTERNS['csv_lookup']+'|'+action+r'[^.;!?]{0,100}'+fields

def capability_quotes(name, brief, corpus):
    if name not in PATTERNS:return []
    if name=='csv_lookup' and not any(d.name.lower().endswith('.csv') for d in corpus.documents):return []
    # Split only at sentence boundaries, semicolons and contrast markers. Keep
    # coordinated negative lists together ("no weather or current date").
    clauses=re.split(r'(?<=[.!?;])\s+|[;\n]+|\b(?:but|however|whereas)\b',brief,flags=re.I)
    positive=[]; denied=False
    pattern=_csv_intent_pattern(corpus) if name=='csv_lookup' else PATTERNS[name]
    for clause in clauses:
        for m in re.finditer(pattern,clause,re.I):
            before=clause[:m.start()]; after=clause[m.end():]
            if re.search(_NEG+r'[^.;!?]*$',before,re.I) or re.search(_NEG,m.group(),re.I) or re.search(r'^[^.;!?]{0,40}'+_POST_NEG,after,re.I):
                denied=True
            else:positive.append(m.group().strip())
        # Explicit denial by tool name or broad capability term overrides a
        # positive request elsewhere; prefer omission in a contradictory brief.
        denial_terms={ 'csv_lookup':r'csv(?:[ _-]lookup)?|table lookup|spreadsheet(?: lookup)?', 'calculator':r'calculator|calculations?|arithmetic|math|computations?|totals?', 'http_api':r'http[ _-]api|weather|forecasts?|external apis?|external services?|network access|internet access', 'current_date':r'current[ _-]date|today.s date|date tool|live dates?' }[name]
        if re.search(_NEG+r'[^.;!?]{0,100}\b(?:'+denial_terms+r')\b',clause,re.I) or re.search(r'\b(?:'+denial_terms+r')\b[^.;!?]{0,30}'+_POST_NEG,clause,re.I):denied=True
    # A blanket tool ban is also authoritative.
    if re.search(r'\b(?:no|without|never use|do not use|don.t use)\s+(?:any\s+)?tools?\b',brief,re.I):denied=True
    if name=='http_api' and re.search(r'\b(?:no|without|never use|do not use|don.t use)\s+(?:any\s+)?external\s+tools?\b',brief,re.I):denied=True
    return [] if denied else positive

def permitted(name, brief, corpus):
    return bool(capability_quotes(name,brief,corpus))

def calculate(expression):
    tree=ast.parse(expression,mode='eval'); ops={ast.Add:operator.add,ast.Sub:operator.sub,ast.Mult:operator.mul,ast.Div:operator.truediv,ast.Mod:operator.mod,ast.Pow:operator.pow,ast.FloorDiv:operator.floordiv}
    if sum(1 for _ in ast.walk(tree))>60:raise ValueError('expression too complex')
    def walk(n):
        if isinstance(n,ast.Constant) and type(n.value) in (int,float): val=n.value
        elif isinstance(n,ast.UnaryOp) and type(n.op) in (ast.UAdd,ast.USub):val=walk(n.operand)*(1 if isinstance(n.op,ast.UAdd) else -1)
        elif isinstance(n,ast.BinOp) and type(n.op) in ops:
            a,b=walk(n.left),walk(n.right)
            if isinstance(n.op,ast.Pow) and abs(b)>10: raise ValueError('exponent too large')
            val=ops[type(n.op)](a,b)
        else: raise ValueError('only numeric arithmetic allowed')
        if not isinstance(val,(int,float)) or abs(val)>1e12 or not math.isfinite(val):raise ValueError('result outside safe range')
        return val
    return walk(tree.body)

def execute(name,args,corpus,allowed,timeout=8):
    if name not in allowed or name not in REGISTRY: raise ValueError('tool not attached')
    a=REGISTRY[name][0].model_validate(args)
    if name=='calculator':return {'result':calculate(a.expression)}
    if name=='current_date':return {'date':date.today().isoformat(),'timezone':'runtime local date'}
    if name=='http_api':
        response=requests.get('https://api.open-meteo.com/v1/forecast',params={'latitude':a.latitude,'longitude':a.longitude,'current':'temperature_2m,wind_speed_10m'},timeout=timeout,allow_redirects=False)
        response.raise_for_status(); data=response.json(); return {'current':data['current'],'units':data.get('current_units',{})}
    names={d.name for d in corpus.documents if d.name.lower().endswith('.csv')}
    if a.document not in names:raise ValueError('CSV is not indexed')
    p=(corpus.path/a.document).resolve()
    if not p.is_relative_to(corpus.path):raise ValueError('invalid CSV path')
    rows=[]
    with p.open(encoding='utf-8-sig',newline='') as f:
        reader=csv.DictReader(f)
        if a.column not in (reader.fieldnames or []):raise ValueError('unknown column')
        for i,row in enumerate(reader,2):
            if (row.get(a.column) or '').strip().casefold()==a.value.strip().casefold():rows.append({'row':i,'values':row})
            if len(rows)>=20:break
    return {'document':a.document,'matches':rows}
