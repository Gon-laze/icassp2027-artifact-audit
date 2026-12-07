"""Historical URL rules and label-free PDF text/URI controls."""
import re
from urllib.parse import urlsplit, urlunsplit

# Exact matching rules from the frozen v6 extractor; these search the full URL.
LEGACY_PATTERNS = {
    'github': r'\bgithub\.com\b',
    'gitlab': r'\bgitlab\.com\b',
    'bitbucket': r'\bbitbucket\.org\b',
    'zenodo': r'\bzenodo\.org\b',
    'figshare': r'\bfigshare\.com\b',
    'osf': r'\bosf\.io\b',
    'dryad': r'\bdatadryad\.org\b',
    'kaggle': r'\bkaggle\.com\b',
    'dataverse': r'dataverse\.harvard\.edu|\bdataverse\.org\b',
    'huggingface': r'\bhuggingface\.co\b',
    'doi_data': r'\bdoi\.org/10\.5281\b',
}
V6_URL = re.compile(r"(?<![\w\.])(?:https?://|www\.)[^\s\[\]\(\)\)\}\>\"'`,;]+", re.I)
TRAILING = ".,;:!?)]}'\""
LEGACY_RE = {tag: re.compile(pattern, re.I) for tag, pattern in LEGACY_PATTERNS.items()}
CONTINUATION = re.compile(r"^[A-Za-z0-9_.~%/!&=+?@#:$*-]+")


def legacy_tags(url):
    return [name for name, pattern in LEGACY_RE.items() if pattern.search(url)]


def legacy_url(url):
    url = url.strip().rstrip(TRAILING)
    if url.lower().startswith('www.'):
        url = 'http://' + url
    try:
        parsed = urlsplit(url)
        return urlunsplit((parsed.scheme.lower(), parsed.netloc.lower(), parsed.path,
                           parsed.query, parsed.fragment))
    except ValueError:
        return url.lower()


def comparison_key(url):
    """Historical shared comparison key. It also drops a balanced trailing parenthesis."""
    url = url.strip().rstrip(TRAILING)
    if url.lower().startswith('www.'):
        url = 'http://' + url
    try:
        parsed = urlsplit(url)
        if parsed.scheme.lower() not in ('http','https') or not parsed.hostname:
            return ''
        scheme = parsed.scheme.lower()
        host = parsed.netloc.lower()
        if (scheme == 'http' and host.endswith(':80')) or (scheme == 'https' and host.endswith(':443')):
            host = host.rsplit(':',1)[0]
        path = '' if parsed.path == '/' else parsed.path
        return urlunsplit((scheme,host,path,parsed.query,''))
    except ValueError:
        return ''


def fixed_host_signal(url):
    """Older parsed-host sensitivity arm; independent of the original strict totals."""
    hostlist = ('github.com','gitlab.com','bitbucket.org','zenodo.org','figshare.com',
                'osf.io','datadryad.org','kaggle.com','dataverse.harvard.edu','dataverse.org','huggingface.co')
    try:
        parsed = urlsplit(url)
        _ = parsed.port
        host = (parsed.hostname or '').lower().rstrip('.')
        return parsed.scheme in ('http','https') and (
            any(host == name or host.endswith('.'+name) for name in hostlist)
            or (host in ('doi.org','dx.doi.org') and bool(re.match(r'^/10\.5281(?:/|\.)',parsed.path,re.I))))
    except ValueError:
        return False


def extra_platforms(url):
    """Five additional known platforms, measured by parsed host/path."""
    parsed = urlsplit(url)
    host = (parsed.hostname or '').lower().rstrip('.')
    def domain(value):
        return host == value or host.endswith('.'+value)
    found = []
    if domain('caida.org'):
        found.append('caida')
    if domain('atlas.ripe.net') or (domain('ripe.net') and re.match(r'^/atlas(?:/|$)',parsed.path,re.I)):
        found.append('ripe_atlas')
    if domain('measurementlab.net') or domain('mlab-ns.appspot.com'):
        found.append('mlab')
    if domain('censys.io'):
        found.append('censys')
    if domain('shodan.io'):
        found.append('shodan')
    return found


def columns(line):
    """Split fixed-width Poppler layout lines at gaps of two or more spaces."""
    return list(re.finditer(r'\S(?:\S| (?=\S))*', line))


def pack_layout(text):
    """Retain URLs and potential line-end/next-line token pairs for offline replay.

    Both sequences are generated from full layout text without labels or PDF URI
    targets. Use a form-feed as a page boundary. Keep continuation only when the
    current URL ends a layout column and the next line starts near its left edge.
    """
    tokens = sorted({m[0] for m in V6_URL.finditer(text)})
    boundaries = []
    for page_index, page in enumerate(text.split('\f'), 1):
        lines = page.splitlines()
        for n, (line, next_line) in enumerate(zip(lines, lines[1:]), 1):
            for part in columns(line):
                for match in V6_URL.finditer(part[0]):
                    prefix = match[0]
                    if match.end() != len(part[0]) or not prefix.endswith(('-', '/')):
                        continue
                    matching_columns = [c for c in columns(next_line) if abs(c.start()-part.start()) <= 5]
                    if len(matching_columns) == 1:
                        lead = CONTINUATION.match(matching_columns[0][0])
                        if lead:
                            boundaries.append({'page':page_index, 'layout_line':n, 'prefix':prefix,
                                               'next_token':lead[0]})
    return {'visible_tokens':tokens, 'wrap_boundaries':boundaries}


def repaired_text_urls(packed):
    repairs = []
    for row in packed['wrap_boundaries']:
        # Keep the printed hyphen. Reject prose-like bare words and another URL.
        token = row['next_token'].rstrip(TRAILING)
        if not token or not any(c in token for c in './_-') or '://' in token:
            continue
        original = comparison_key(row['prefix'])
        joined = comparison_key(row['prefix'] + token)
        if joined and joined != original:
            repairs.append({**row, 'joined_url':joined})
    return repairs


def strict_uri_recovery(strict_urls, annotations):
    """Recreate the benchmark's historical, restricted URI ablation."""
    uris = {comparison_key(url) for url in annotations} - {''}
    merged = set(strict_urls) | {url for url in uris if legacy_tags(url)}
    replacements = []
    for url in sorted(set(strict_urls)):
        longer = [target for target in uris if target.startswith(url) and len(target) > len(url)+2]
        if len(longer) == 1 and url not in uris:
            merged.discard(url)
            replacements.append((url, longer[0]))
    return merged, replacements


def redirect_aliases(records):
    """Use only equivalence components from saved, observed redirects."""
    neighbors = {}
    for row in records:
        a, b = (comparison_key(row[key]) for key in ('requested_url','final_url'))
        if not a or not b:
            continue
        neighbors.setdefault(a, set()).add(b)
        neighbors.setdefault(b, set()).add(a)
    aliases = {}
    for address in neighbors:
        if address in aliases:
            continue
        component = set()
        todo = [address]
        while todo:
            node = todo.pop()
            if node in component:
                continue
            component.add(node)
            todo.extend(neighbors[node] - component)
        representative = min(component)
        aliases.update({node:representative for node in component})
    return aliases
