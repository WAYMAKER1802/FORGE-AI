"""Stable relative source identifiers; BM25 + normalized cosine with no vector DB."""
import csv, hashlib, re, math, unicodedata
from pathlib import Path
from collections import Counter
from dataclasses import dataclass
import numpy as np
from .schemas import Chunking, RetrievalParams, DocumentInfo
try:
    from rank_bm25 import BM25Okapi
except ImportError:  # Offline fallback for restricted environments; same BM25 formula.
    class BM25Okapi:
        def __init__(self, corpus, k1=1.5,b=.75):
            self.counts=[Counter(x) for x in corpus]; self.length=np.array([len(x) for x in corpus]); self.avg=max(1,self.length.mean()); self.k1=k1; self.b=b
            self.df=Counter(w for c in self.counts for w in c)
        def get_scores(self, query):
            scores=np.zeros(len(self.counts)); n=len(scores)
            for w in query:
                df=self.df[w]; idf=math.log(1+(n-df+.5)/(df+.5)); tf=np.array([c[w] for c in self.counts]); scores+=idf*tf*(self.k1+1)/(tf+self.k1*(1-self.b+self.b*self.length/self.avg))
            return scores

def tokens(text): return re.findall(r'[^\W_]+(?:[.-][^\W_]+)*',text.casefold(),re.UNICODE)
def normalize(text): return ' '.join(tokens(text))

# Literal quote equivalence, not fuzzy paraphrase acceptance. Preserve numeric
# signs, decimals, units and percent; allow typography and word separators.
_QUOTE_TOKEN=re.compile(r"[+-]?\d+(?:,\d{3})*(?:\.\d+)?|[^\W\d_]+|[%‰°/<>≤≥=+$€£₹]",re.UNICODE)
def quote_tokens(text):
    text=unicodedata.normalize('NFKC',text).casefold().replace('−','-')
    text=re.sub(r'[\u00ad]','',text)
    # Hyphens between numbers and alphabetic units are separators, not minus signs.
    text=re.sub(r'(?<=\d)[-‐‑–](?=[^\W\d_])',' ',text)
    return tuple(x.replace(',','') if x[0].isdigit() or x[0] in '+-' else x for x in _QUOTE_TOKEN.findall(text))

def quote_contains(phrase,text):
    q=quote_tokens(phrase); t=quote_tokens(text)
    return bool(q) and any(t[i:i+len(q)]==q for i in range(len(t)-len(q)+1))

@dataclass(frozen=True)
class Segment:
    document: str
    location: str
    text: str
@dataclass(frozen=True)
class Chunk(Segment):
    id: str
@dataclass(frozen=True)
class Hit:
    chunk: Chunk
    score: float
    def payload(self): return dict(document=self.chunk.document,location=self.chunk.location,chunk_id=self.chunk.id,text=self.chunk.text,score=round(self.score,4))

class Corpus:
    def __init__(self, path, max_chars=2000000):
        self.path=Path(path).resolve(); self.segments=[]; self.documents=[]; self.warnings=[]; total=0
        if not self.path.is_dir(): raise ValueError(f'Document folder not found: {path}')
        for p in sorted(self.path.rglob('*')):
            if not p.is_file() or p.is_symlink(): continue
            rel=p.relative_to(self.path).as_posix()
            if p.suffix.lower() not in {'.txt','.md','.csv','.pdf','.docx'}:
                self.warnings.append(f'Skipped unsupported file: {rel}'); continue
            try:
                parts=list(self._load(p,rel)); nonempty=[s for s in parts if s.text.strip()]
                if not nonempty: self.warnings.append(f'No extractable text: {rel} (OCR not supported)'); continue
                if total+sum(len(s.text) for s in nonempty)>max_chars: raise ValueError('document character limit exceeded; increase max_document_chars')
                total+=sum(len(s.text) for s in nonempty)
                self.segments.extend(nonempty)
                combined='\n'.join(s.text for s in nonempty)
                self.documents.append(DocumentInfo(name=rel,size_bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest(),sample=self._sample(combined)))
            except Exception as exc:
                self.warnings.append(f'Could not load {rel}: {exc}')
        if not self.segments: raise ValueError('No readable documents. '+'; '.join(self.warnings))
        self.texts={d.name:'\n'.join(s.text for s in self.segments if s.document==d.name) for d in self.documents}
    @staticmethod
    def _sample(text):
        if len(text)<=1800:return text
        mid=len(text)//2
        return text[:650]+'\n...\n'+text[mid:mid+500]+'\n...\n'+text[-650:]
    @staticmethod
    def _load(p,rel):
        ext=p.suffix.lower()
        if ext=='.pdf':
            from pypdf import PdfReader
            for i,page in enumerate(PdfReader(p).pages,1): yield Segment(rel,f'page {i}',page.extract_text() or '')
        elif ext=='.docx':
            from docx import Document
            doc=Document(p); lines=[x.text for x in doc.paragraphs]
            for table in doc.tables:
                lines.extend(' | '.join(cell.text for cell in row.cells) for row in table.rows)
            yield Segment(rel,'document','\n'.join(lines))
        elif ext=='.csv':
            with p.open(encoding='utf-8-sig',newline='') as f:
                for i,row in enumerate(csv.DictReader(f),2):
                    yield Segment(rel,f'row {i}',' | '.join(f'{k}: {v}' for k,v in row.items() if k is not None))
        else: yield Segment(rel,'document',p.read_text(encoding='utf-8-sig',errors='replace'))
    def chunks(self, cfg:Chunking):
        out=[]
        for seg in self.segments:
            text=seg.text.strip(); start=0
            while start<len(text):
                end=min(len(text),start+cfg.size)
                if end<len(text):
                    cut=max(text.rfind('\n',start+cfg.size//2,end),text.rfind(' ',start+cfg.size//2,end))
                    if cut>start+cfg.overlap: end=cut
                piece=text[start:end].strip()
                if piece:
                    ident=hashlib.sha256(f'{seg.document}:{seg.location}:{start}:{piece}'.encode()).hexdigest()[:16]
                    out.append(Chunk(seg.document,seg.location,piece,ident))
                if end==len(text): break
                start=max(start+1,end-cfg.overlap)
        return out

class Index:
    def __init__(self, corpus, llm, chunking):
        self.chunks=corpus.chunks(chunking); self.llm=llm
        self.search_texts=[f'{c.document} | {c.location}\n{c.text}' for c in self.chunks]
        self.bm25=BM25Okapi([tokens(t) or ['_empty'] for t in self.search_texts]); self.matrix=llm.embed(self.search_texts); self.matrix=self.matrix/np.maximum(np.linalg.norm(self.matrix,axis=1,keepdims=True),1e-12)
    def search(self, query, params:RetrievalParams, *, ignore_threshold=False):
        q=self.llm.embed([query])[0]; cosine=np.clip(self.matrix@q/max(np.linalg.norm(q),1e-12),0,1)
        raw=np.maximum(self.bm25.get_scores(tokens(query)),0); lexical=raw/(raw+2.0)
        # Exact token coverage prevents common-term BM25 zero scores on tiny corpora.
        qt=set(tokens(query)); overlap=np.array([len(qt.intersection(tokens(c.text)))/max(1,len(qt)) for c in self.chunks]); lexical=np.maximum(lexical,overlap)
        scores=params.bm25_weight*lexical+params.embedding_weight*cosine
        order=sorted(range(len(scores)),key=lambda i:(-scores[i],self.chunks[i].id))
        return [Hit(self.chunks[i],float(scores[i])) for i in order[:params.top_k] if ignore_threshold or scores[i]>=params.min_score]
