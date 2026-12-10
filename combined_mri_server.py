"""MCP server for our product: help desk for the brain tumor MRI Screening API."""
import json, math, os, re, sys
from collections import Counter
import numpy as np
from pypdf import PdfReader
from mcp.server.mcpserver import MCPServer

server = MCPServer('mri-helpdesk', version='1.0',
                   instructions='Tools for users of the brain tumor MRI Screening API.')
DOCS_DIR = 'docs11'
TICKETS = []                      # stands in for a ticket database
ERRORS = {'415': 'Wrong file type, only JPEG or PNG are accepted.',
          '413': 'Image larger than 5 MB.',
          '400': 'Image cannot be read.',
          '422': 'A required field is missing.'}


# ---------- Week 10 retrieval: chunking + dense + BM25 + Reciprocal Rank Fusion ----------
def chunk_text(text, size=800, overlap=150):
    text = ' '.join(text.split())
    chunks, current = [], ''
    for part in re.split(r'(?<=[.!?])\s+', text):
        if current and len(current) + len(part) + 1 > size:
            chunks.append(current)
            current = current[-overlap:] + ' ' + part
        else:
            current = (current + ' ' + part).strip()
    return chunks + ([current] if current else [])


def load_chunks():
    out = []
    for name in sorted(os.listdir(DOCS_DIR)):
        path = os.path.join(DOCS_DIR, name)
        if name.lower().endswith('.pdf'):
            pages = [p.extract_text() or '' for p in PdfReader(path).pages]
        elif name.lower().endswith(('.txt', '.md')):
            with open(path, encoding='utf-8') as f:
                pages = [f.read()]
        else:
            continue
        for n, text in enumerate(pages, start=1):
            out += [{'source': name, 'page': n, 'text': c} for c in chunk_text(text)]
    return out


def tokenize(text):
    return re.findall(r'\w+', text.lower())


INDEX = {}


def build_index():
    chunks = load_chunks()
    texts = [c['text'] for c in chunks]
    try:
        from sentence_transformers import SentenceTransformer
        st = SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2')

        def embed(t):
            return st.encode(t, normalize_embeddings=True, show_progress_bar=False)
        E = embed(texts)
        name = 'minilm'
    except Exception as e:                      # offline fallback (as in Week 10)
        print('minilm failed, using TF-IDF:', repr(e)[:120], file=sys.stderr)
        from sklearn.feature_extraction.text import TfidfVectorizer
        tfv = TfidfVectorizer(sublinear_tf=True).fit(texts)

        def embed(t):
            return tfv.transform(t).toarray()
        E = embed(texts)
        name = 'tfidf'
    INDEX.update(chunks=chunks, embed=embed, E=E, name=name,
                 tf=[Counter(tokenize(t)) for t in texts])


def hybrid(query, k=3, c=60):
    if not INDEX:
        build_index()
    chunks, tf = INDEX['chunks'], INDEX['tf']
    N = len(chunks)
    length = np.array([sum(t.values()) for t in tf])
    bm = np.zeros(N)
    for w in tokenize(query):
        df = sum(1 for t in tf if w in t)
        if df:
            f = np.array([t[w] for t in tf])
            idf = math.log((N - df + 0.5) / (df + 0.5) + 1)
            bm += idf * f * 2.5 / (f + 1.5 * (0.25 + 0.75 * length / length.mean()))
    dense = INDEX['E'] @ INDEX['embed']([query])[0]
    fused = Counter()
    for scores in (dense, bm):
        for rank, i in enumerate(np.argsort(-scores)[:20], start=1):
            fused[int(i)] += 1 / (c + rank)
    return [chunks[i] for i, _ in fused.most_common(k)]


# ---------- Tools ----------
@server.tool()
def search_documents(query: str) -> dict:
    """Search the MRI Screening API documents (endpoints, model, limits, safety,
    privacy, deployment, performance). query is a short English question or
    keywords. Returns the top 3 passages with source file and page number."""
    if not query.strip():
        return {'error': 'query is empty', 'valid': ['a short question or keywords']}
    return {'passages': [{'source': c['source'], 'page': c['page'], 'text': c['text'][:480]}
                         for c in hybrid(query)]}


@server.tool()
def check_upload(filename: str, size_mb: float) -> dict:
    """Check if an image file may be uploaded to /predict, using only its name
    and its size in megabytes (MB). Allowed types: .jpg, .jpeg, .png. Maximum
    size: 5 MB. Returns accepted (true/false) and the HTTP status expected."""
    if size_mb <= 0:
        return {'error': 'size_mb must be greater than 0', 'valid': ['number of MB, e.g. 2.5']}
    if not filename.lower().endswith(('.jpg', '.jpeg', '.png')):
        return {'accepted': False, 'http_status': 415, 'reason': ERRORS['415']}
    if size_mb > 5:
        return {'accepted': False, 'http_status': 413, 'reason': ERRORS['413']}
    return {'accepted': True, 'http_status': 200, 'reason': 'Type and size are allowed.'}


@server.tool()
def create_support_ticket(user_email: str, summary: str, priority: str) -> dict:
    """SIDE EFFECT: open a support ticket with the project team. priority is one
    of: low, normal, high. Use only when the USER asks for a ticket. The host
    must get the user's confirmation before calling this."""
    if not re.fullmatch(r'[^@\s]+@[^@\s]+\.[^@\s]+', user_email):
        return {'error': 'invalid email', 'valid': ['name@example.com']}
    if priority not in ('low', 'normal', 'high'):
        return {'error': f'unknown priority {priority!r}', 'valid': ['low', 'normal', 'high']}
    TICKETS.append({'email': user_email, 'summary': summary, 'priority': priority})
    return {'status': 'ticket created', 'id': len(TICKETS)}


@server.resource('docs://error-codes')
def error_table() -> str:
    """The official HTTP error codes of the API as JSON."""
    return json.dumps(ERRORS)


@server.prompt()
def explain_error(status: str) -> str:
    """A reusable prompt for explaining an API error to a new user."""
    return (f'Explain HTTP error {status} of the MRI Screening API to a new user '
            f'in three short sentences and say how to fix it.')


if __name__ == '__main__':
    server.run()                  # stdio transport
