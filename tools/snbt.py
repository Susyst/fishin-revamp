"""A strict-enough SNBT reader for validating commands and stored data."""
import re

UNQ = re.compile(r'[A-Za-z0-9._+\-]')
NUM = re.compile(r'^[+-]?(?:\d+\.?\d*|\.\d+)(?:e[+-]?\d+)?([bslfdBSLFD]|[us]b|[us]s|[us]i|[us]l)?$', re.I)
INT = re.compile(r'^[+-]?\d+([bslBSL])?$')


class SnbtError(Exception):
    def __init__(self, msg, pos):
        super().__init__(msg)
        self.pos = pos


class Num(float):
    pass


class Str(str):
    pass


def skip_ws(s, i):
    while i < len(s) and s[i] in ' \t\n':
        i += 1
    return i


def read_quoted(s, i):
    q = s[i]
    i += 1
    out = []
    while i < len(s):
        c = s[i]
        if c == '\\':
            if i + 1 >= len(s):
                raise SnbtError('dangling escape', i)
            n = s[i + 1]
            if n in '\\"\'':
                out.append(n)
                i += 2
            elif n in 'nrtbfs':
                out.append({'n': '\n', 'r': '\r', 't': '\t', 'b': '\b', 'f': '\f', 's': ' '}[n])
                i += 2
            elif n == 'u':
                out.append(chr(int(s[i + 2:i + 6], 16)))
                i += 6
            elif n == 'x':
                out.append(chr(int(s[i + 2:i + 4], 16)))
                i += 4
            elif n == 'U':
                out.append(chr(int(s[i + 2:i + 10], 16)))
                i += 10
            elif n == 'N':
                j = s.index('}', i)
                out.append('?')
                i = j + 1
            else:
                raise SnbtError(f'bad escape \\{n}', i)
        elif c == q:
            return Str(''.join(out)), i + 1
        else:
            out.append(c)
            i += 1
    raise SnbtError('unterminated string', i)


def read_unquoted(s, i):
    j = i
    while j < len(s) and UNQ.match(s[j]):
        j += 1
    if j == i:
        raise SnbtError(f'expected value at {s[i:i + 15]!r}', i)
    return s[i:j], j


def parse_value(s, i=0):
    i = skip_ws(s, i)
    if i >= len(s):
        raise SnbtError('expected value, got end', i)
    c = s[i]
    if c == '{':
        return parse_compound(s, i)
    if c == '[':
        return parse_list(s, i)
    if c in '"\'':
        return read_quoted(s, i)
    tok, j = read_unquoted(s, i)
    # operations like bool(x) / uuid("..")
    if j < len(s) and s[j] == '(' and tok in ('bool', 'uuid'):
        v, k = parse_value(s, j + 1)
        k = skip_ws(s, k)
        if k >= len(s) or s[k] != ')':
            raise SnbtError('expected )', k)
        return v, k + 1
    low = tok.lower()
    if low in ('true', 'false'):
        return low == 'true', j
    if NUM.match(tok.replace('_', '')):
        t = tok.replace('_', '')
        try:
            if INT.match(t):
                return int(re.sub(r'[bslBSL]$', '', t)), j
            return Num(float(re.sub(r'([fdFD]|[us][bsil])$', '', t, flags=re.I))), j
        except ValueError:
            pass
    return Str(tok), j


def parse_compound(s, i):
    assert s[i] == '{'
    i += 1
    out = {}
    i = skip_ws(s, i)
    if i < len(s) and s[i] == '}':
        return out, i + 1
    while True:
        i = skip_ws(s, i)
        if i >= len(s):
            raise SnbtError('unterminated compound', i)
        if s[i] in '"\'':
            k, i = read_quoted(s, i)
        else:
            k, i = read_unquoted(s, i)
        i = skip_ws(s, i)
        if i >= len(s) or s[i] != ':':
            raise SnbtError(f'expected : after key {k!r}', i)
        v, i = parse_value(s, i + 1)
        if k in out:
            raise SnbtError(f'duplicate key {k}', i)
        out[str(k)] = v
        i = skip_ws(s, i)
        if i < len(s) and s[i] == ',':
            i = skip_ws(s, i + 1)
            if i < len(s) and s[i] == '}':
                return out, i + 1
            continue
        if i < len(s) and s[i] == '}':
            return out, i + 1
        raise SnbtError(f'expected , or }} at {s[i:i + 15]!r}', i)


def parse_list(s, i):
    assert s[i] == '['
    i += 1
    i = skip_ws(s, i)
    if i + 1 < len(s) and s[i] in 'BIL' and s[i + 1] == ';':
        i += 2
    out = []
    i = skip_ws(s, i)
    if i < len(s) and s[i] == ']':
        return out, i + 1
    while True:
        v, i = parse_value(s, i)
        out.append(v)
        i = skip_ws(s, i)
        if i < len(s) and s[i] == ',':
            i = skip_ws(s, i + 1)
            if i < len(s) and s[i] == ']':
                return out, i + 1
            continue
        if i < len(s) and s[i] == ']':
            return out, i + 1
        raise SnbtError(f'expected , or ] at {s[i:i + 15]!r}', i)


def parse_full(s):
    v, i = parse_value(s, 0)
    i = skip_ws(s, i)
    if i != len(s):
        raise SnbtError(f'trailing data {s[i:i + 20]!r}', i)
    return v
