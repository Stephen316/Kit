# SPDX-License-Identifier: MIT
import argparse
import ast
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from functools import lru_cache
from hashlib import sha256
from html import unescape
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import NamedTemporaryFile
from urllib.parse import unquote

HERE = Path(__file__).resolve().parent
SW = HERE / "Catalogue/SolidWorks"
INSTALL = Path(os.environ.get("ProgramFiles", "C:/Program Files")) / "SOLIDWORKS Corp"
ENUM_DLL = "SolidWorks.Interop.swconst.dll"
TOKEN = re.compile(
    r'(?P<comment>//[^\n]*|/\*[\s\S]*?\*/)|'
    r'\$?@"(?:""|[^"])*"|@?\$?"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|'
    r'[A-Za-z_]\w*|0[xX][\da-fA-F_]+[uUlL]*|0[bB][01_]+[uUlL]*|'
    r'(?:\d[\d_]*(?:\.[\d_]*)?|\.\d[\d_]*)(?:[eE][+-]?\d+)?[uUlLfFdDmM]*|'
    r'=>|==|!=|\+=|-=|\*=|/=|<=|>=|\?\.|[^\s]'
)
ENUM = r'\bsw\w+_e\b'
NAME = r'[A-Za-z_]\w*'
STRING = r'"[^"\\]*"'
INT = r'[+-]?(?:0[xX][\da-fA-F_]+|0[bB][01_]+|\d[\d_]*)[uUlL]*'
NUMBER = r'[+-]?(?:\d[\d_]*(?:\.[\d_]*)?|\.\d[\d_]*)(?:[eE][+-]?\d+)?[fFdDmM]?'
LITERAL_DOMAINS = {
    ("IFeatureManager", "FeatureExtrusionThin2", "RevThinDir"): {0, 1, 2, 3},
    ("IFeatureManager", "FeatureExtrusion3", "T0"): {0, 1, 2, 3},
    ("IFeatureManager", "FeatureExtrusion3", "T1"): {0, 1, 2, 3, 4, 5, 6, 7, 9, 10, 11},
    ("IFeatureManager", "FeatureExtrusionThin2", "CapEnds"): {0, 1},
    ("IFeatureManager", "InsertNetBlend", "Type"): {0, 1, 2, 3},
    ("IFeatureManager", "InsertNetBlend2", "Type"): {0, 1, 2, 3},
    ("IFeatureManager", "InsertNetBlend", "ThinSolidType"): {0, 1, 2, 3},
    ("IFeatureManager", "InsertNetBlend2", "ThinSolidType"): {0, 1, 2, 3},
    ("IFeatureManager", "InsertSheetMetalBaseFlange2", "DirToUse"): {0, 1, 2, 3, 4, 5, 6, 7, 9, 10, 11},
    ("IFeatureManager", "InsertSheetMetalBaseFlange2", "ReliefType"): {1, 2, 3, 4, 5},
    ("IFeatureManager", "InsertProtrusionBlend2", "StartMatchingType"): {0, 1, 2, 3, 4},
    ("IFeatureManager", "InsertProtrusionBlend2", "EndMatchingType"): {0, 1, 2, 3, 4},
    ("IFeatureManager", "InsertProtrusionBlend2", "ThinType"): {0, 1, 2, 3},
    ("ISketchManager", "CreateArc", "Direction"): {-1, 1},
    ("ISketchManager", "FullyDefineSketch", "HorizontalDimScheme"): {0, 1, 2},
    ("ISketchManager", "FullyDefineSketch", "VerticalDimScheme"): {0, 1, 2},
    ("ISketchManager", "FullyDefineSketch", "HorizontalDimPlacement"): {0, 1},
    ("ISketchManager", "FullyDefineSketch", "VerticalDimPlacement"): {0, 1},
    ("ISketchSegment", "EqualSegment", "SegmentPoints"): set(range(2, 101)),
    ("ISketchSegment", "EqualSegment", "SketchType"): {1, 2},
}
REFLECTED_DOMAINS = {
    ("IFeatureManager", "SetNetBlendDirectionData", "InfluenceType"): "swBoundaryBossCurveInfluenceType_e",
}
EXAMPLE_DOMAINS = {
    ("IPartDoc", "GetBodies2", "BodyType"): {0, 1},
    ("IDisplayDimension", "GetDimension2", "Index"): {0, 1},
}
ARBITRARY_EXAMPLES = {
    ("IPartDoc", "GetBodies2", "BVisibleOnly"),
    *(("ISketchManager", "CreateArc", name) for name in ("XC", "YC", "Zc", "X1", "Y1", "Z1", "X2", "Y2", "Z2")),
    *(("ISketchManager", "CreateLine", name) for name in ("X1", "Y1", "Z1", "X2", "Y2", "Z2")),
    *(("ISketchManager", "CreateCenterLine", name) for name in ("X1", "Y1", "Z1", "X2", "Y2", "Z2")),
    *(("ISketchManager", "Create3PointArc", name) for name in ("X1", "Y1", "Z1", "X2", "Y2", "Z2", "X3", "Y3", "Z3")),
    *(("ISketchManager", "CreatePoint", name) for name in ("X", "Y", "Z")),
    *(("IModelDoc2", "InsertCurveFilePoint", name) for name in ("X", "Y", "Z")),
    *(("IModelDocExtension", "SelectByID2", name) for name in ("X", "Y", "Z")),
    *(("IModelDocExtension", "SelectByID2", name) for name in ("Name", "Mark")),
    *(("IFeatureManager", "InsertSheetMetalBaseFlange2", name) for name in (
        "Thickness", "Radius", "ExtrudeDist1", "ExtrudeDist2", "UseDefaultRelief", "ReliefWidth",
        "ReliefDepth", "ReliefRatio", "UseReliefRatio", "Merge", "UseFeatScope", "UseAutoSelect")),
    *(("IFeatureManager", "InsertNetBlend2", name) for name in (
        "NCurvesDir2", "TessTolFactor", "WantsSolid", "MergeBody", "FeatureScope", "Thickness1",
        "Thickness2", "EndThickness", "FilletRadius", "ForceNonRational", "CreateSolid")),
    *(("IFeatureManager", "InsertProtrusionBlend2", name) for name in (
        "KeepTangency", "StartTangentDir", "EndTangentDir", "Merge", "UseFeatScope")),
    *(("IFeatureManager", "FeatureExtrusion3", name) for name in ("D1", "D2", "Dang1", "Dang2", "Merge")),
    *(("IModelDocExtension", "AddOrdinateDimension", name) for name in ("LocX", "LocY", "LocZ")),
    *(("ISketchManager", "SplitOpenSegment", name) for name in ("X", "Y", "Z")),
}


def split_text(value):
    tokens = [m.group() for m in TOKEN.finditer(value) if not m["comment"]]
    return tokens


class Code:
    def __init__(self, source):
        tokens = [m for m in TOKEN.finditer(source) if not m["comment"]]
        self.parts = [m.group() for m in tokens]
        self.matches = {}
        self.lines = []
        last = 0
        line = 1
        stack = []
        for i, token in enumerate(tokens):
            line += source.count("\n", last, token.start())
            self.lines.append(line)
            last = token.start()
            word = token.group()
            if word in ("(", "[", "{") or word == "<" and self.generic(i):
                stack.append(i)
            elif stack and {"(": ")", "[": "]", "{": "}", "<": ">"}.get(self.parts[stack[-1]]) == word:
                start = stack.pop()
                self.matches[start] = i
                self.matches[i] = start

    def generic(self, i):
        if i == 0 or not re.fullmatch(NAME, self.parts[i - 1]):
            return False
        depth = 1
        for j in range(i + 1, len(self.parts)):
            word = self.parts[j]
            next_word = self.parts[j + 1] if j + 1 < len(self.parts) else None
            if word == "<":
                depth += 1
            elif word == ">":
                depth -= 1
                if depth == 0:
                    return next_word in ("(", ")", "[", "]", ".", ",", ">", "?", "{", "}")
            elif word not in (",", ".", "?", "[", "]") and not re.fullmatch(NAME, word):
                break
        return False

    def arguments(self, i):
        end = self.matches.get(i)
        if end is None:
            return []
        parts, start = [], i + 1
        i = start
        while i < end:
            if self.parts[i] == ",":
                parts.append((start, i))
                start = i + 1
            i = max(i, self.matches.get(i, i)) + 1
        if start < end:
            parts.append((start, end))
        return parts

    def calls(self):
        for i in range(1, len(self.parts) - 2):
            if self.parts[i - 1] in (".", "?.") and self.parts[i + 1] == "(" and i + 1 in self.matches:
                yield i, self.parts[i], self.arguments(i + 1)

    def text(self, span):
        return "".join(self.parts[slice(*span)])


def plain(html):
    return unescape(re.sub(r'<[^>]+>', '', re.sub(r'<br\s*/?>', '\n', html, flags=re.I))).replace("\xa0", " ")


def one_enum(text):
    names = set(re.findall(ENUM, text))
    return next(iter(names)) if len(names) == 1 else None


def section(html, name):
    match = re.search(r'<div\b[^>]*\bid=["\']?' + name + r'["\']?\s[^>]*>(.*?)(?=<h1\s|\Z)', html, re.I | re.S)
    return match[1] if match else ""


def integer(value):
    if re.fullmatch(INT, value):
        raw = value.rstrip("uUlL").replace("_", "")
        return int(raw, 0 if raw.lstrip("+-").lower().startswith(("0x", "0b")) else 10)
    return None


def literal(value, enums):
    if value in ("true", "false", "null") or re.fullmatch(STRING, value):
        return "word", value
    number = integer(value)
    if number is not None:
        return "number", Decimal(number)
    if re.fullmatch(NUMBER, value):
        return "number", Decimal(value.rstrip("fFdDmM").replace("_", ""))
    match = re.fullmatch(r'(?:\([^()]+\))?(sw\w+_e)\.(\w+)', value)
    if match and match[2] in enums.get(match[1], {}).get("members", {}):
        return "number", Decimal(enums[match[1]]["members"][match[2]])
    return None


def vendor_docs(folder):
    with os.scandir(folder) as entries:
        inventory = sorted((entry.name, stat.st_size, stat.st_mtime_ns) for entry in entries
                           if entry.name.lower().endswith((".htm", ".html")) and entry.is_file()
                           for stat in (entry.stat(),))
    stamp = [str(folder), sha256(repr(inventory).encode()).hexdigest(), 4]
    cache = HERE / "PreflightApi.json"
    if cache.is_file():
        try:
            data = json.loads(cache.read_text(encoding="utf-8"))
            if data["source"] == stamp and data["methods"] and data["properties"]:
                return data["methods"], {(owner, member): prop for owner, member, prop in data["properties"]}
        except (OSError, ValueError, KeyError):
            pass
    pages = [folder / name for name, _, _ in inventory if name.endswith(".html") and name.count("~") == 2]
    methods, properties = defaultdict(list), {}
    @lru_cache(maxsize=256)
    def example(page, member):
        html = page.read_text(encoding="utf-8-sig", errors="replace")
        blocks = re.findall(r'<pre\b[^>]*>(.*?)</pre>', html, re.I | re.S)
        source = "\n".join(map(plain, blocks)) if blocks else plain(html)
        visual_basic = bool(re.search(r'_vb(?:net)?\.html?$', page.name, re.I))
        if visual_basic:
            # VB examples can call a Sub without parentheses and use apostrophe comments.
            source = re.sub(r'"(?:""|[^"\n])*"|' + "'" + r'[^\n]*',
                            lambda match: match[0] if match[0].startswith('"') else "", source)
            source = re.sub(r'\s+_\s*\n', ' ', source)
            source = re.sub(r'(\.' + re.escape(member) + r')[ \t]+(?![ \t(])([^\n]+)',
                            r'\1(\2)', source)
        code = Code(source)
        equivalents = {"true": "true", "false": "false", "nothing": "null"}
        result = []
        for _, name, args in code.calls():
            if name == member:
                values = [code.text(span) for span in args]
                if visual_basic:
                    values = [equivalents.get(value.lower(), value) for value in values]
                result.append((page.name, values))
        return result

    def read_page(page):
        return page, page.read_text(encoding="utf-8-sig", errors="replace")

    def page_texts():
        with ThreadPoolExecutor(max_workers=24) as pool:
            for start in range(0, len(pages), 96):
                yield from pool.map(read_page, pages[start:start + 96])

    for page, html in page_texts():
        _, owner, member = page.stem.split("~", 2)
        owner = owner.rsplit(".", 1)[-1]
        syntax = re.findall(r'\bid=["\']?Syntax_CS["\']?\s*[^>]*>.*?<pre\b[^>]*>(.*?)</pre>', html, re.I | re.S)
        if not syntax:
            continue
        description = {plain(key).strip(): plain(value) for key, value in re.findall(
            r'<dt\b[^>]*>(.*?)</dt>\s*<dd\b[^>]*>(.*?)</dd>', html, re.I | re.S)}
        remarks = plain(section(html, "remarksSection"))
        examples = section(html, "exampleSection")
        for block in syntax:
            signature = plain(block).strip()
            method = re.fullmatch(r'(.+?)\s+' + re.escape(member) + r'\s*\((.*)\)\s*;?', signature, re.S)
            if method:
                params = []
                for item in method[2].split(",") if method[2].strip() else []:
                    parameter = re.fullmatch(r'\s*(.+?)\s+(' + NAME + r')\s*(=.*)?\s*', item, re.S)
                    if not parameter:
                        break
                    kind, name, optional = parameter.groups()
                    note = description.get(name, "")
                    related = " ".join(line for line in re.split(r'[\n.;]', remarks) if re.search(r'\b' + name + r'\b', line))
                    domain = one_enum(kind) or one_enum(note) or (one_enum(related) if not re.search(ENUM, note) else None)
                    combined = bool(re.search(r'bit.?mask|bitwise|combination', note + " " + related, re.I))
                    params.append(dict(name=name, type=kind, enum=domain, mask=combined, optional=bool(optional)))
                else:
                    calls = []
                    for href in re.findall(r'href=["\']([^"\']+)["\']', examples, re.I):
                        name = unquote(href.split("#", 1)[0])
                        if re.search(r'(?:csharp|_cs|_vb(?:net)?)\.html?$', name, re.I) and Path(name).name == name and (folder / name).is_file():
                            calls.extend(example(folder / name, member))
                    if "<pre" in examples.lower():
                        code = Code(plain(examples))
                        calls.extend((page.name, [code.text(span) for span in args]) for _, name, args in code.calls() if name == member)
                    methods[member].append(dict(owner=owner, page=page.name, returns=method[1], params=params, examples=calls))
            prop = re.match(r'(.+?)\s+' + re.escape(member) + r'\s*\{', signature)
            if prop:
                note = re.search(r'<h4\b[^>]*>\s*Property Value\s*</h4>(.*?)(?=</div>|<h4|\Z)', html, re.I | re.S)
                kind = prop[1].strip()
                domain = one_enum(kind) or (one_enum(plain(note[1])) if note else None)
                properties[owner, member] = dict(type=kind, enum=domain, page=page.name)
    if not methods or not properties:
        raise ValueError(f"No C# API method/property signatures in {folder}")
    write_json(cache, dict(source=stamp, methods=methods,
                           properties=[(owner, member, prop) for (owner, member), prop in properties.items()]))
    return methods, properties


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as stream:
        temporary = Path(stream.name)
        json.dump(value, stream, indent=2, sort_keys=True)
        stream.write("\n")
    try:
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def vendor_enums(dll, cache):
    stamp = [str(dll), dll.stat().st_size, dll.stat().st_mtime_ns]
    if cache.is_file():
        try:
            data = json.loads(cache.read_text(encoding="utf-8"))
            if data["source"] == stamp and data["enums"]:
                return data["enums"]
        except (OSError, ValueError, KeyError):
            pass
    command = """
$ErrorActionPreference = 'Stop'
$assembly = [Reflection.Assembly]::LoadFrom($env:KIT_PREFLIGHT_SWCONST_FILE)
$result = @{}
foreach ($type in $assembly.GetTypes()) {
    if (!$type.IsEnum) { continue }
    $members = @{}
    foreach ($field in $type.GetFields([Reflection.BindingFlags]'Public,Static')) {
        $members[$field.Name] = $field.GetRawConstantValue()
    }
    $result[$type.Name] = @{
        members = $members
        flags = $type.IsDefined([FlagsAttribute], $false)
    }
}
ConvertTo-Json -InputObject $result -Depth 4 -Compress
"""
    result = subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", command],
                            env=dict(os.environ, KIT_PREFLIGHT_SWCONST_FILE=str(dll)), capture_output=True, check=True)
    enums = json.loads(result.stdout)
    if not enums:
        raise ValueError(f"No enums reflected from {dll}")
    write_json(cache, dict(source=stamp, enums=enums))
    return enums


def enum_valid(enum, value, mask_option=False):
    values = enum["members"].values()
    if value in values:
        return True
    if (enum["flags"] or mask_option) and value >= 0:
        mask = 0
        for flag in values:
            if flag > 0:
                mask |= flag
        return value & ~mask == 0
    return False


def expected_values(name, enums):
    return {key: value for key, value in sorted(enums[name]["members"].items(), key=lambda item: (item[1], item[0]))}


def functions(code):
    p = code.parts
    for i, word in enumerate(p):
        if word != "(" or i not in code.matches or i < 2:
            continue
        end = code.matches[i]
        if end + 1 >= len(p) or p[end + 1] != "{" or end + 1 not in code.matches:
            continue
        name, result = p[i - 1], p[i - 2]
        if re.fullmatch(NAME, name) and (re.fullmatch(NAME, result) or result in (">", "]")) and result not in ("else", "return", "throw"):
            yield name, i, end + 1, code.matches[end + 1]


def same_type(left, right):
    left, right = left.rsplit(".", 1)[-1], right.rsplit(".", 1)[-1]
    return left == right or left.removeprefix("I") == right.removeprefix("I")


def api_methods(methods, member, owner):
    return [method for method in methods.get(member, ()) if same_type(owner, method["owner"])] if owner else []


def api_property(properties, owner, member):
    if not owner:
        return None
    return properties.get((owner, member)) or properties.get(("I" + owner, member)) or (
        properties.get((owner[1:], member)) if owner.startswith("I") else None)


class Bindings:
    def __init__(self, code, bindings, methods, properties):
        self.code, self.bindings, self.methods, self.properties = code, bindings, methods, properties

    def ending(self, i):
        p = self.code.parts
        if i < 0:
            return None
        if p[i] == ")" and i in self.code.matches:
            start = self.code.matches[i]
            if start >= 2 and p[start - 2] in (".", "?."):
                member = p[start - 1]
                owner = self.ending(start - 3)
                types = {m["returns"] for m in api_methods(self.methods, member, owner)}
                return next(iter(types)) if len(types) == 1 else None
            if start >= 1 and p[start - 1] == ">" and start - 1 in self.code.matches:
                generic_start = self.code.matches[start - 1]
                helper = p[generic_start - 1]
                if helper == "Cast":
                    return p[start - 2] + "[]"
                if helper == "NativeCast":
                    return p[start - 2]
                return None
            if start >= 1 and re.fullmatch(NAME, p[start - 1]):
                return None
            if start + 3 <= i and p[start + 1] == "(" and p[start + 3] == ")":
                return p[start + 2]
            return self.ending(i - 1)
        if p[i] == "]" and i in self.code.matches:
            kind = self.ending(self.code.matches[i] - 1)
            return kind.removesuffix("[]") if kind and kind.endswith("[]") else None
        if i >= 2 and p[i - 1] in (".", "?."):
            prop = api_property(self.properties, self.ending(i - 2), p[i])
            return prop["type"] if prop else None
        return self.bindings.get(p[i])

    def expression(self, start, end):
        p = self.code.parts
        if start < end and p[start] == "(" and self.code.matches.get(start) == start + 2 and start + 3 < end:
            return p[start + 1]
        if end - start >= 3 and p[end - 2] == "as":
            return p[end - 1]
        return self.ending(end - 1)

    def enum_property(self, start, end, aliases):
        p = self.code.parts
        if end - start == 1:
            return aliases.get(p[start])
        if end - start >= 3 and p[end - 2] in (".", "?."):
            prop = api_property(self.properties, self.ending(end - 3), p[end - 1])
            return prop if prop and prop["enum"] else None
        if end - start >= 4 and p[start:start + 3] in (["(", "int", ")"], ["(", "short", ")"]):
            return self.enum_property(start + 3, end, aliases)
        return None

def read_source(path):
    return path.read_text(encoding="utf-8-sig")


def definition_commits(code, calls):
    p = code.parts
    commits = defaultdict(list)
    for i, member, spans in calls:
        if member in ("CreateFeature", "ModifyDefinition") and spans:
            receiver = code.text(spans[0])
            if re.fullmatch(NAME, receiver):
                commits[receiver].append((i, member))
    edits = {}
    for i, word in enumerate(p):
        if word != "EditDefinition" or p[i + 1:i + 2] != ["<"]:
            continue
        end = code.matches.get(i + 1)
        if end != i + 3 or p[end + 1:end + 2] != ["("]:
            continue
        spans = code.arguments(end + 1)
        if len(spans) < 8:
            continue
        start, stop = spans[5]
        if p[start + 1:start + 2] == ["=>"]:
            for position in range(start + 2, stop):
                edits[position] = (p[start], p[i + 2])
    return commits, edits


def scan_csharp(path, methods, properties, enums, emit, readings):
    code = Code(read_source(path))
    p = code.parts
    scopes = list(functions(code))
    calls = list(code.calls())
    commits, edits = definition_commits(code, calls)
    fields = {p[i + 1]: token for i, token in enumerate(p[:-2])
              if re.fullmatch(r'I[A-Z]\w+', token) and re.fullmatch(NAME, p[i + 1])
              and p[i + 2] == ';' and not any(first < i < end for _, first, _, end in scopes)}
    rows = {}
    local = None
    scope_for = {}
    for scope in scopes:
        _, start, body, end = scope
        for i in range(start, end):
            scope_for[i] = scope
    calls_by_pos = {i: (member, spans) for i, member, spans in calls}
    for i, word in enumerate(p):
        scope = scope_for.get(i)
        if scope != local or i == 0:
            local = scope
            variables, aliases, row_variables, fresh = dict(fields), {}, {}, set()
            binder = Bindings(code, variables, methods, properties)
        name = scope[0] if scope else None
        if (word == "string" or re.fullmatch(r'I[A-Z]\w+', word)) and i + 2 < len(p) and re.fullmatch(NAME, p[i + 1]) and p[i + 2] in ("=", ";", ",", ")", "in"):
            variables[p[i + 1]] = word
        if (word in ("var", "int", "short", "object") or re.fullmatch(r'I[A-Z]\w+', word)) and p[i + 2:i + 3] == ["="]:
            end = i + 3
            while end < len(p) and p[end] not in (";", ",", "}"):
                end = max(end, code.matches.get(end, end)) + 1
            kind = binder.expression(i + 3, end)
            if kind:
                variables[p[i + 1]] = kind
            prop = binder.enum_property(i + 3, end, aliases)
            if prop:
                aliases[p[i + 1]] = prop
            if p[i + 3:i + 5] == ["Row", "("]:
                row_variables[p[i + 1]] = i + 4
        if scope and re.fullmatch(NAME, word) and p[i + 1:i + 2] == ["="] and p[i - 1] != ".":
            end = i + 2
            while end < scope[3] and p[end] not in (";", ",", "}"):
                end = max(end, code.matches.get(end, end)) + 1
            expression = p[i + 2:end]
            created = any(expression[offset:offset + 3] == [".", "CreateDefinition", "("]
                          for offset in range(len(expression)))
            alias = len(expression) in (1, 3) and expression[0] in fresh and expression[1:2] in ([], ["as"])
            if created or alias:
                fresh.add(word)
            else:
                fresh.discard(word)
        if i in calls_by_pos:
            member, spans = calls_by_pos[i]
            owner = binder.ending(i - 2)
            candidates = api_methods(methods, member, owner)
            if not candidates and not owner and member in methods:
                options = methods[member]
                owners = {item["owner"].removeprefix("I") for item in options}
                # An unresolved receiver can share its name with a repository or framework member.
                if len(owners) == 1 and not re.fullmatch(r'Get|Set|Add|Remove|Clear|Select|Save|Open|Close|Create|Item|Insert|Equals|GetType|ToString', member):
                    candidates = options
            if candidates:
                check_call(path, code, i, name, spans, candidates, enums, bool(owner), emit)
        if scope and i >= 2 and p[i - 1] == "." and p[i + 1:i + 2] in (["="], ["+="], ["-="], ["*="], ["/="]):
            receiver = p[i - 2]
            edit_receiver, edit_owner = edits.get(i, (None, None))
            owner = edit_owner if receiver == edit_receiver else binder.ending(i - 2)
            destination = "CreateFeature" if receiver in fresh else "ModifyDefinition"
            committed = any(i < position < scope[3] and member == destination
                            for position, member in commits[receiver])
            if (owner and re.search(r'FeatureData\d*$', owner) and receiver != edit_receiver
                    and not committed):
                prop = api_property(properties, owner, word)
                docs = methods.get("ModifyDefinition", ())
                emit(path, code.lines[i], name, "warning", "definition-without-modify", f"{owner}.{word}",
                     f"{destination} for this definition or EditDefinition for an existing feature",
                     [prop["page"]] if prop else [m["page"] for m in docs])
        if i >= 1 and p[i - 1] == "Row" and word == "(":
            spans = code.arguments(i)
            rows.setdefault(i, ((), spans))
        if word == "=" and i >= 4 and p[i - 1] == "]" and i - 1 in code.matches:
            start = code.matches[i - 1]
            if start == i - 3 and re.fullmatch(STRING, p[i - 2]):
                key = p[i - 2][1:-1]
                end = i + 1
                while end < len(p) and p[end] not in (";", "}"):
                    end = max(end, code.matches.get(end, end)) + 1
                prop = binder.enum_property(i + 1, end, aliases)
                if prop:
                    readings.append((path, name, (key,), prop))
                row = row_variables.get(p[i + 1]) if i + 2 == end else i + 2 if p[i + 1:i + 3] == ["Row", "("] else None
                if row is not None:
                    rows[row] = ((key,), code.arguments(row))
                    if row < i:
                        add_row(path, name, rows, row, binder, aliases, readings)
        if i in rows:
            add_row(path, name, rows, i, binder, aliases, readings)


def add_row(path, name, rows, i, binder, aliases, readings):
    code = binder.code
    lead, spans = rows[i]
    for key_span, value_span in zip(spans[::2], spans[1::2]):
        key = code.text(key_span)
        if re.fullmatch(STRING, key):
            prop = binder.enum_property(*value_span, aliases)
            if prop:
                readings.append((path, name, (*lead, key[1:-1]), prop))


def check_call(path, code, i, name, spans, candidates, enums, typed, emit):
    member = code.parts[i]
    pages = sorted({m["page"] for m in candidates})
    overloads = [m for m in candidates if sum(not p["optional"] for p in m["params"]) <= len(spans) <= len(m["params"])]
    if not overloads:
        counts = sorted({count for m in candidates for count in range(sum(not p["optional"] for p in m["params"]), len(m["params"]) + 1)})
        emit(path, code.lines[i], name, "error" if typed else "warning", "argument-count",
             len(spans), counts, pages, member=member)
        return
    args = [code.text(span) for span in spans]
    positional = []
    for method in overloads:
        params = method["params"]
        by_name = {p["name"]: slot for slot, p in enumerate(params)}
        ordered = [None] * len(params)
        for slot, (start, end) in enumerate(spans):
            if end - start >= 3 and code.parts[start + 1] == ":":
                slot = by_name.get(code.parts[start], -1)
                start += 2
            if slot >= 0:
                ordered[slot] = code.text((start, end))
        positional.append((method, ordered))
    for index, value in enumerate(args):
        start, end = spans[index]
        named = end - start >= 3 and code.parts[start + 1] == ":"
        raw = code.text((start + 2, end)) if named else value
        raw = re.sub(r'^\((?:s?byte|u?short|u?int|u?long|sw\w+_e)\)', '', raw)
        params = [next((p for p in m["params"] if p["name"] == code.parts[start]), None)
                  if named else m["params"][index] for m in overloads]
        if any(p is None for p in params):
            continue
        domains = {p["enum"] for p in params}
        number = integer(raw)
        literal_domains = []
        for (method, ordered), parameter in zip(positional, params):
            key = (method["owner"], member, parameter["name"])
            domain = LITERAL_DOMAINS.get(key)
            if key in REFLECTED_DOMAINS:
                domain = set(enums[REFLECTED_DOMAINS[key]]["members"].values())
            literal_domains.append(domain)
        actual = literal(raw, enums)
        if actual is not None and actual[0] == "number" and typed and all(domain is not None for domain in literal_domains):
            if all(actual[1] not in domain for domain in literal_domains):
                emit(path, code.lines[i], name, "error", "argument-domain", raw if number is None else number,
                     sorted(set().union(*literal_domains)), pages, member=member, parameter=params[0]["name"])
        if number is not None and len(domains) == 1:
            enum = next(iter(domains))
            if enum not in enums:
                continue
            flags = list(enums[enum]["members"].values())
            mask = all(p["mask"] for p in params) or (
                len(flags) > 1 and all(flag > 0 and flag & (flag - 1) == 0 for flag in flags)
            )
            example_value = any(
                integer(sample[slot]) == number
                for (method, _), parameter in zip(positional, params)
                for slot, documented in enumerate(method["params"]) if documented == parameter
                for _, sample in method["examples"] if len(sample) == len(method["params"])
            )
            if not enum_valid(enums[enum], number, mask) and not example_value:
                emit(path, code.lines[i], name, "error" if typed else "warning", "argument-enum", number,
                     expected_values(enum, enums), pages, member=member, parameter=params[0]["name"], enum=enum)
    for index in range(len(overloads[0]["params"])):
        samples = []
        for method, ordered in positional:
            if index >= len(ordered) or not ordered[index]:
                continue
            actual = literal(ordered[index], enums)
            if actual is None:
                continue
            key = (method["owner"], member, method["params"][index]["name"])
            domain = LITERAL_DOMAINS.get(key) or EXAMPLE_DOMAINS.get(key)
            if key in REFLECTED_DOMAINS:
                domain = set(enums[REFLECTED_DOMAINS[key]]["members"].values())
            if typed and key in ARBITRARY_EXAMPLES:
                continue
            if typed and domain is not None and actual[0] == "number" and (
                    key in LITERAL_DOMAINS or key in REFLECTED_DOMAINS or actual[1] in domain):
                continue
            for example_page, example in method["examples"]:
                if len(example) == len(method["params"]):
                    expected = literal(example[index], enums)
                    if expected and actual[0] == expected[0]:
                        samples.append((actual, expected, ordered[index], example[index], example_page, method))
        if samples and all(actual != expected for actual, expected, *_ in samples):
            _, _, actual, _, _, method = samples[0]
            emit(path, code.lines[i], name, "warning", "example-literal", actual, sorted({s[3] for s in samples}),
                 sorted({s[4] for s in samples} | {s[5]["page"] for s in samples}), member=member,
                 parameter=method["params"][index]["name"])


def recipe_index(sources):
    from CaptureTools.Catalogue.Recipes.RecipeRegistry import KRecipeBuilders

    registry = {name: desc for name, desc in KRecipeBuilders.items() if "solidworks" in desc["applications"]}
    operations = {desc["operation"] for desc in registry.values()}
    path_recipes, consumers, method_recipes = {}, defaultdict(set), defaultdict(set)
    for path in sources:
        source = read_source(path)
        code = Code(source)
        methods = list(functions(code))
        own = {value for value in re.findall(r'"([^"]+)"', source) if value in registry}
        kinds = set()
        for name, _, start, end in methods:
            body = code.parts[start:end]
            if re.fullmatch(r'Is\w+Program', name):
                kinds.update(word[1:-1] for word in body if word.startswith('"') and word[1:-1] in operations)

        kind_recipes = {key for key, desc in registry.items() if desc["operation"] in kinds}
        path_recipes[path] = kind_recipes or own
        for name, _, start, end in methods:
            stem = name.removesuffix("Program")
            snake = re.sub(r'(?<!^)(?=[A-Z])', '_', stem).lower()
            direct = {key for key, desc in registry.items()
                      if desc["operation"] == snake or desc["operation"] == snake.removesuffix("_program")}
            method_recipes[path, name].update(direct or path_recipes[path])
            for i in range(start + 1, end - 1):
                if code.parts[i + 1] == "(" and code.parts[i - 1] not in (".", "?.", "new"):
                    consumers[code.parts[i]].add((path, name))
    changed = True
    while changed:
        changed = False
        for (path, name), recipes in method_recipes.items():
            if path_recipes[path] or not name:
                continue
            inherited = {key for caller in consumers[name] for key in method_recipes.get(caller, ())}
            if inherited - recipes:
                recipes.update(inherited)
                changed = True
    for path in sources:
        if path.name in ("BuildProgram.cs", "SolidWorksCapture.cs"):
            for name in ("BuildProgram", "Units"):
                method_recipes[path, name].update(registry)
    return registry, path_recipes, method_recipes


def subkey(node):
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    return None


def measurement_path(node, paths):
    if isinstance(node, ast.Name):
        return paths.get(node.id, ())
    if isinstance(node, ast.Subscript):
        base = measurement_path(node.value, paths)
        key = subkey(node.slice)
        return (*base, key) if key else base
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "get" and node.args:
        key = subkey(node.args[0])
        if key:
            return (*measurement_path(node.func.value, paths), key)
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.args:
        if node.func.id in ("iter", "enumerate", "int", "list", "tuple"):
            return measurement_path(node.args[0], paths)
        if node.func.id == "next" and isinstance(node.args[0], ast.GeneratorExp):
            gen = node.args[0]
            if len(gen.generators) == 1 and isinstance(gen.elt, ast.Name) and isinstance(gen.generators[0].target, ast.Name) and gen.elt.id == gen.generators[0].target.id:
                return measurement_path(gen.generators[0].iter, paths)
    return ()


def comparison_int(node):
    if isinstance(node, ast.Constant) and type(node.value) is int:
        return node.value
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
        value = comparison_int(node.operand)
        if value is not None:
            return -value if isinstance(node.op, ast.USub) else value
    return None


class Checker(ast.NodeVisitor):
    def __init__(self, path, by_key, enums, path_recipes, emit):
        self.file, self.by_key, self.enums, self.path_recipes, self.emit = path, by_key, enums, path_recipes, emit
        self.paths = {}

    def visit_FunctionDef(self, node):
        previous, self.paths = self.paths, {}
        for statement in node.body:
            self.visit(statement)
        self.paths = previous

    def assign(self, target, source):
        if isinstance(target, ast.Name):
            self.paths[target.id] = measurement_path(source, self.paths)

    def visit_Assign(self, node):
        self.visit(node.value)
        for target in node.targets:
            self.assign(target, node.value)

    def visit_For(self, node):
        previous = self.paths.copy()
        self.assign(node.target, node.iter)
        self.generic_visit(node)
        self.paths = previous

    def visit_GeneratorExp(self, node):
        previous = self.paths.copy()
        for gen in node.generators:
            self.visit(gen.iter)
            self.assign(gen.target, gen.iter)
            for condition in gen.ifs:
                self.visit(condition)
        self.visit(node.elt)
        self.paths = previous

    visit_ListComp = visit_SetComp = visit_GeneratorExp

    def visit_Compare(self, node):
        left = node.left
        for op, right in zip(node.ops, node.comparators):
            if isinstance(op, (ast.Eq, ast.NotEq, ast.Is, ast.IsNot)):
                self.check(left, right, node.lineno)
                self.check(right, left, node.lineno)
            elif isinstance(op, (ast.In, ast.NotIn)) and isinstance(right, (ast.Tuple, ast.List, ast.Set)):
                for value in right.elts:
                    self.check(left, value, node.lineno)
            left = right
        self.generic_visit(node)

    def check(self, key_node, value_node, line):
        value = comparison_int(value_node)
        keys = measurement_path(key_node, self.paths)
        if value is None or not keys:
            return
        candidates = [item for item in self.by_key[keys[-1]] if len(item[2]) <= len(keys) and keys[-len(item[2]):] == item[2]]
        if not candidates:
            return
        family = re.sub(r"^Check", "", self.file.stem)
        local = [item for item in candidates if item[0].stem.removesuffix("Program") == family
                 or (item[1] or "").startswith(family) and item[2][-1] == keys[-1]]
        candidates = local or [item for item in candidates if len(item[2]) > 1 or len(keys) == 1]
        if not candidates:
            return
        width = max(len(item[2]) for item in candidates)
        candidates = [item for item in candidates if len(item[2]) == width]
        domains = {item[3]["enum"] for item in candidates}
        if len(domains) != 1:
            return
        enum = next(iter(domains))
        if enum in self.enums and not enum_valid(self.enums[enum], value):
            recipes = {key for item in candidates for key in self.path_recipes[item[0]]}
            self.emit(self.file, line, None, "error", "checker-enum", value, expected_values(enum, self.enums),
                      sorted({item[3]["page"] for item in candidates}), recipes=recipes, enum=enum, measurement=".".join(keys))


def check_insert_recipes(methods, properties, enums, emit):
    from CaptureTools.Catalogue.Recipes.FeatureInsertRecipes import INSERT_BUILDERS, SOURCE
    from CaptureTools.Catalogue.SolidWorks.ValidateSolid import ValidateSolid

    sources = SOURCE.read_text(encoding="utf-8-sig").splitlines()
    for recipe, builder in INSERT_BUILDERS.items():
        spec = builder["insert"]
        line = next(i for i, text in enumerate(sources, 1) if json.dumps(recipe) in text)
        program = ValidateSolid(dict(recipe=recipe))["options"]["program"]
        arguments = program["operation"]["arguments"]
        candidates = [m for m in api_methods(methods, spec["member"], spec["owner"])
                      if {p["name"] for p in m["params"]} == set(arguments)]
        def error(issue, actual, expected, pages=()):
            emit(SOURCE, line, spec["member"], "error", "insert-" + issue, actual, expected,
                 list(pages), recipes={recipe})
        if len(candidates) != 1:
            error("signature", list(arguments), "one documented named signature",
                  [m["page"] for m in api_methods(methods, spec["member"], spec["owner"])])
            continue
        method = candidates[0]
        if method["returns"].removeprefix("System.") not in ("void", "Feature", "IFeature", "object"):
            error("return", method["returns"], "Feature, COM object or void", [method["page"]])
        for parameter in method["params"]:
            value = arguments[parameter["name"]]
            kind = parameter["type"].removeprefix("System.")
            allowed = {"bool": (bool,), "string": (str,), "int": (int,), "double": (float, int)}
            if (kind in allowed and type(value) not in allowed[kind]) or (kind not in allowed and value is not None):
                error("argument-type", [parameter["name"], value], kind, [method["page"]])
            domain = parameter["enum"]
            if type(value) is int and kind == "int" and domain in enums:
                samples = [integer(sample[slot]) for _, sample in method["examples"]
                           if len(sample) == len(method["params"])
                           for slot, documented in enumerate(method["params"]) if documented == parameter]
                if not enum_valid(enums[domain], value, parameter["mask"]) and value not in samples:
                    error("argument-enum", [parameter["name"], value], expected_values(domain, enums), [method["page"]])
        controlled = {item["property"] for item in spec["controls"].values()}
        for name, argument in spec["readback"].items():
            prop = api_property(properties, spec["definition"], name)
            if prop is None or isinstance(argument, str) and argument not in arguments:
                error("readback", [spec["definition"], name, argument], "documented property and configured argument")
                continue
            kind = prop["type"].removeprefix("System.")
            value = arguments[argument] if isinstance(argument, str) else argument
            if type(value) not in allowed.get(kind, ()):
                error("readback-type", [name, value], kind, [prop["page"]])
            if name in controlled and kind != "double":
                error("control", [name, kind], "double", [prop["page"]])
        for name, control in spec["controls"].items():
            argument = spec["readback"].get(control["property"])
            if spec["arguments"].get(argument) != "$" + name:
                error("binding", name, "same control in insert and editable readback")
        if controlled:
            for name in ("AccessSelections", "ReleaseSelectionAccess"):
                if not api_methods(methods, name, spec["definition"]):
                    error("edit-access", [spec["definition"], name], "documented selection lifecycle")


def run(docs, dll, output):
    enums = vendor_enums(dll, HERE / "PreflightEnums.json")
    methods, properties = vendor_docs(docs)
    programs = sorted((SW / "Programs").glob("*.cs"))
    sources = programs + sorted((HERE / "SolidWorksAuthoring").glob("*.cs"))
    if not programs:
        raise ValueError(f"No SolidWorks builder source files in {SW / 'Programs'}")
    registry, path_recipes, method_recipes = recipe_index(sources)
    readings, findings = [], []
    def emit(path, line, function, severity, issue, actual, expected, pages, recipes=None, **details):
        if recipes is None:
            recipes = method_recipes.get((path, function)) or path_recipes.get(path, set())
        findings.append(dict(file=path.relative_to(HERE.parents[2]).as_posix(), line=line, function=function,
                             severity=severity, **{"class": issue}, actual=actual, expected=expected,
                             doc_pages=pages, recipes=sorted(recipes),
                             builder=issue.startswith("insert-") or issue.startswith("argument-") and (
                                 path.parent == SW / "Programs" or path.name == "SolidWorksCapture.cs"
                             ) and not re.search(r"Measure|Reading|Readback", function or ""), **details))
    check_insert_recipes(methods, properties, enums, emit)
    for path in sources:
        scan_csharp(path, methods, properties, enums, emit, readings)
    by_key = defaultdict(list)
    for item in readings:
        by_key[item[2][-1]].append(item)
    checkers = sorted(HERE.rglob("Check*.py"))
    for path in checkers:
        Checker(path, by_key, enums, path_recipes, emit).visit(ast.parse(read_source(path), filename=str(path)))
    unique = {json.dumps(item, sort_keys=True): item for item in findings}
    findings = sorted(unique.values(), key=lambda item: (item["file"], item["line"], item["class"],
                                                          item.get("parameter", ""), item.get("measurement", "")))
    report = dict(counts=dict(errors=sum(f["severity"] == "error" for f in findings),
                              warnings=sum(f["severity"] == "warning" for f in findings)),
                  coverage=dict(recipes=len(registry), sources=len(sources), checkers=len(checkers),
                                methods=sum(map(len, methods.values())), properties=len(properties),
                                enum_types=len(enums), measurement_keys=len(by_key)),
                  findings=findings)
    write_json(output, report)
    return report


def add_reference_options(parser):
    parser.add_argument("--api-docs", type=Path, default=os.environ.get("KIT_SOLIDWORKS_API_DOCS"))
    parser.add_argument("--swconst", type=Path, default=os.environ.get("KIT_SOLIDWORKS_SWCONST"))


def references(docs, dll):
    if docs is None or not docs.is_dir():
        raise ValueError("Set --api-docs or KIT_SOLIDWORKS_API_DOCS to the extracted SolidWorks API help directory")
    if dll is None:
        candidates = [p for p in sorted(INSTALL.glob("SOLIDWORKS*/" + ENUM_DLL)) if p.is_file()]
        if candidates:
            dll = candidates[0]
    if dll is None or not dll.is_file():
        raise ValueError("Set --swconst or KIT_SOLIDWORKS_SWCONST to the SolidWorks.Interop.swconst.dll file")
    return docs.resolve(), dll.resolve()


def main():
    parser = argparse.ArgumentParser(description="Check SolidWorks capture sources against local API help and enums")
    add_reference_options(parser)
    parser.add_argument("--output", type=Path, default=HERE / "Preflight.json")
    args = parser.parse_args()
    try:
        report = run(*references(args.api_docs, args.swconst), args.output)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        print(f"Preflight could not run: {exc}", file=sys.stderr)
        return 2
    counts = report["counts"]
    print(f'{counts["errors"]} errors, {counts["warnings"]} warnings: {args.output}')
    return int(bool(counts["errors"]))


if __name__ == "__main__":
    sys.path.insert(0, str(HERE.parent))
    raise SystemExit(main())
