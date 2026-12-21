"""Narrow IFF, compiled datatable, localized string and template helpers for the port."""
from io import BytesIO
from struct import pack, unpack


def require(ok, message):
    if not ok:
        raise ValueError(message)


def take(stream, n):
    data = stream.read(n)
    require(len(data) == n, "truncated input")
    return data


def word(stream):
    return unpack("<I", take(stream, 4))[0]


def zstring(value):
    require("\0" not in value, "embedded NUL")
    return value.encode("latin1") + b"\0"


def chunk(tag, body):
    return tag + pack(">I", len(body)) + body


def transform(data, visit, depth=0):
    """Visit raw leaves in file order. SWG does not add even-byte padding."""
    require(depth < 32, "excessive IFF nesting")
    src, result = BytesIO(data), bytearray()
    while src.tell() < len(data):
        tag, size = unpack(">4sI", take(src, 8))
        body = take(src, size)
        if tag == b"FORM":
            require(size >= 4, "bad FORM")
            body = body[:4] + transform(body[4:], visit, depth + 1)
        else:
            body = visit(tag, body)
        result.extend(chunk(tag, body))
    return bytes(result)


def leaves(data, tags):
    found = {}

    def collect(tag, value):
        if tag in tags:
            require(tag not in found, f"duplicate chunk {tag!r}")
            found[tag] = value
        return value

    transform(data, collect)
    require(found.keys() == set(tags), f"missing chunks {set(tags) - found.keys()}")
    return found


def replace(data, mapping):
    leaves(data, mapping)
    return transform(data, lambda tag, body: mapping.get(tag, body))


def template(data, edits):
    todo = edits.copy()

    def visit(tag, body):
        if tag == b"XXXX":
            name, sep, _ = body.partition(b"\0")
            field = name.decode("latin1")
            if sep and field in edits:
                require(field in todo, f"ambiguous template field {field}")
                return name + sep + todo.pop(field)
        return body

    result = transform(data, visit)
    require(not todo, f"template lacks {list(todo)}")
    return result


class Table:
    """Keep the original encoded rows intact when extending an existing table."""
    def __init__(self, data):
        self.data = data
        require(data[8:12] == b"DTII", "expected compiled DTII")
        blocks = leaves(data, (b"COLS", b"TYPE", b"ROWS"))
        columns = blocks[b"COLS"]
        count = unpack("<I", columns[:4])[0]
        self.names = [b.decode("latin1") for b in columns[4:].split(b"\0")[:count]]
        self.types = [b[:1].decode("latin1") for b in blocks[b"TYPE"].split(b"\0")[:count]]
        require(count > 0 and count == len(set(self.names)) == len(self.types)
                and all(self.types), "unsupported column layout")
        self.raw = blocks[b"ROWS"]
        rows = BytesIO(self.raw)
        self.rows = []
        for _ in range(word(rows)):
            row = {}
            for name, kind in zip(self.names, self.types):
                if kind in ("s", "p"):
                    end = self.raw.index(b"\0", rows.tell())
                    row[name] = take(rows, end - rows.tell()).decode("latin1")
                    take(rows, 1)
                else:
                    row[name] = unpack("<f" if kind == "f" else "<i", take(rows, 4))[0]
            self.rows.append(row)
        require(rows.tell() == len(self.raw), "unparsed ROWS bytes")

    def select(self, **fields):
        matches = [r for r in self.rows if all(r[k] == v for k, v in fields.items())]
        require(len(matches) == 1, f"expected one donor {fields}, found {len(matches)}")
        return matches[0].copy()

    def emit(self, rows, *, append=True):
        count = len(rows) + (len(self.rows) if append else 0)
        body = bytearray(pack("<I", count))
        if append:
            body.extend(self.raw[4:])
        for row in rows:
            require(row.keys() == set(self.names), f"table schema differs {row.keys() ^ set(self.names)}")
            for name, kind in zip(self.names, self.types):
                val = row[name]
                if kind in ("s", "p"):
                    body.extend(zstring(val))
                else:
                    body.extend(pack("<f" if kind == "f" else "<i", val))
        return replace(self.data, {b"ROWS": bytes(body)})


def strings(data, additions):
    """Append strings without renumbering, re-encoding or sorting existing entries."""
    f = BytesIO(data)
    magic = take(f, 5)
    require(magic == b"\xcd\xab\0\0\x01", "expected STF v1")
    next_id, count = word(f), word(f)
    ids, keys = set(), set()
    for _ in range(count):
        ids.add(word(f))
        take(f, 4)
        take(f, word(f) * 2)
    split = f.tell()
    key_ids = set()
    for _ in range(count):
        key_ids.add(word(f))
        keys.add(take(f, word(f)).decode("latin1"))
    require(f.tell() == len(data) and ids == key_ids and len(ids) == len(keys) == count,
            "inconsistent STF")
    require(keys.isdisjoint(additions), "string key already exists")
    values, names = bytearray(data[13:split]), bytearray(data[split:])
    idx = max(next_id, max(ids, default=0) + 1)
    for key, text in additions.items():
        raw = text.encode("utf-16le")
        values.extend(pack("<III", idx, 0xffffffff, len(raw) // 2) + raw)
        names.extend(pack("<II", idx, len(key)) + key.encode("ascii"))
        idx += 1
    return magic + pack("<II", idx, count + len(additions)) + values + names


def registry(data, entries, *, repack=False):
    """Merge six explicit, signed template IDs. Keep unsigned order in the game registry."""
    require(data[8:12] == b"CSTB", "expected CSTB registry")
    parts = leaves(data, (b"DATA", b"CRCT", b"STRT", b"STNG"))
    n, = unpack("<I", parts[b"DATA"])
    ids = unpack(f"<{n}I", parts[b"CRCT"])
    offsets = unpack(f"<{n}I", parts[b"STRT"])
    body = bytearray(parts[b"STNG"])
    require(list(ids) == sorted(set(ids)), "registry is not strictly sorted")
    names = [bytes(body[i:body.index(0, i)]) for i in offsets]
    require(len(set(names)) == n, "duplicate registry names")
    pairs = list(zip(ids, offsets))
    seen = set(names)
    for signed, path in entries:
        key = signed & 0xffffffff
        require(key not in ids and path.encode() not in seen, f"registry collision for {path}")
        pairs.append((key, len(body)))
        body.extend(zstring(path))
    pairs.sort()
    count = len(pairs)
    require(len({key for key, _ in pairs}) == count, "duplicate template ID")
    if repack:
        packed, updated = bytearray(), []
        for key, off in pairs:
            updated.append((key, len(packed)))
            packed.extend(body[off:body.index(0, off) + 1])
        body, pairs = packed, updated
    keys, offsets = zip(*pairs)
    return replace(data, {
        b"DATA": pack("<I", count),
        b"CRCT": pack(f"<{count}I", *keys),
        b"STRT": pack(f"<{count}I", *offsets),
        b"STNG": bytes(body),
    })
