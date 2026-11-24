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

PATTERNS={
 'csv_lookup':r'\b(csv|catalog(?:ue)?|sku|part numbers?|table lookup|spreadsheet|inventory)\b',
 'calculator':r'\b(calculat\w*|arithmetic|order totals?|total costs?|cost calculation|multiply|sum|conversion|compute|extended price|discount calculation)\b',
 'http_api':r'\b(weather|forecast|temperature forecast|open.meteo)\b',
 'current_date':r'\b(today|current date|date.relative|days until|as of now|current day)\b'}

def permitted(name, brief, corpus):
    # Conservative independent evidence gate. A generated justification cannot authorize itself.
    if not re.search(PATTERNS[name],brief,re.I): return False
    if name=='csv_lookup' and not any(d.name.lower().endswith('.csv') for d in corpus.documents):return False
    # A negation near a tool trigger should not authorize that tool.
    for match in re.finditer(PATTERNS[name],brief,re.I):
        before=brief[max(0,match.start()-55):match.start()]
        if not re.search(r'\b(no|not|never|without|exclude|refuse)\b[^.;!?]{0,45}$',before,re.I): return True
    return False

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
