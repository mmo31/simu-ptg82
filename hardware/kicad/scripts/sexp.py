import re

TOK = re.compile(r'\(|\)|"(?:\\.|[^"\\])*"|[^\s()]+')


def parse(s):
    st = [[]]
    for t in TOK.findall(s):
        if t == '(':
            st.append([])
        elif t == ')':
            x = st.pop()
            st[-1].append(x)
        elif t.startswith('"'):
            st[-1].append(Str(t[1:-1].replace('\\"', '"').replace('\\\\', '\\')))
        else:
            st[-1].append(t)
    return st[0]


class Str(str):
    """A string that was quoted in the source."""


def dump(e, ind=0):
    if isinstance(e, list):
        if not e:
            return '()'
        simple = all(not isinstance(c, list) for c in e)
        if simple:
            return '(' + ' '.join(dump(c) for c in e) + ')'
        out = '(' + dump(e[0])
        for c in e[1:]:
            if isinstance(c, list):
                out += '\n' + '\t' * (ind + 1) + dump(c, ind + 1)
            else:
                out += ' ' + dump(c)
        return out + '\n' + '\t' * ind + ')'
    if isinstance(e, Str):
        return '"' + e.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n') + '"'
    return str(e)


def kids(e, tag):
    return [x for x in e if isinstance(x, list) and x and x[0] == tag]


def kid(e, tag):
    k = kids(e, tag)
    return k[0] if k else None


def walk(e, tag):
    if isinstance(e, list):
        if e and e[0] == tag:
            yield e
        for c in e:
            yield from walk(c, tag)


def find_symbol(lib, name):
    for e in lib[0][1:]:
        if isinstance(e, list) and e[0] == 'symbol' and e[1] == name:
            return e


def pins(sym):
    out = []
    for p in walk(sym, 'pin'):
        at = kid(p, 'at')
        out.append(dict(num=kid(p, 'number')[1], name=kid(p, 'name')[1], etype=p[1],
                        x=float(at[1]), y=float(at[2]),
                        rot=int(float(at[3])) if len(at) > 3 else 0,
                        length=float(kid(p, 'length')[1])))
    return out
