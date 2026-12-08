#!/usr/bin/env python3
"""Check an OpenAPI 3 spec for convention problems, or compare two specs for breaking changes.

Lint mode reports:
  - verbs in paths, non-kebab-case segments, trailing slashes
  - operations without operationId (or duplicated ones), without 4xx responses, or without security
  - error responses that use different schemas across the API
  - list endpoints that return a bare array or have no pagination parameter
  - POST that creates without 201, DELETE without 204/200
  - mixed field naming (camelCase and snake_case), money fields typed as float or string,
    time fields without format date-time, enums with mixed case
  - request bodies without a schema; create/payment endpoints without an Idempotency-Key

Breaking mode (--breaking OLD NEW) reports changes that break existing clients:
  removed paths or operations, removed response fields, changed field types or formats, enum values a
  request field no longer accepts, new required request fields or parameters, optional request fields that became required,
  removed success status codes, and security added to an operation that had none. New enum values in
  responses are reported as warnings (clients that switch on every value must handle them).

Usage:
    lint_openapi.py openapi.yaml
    lint_openapi.py --breaking old.yaml new.yaml
    lint_openapi.py --json openapi.yaml
YAML needs PyYAML (pip install pyyaml); JSON works with the standard library.
"""
import argparse
import json
import re
import sys

METHODS = ["get", "put", "post", "patch", "delete", "head", "options"]
VERBS = {"get", "create", "update", "delete", "remove", "add", "fetch", "list", "set", "make", "do", "save", "edit",
         "retrieve", "insert", "modify", "post", "put"}
MONEY = re.compile(r"(?i)(?:^|_)(?:amount|price|total|subtotal|fee|cost|balance|harga|nominal|discount)s?$|"
                   r"(?:Amount|Price|Total|Subtotal|Fee|Cost|Balance|Discount)s?$")
TIME = re.compile(r"(?:At|_at|Time|_time|Timestamp|_timestamp)$")
CAMEL = re.compile(r"^[a-z]+(?:[A-Z][a-z0-9]*)+$")
SNAKE = re.compile(r"^[a-z]+(?:_[a-z0-9]+)+$")
CREATE_OR_PAY = re.compile(r"(?i)order|payment|charge|checkout|transfer|refund|invoice|payout|message|send")


def load(path):
    text = open(path, encoding="utf-8").read()
    if path.endswith(".json"):
        return json.loads(text)
    try:
        import yaml
    except ImportError:
        sys.exit("PyYAML is needed for YAML specs: pip install pyyaml (or pass a JSON spec)")
    return yaml.safe_load(text)


class Spec:
    def __init__(self, doc):
        self.doc = doc or {}

    def resolve(self, node, depth=0):
        while isinstance(node, dict) and "$ref" in node and depth < 20:
            ref = node["$ref"]
            if not ref.startswith("#/"):
                return {}
            cur = self.doc
            for part in ref[2:].split("/"):
                cur = cur.get(part.replace("~1", "/").replace("~0", "~"), {}) if isinstance(cur, dict) else {}
            node, depth = cur, depth + 1
        return node if isinstance(node, dict) else {}

    def operations(self):
        for path, item in (self.doc.get("paths") or {}).items():
            item = self.resolve(item)
            shared = item.get("parameters", [])
            for m in METHODS:
                if m in item:
                    yield path, m, self.resolve(item[m]), shared

    def params(self, op, shared):
        out = {}
        for p in list(shared) + list(op.get("parameters", [])):
            p = self.resolve(p)
            if p.get("name"):
                out[(p.get("in"), p["name"].lower())] = p
        return out

    def json_schema(self, holder):
        holder = self.resolve(holder)
        content = holder.get("content") or {}
        for ctype, media in content.items():
            if "json" in ctype:
                return self.resolve((media or {}).get("schema") or {}), ctype
        return None, None

    def flatten(self, schema, prefix="", seen=None, out=None):
        """Map dotted field paths to their (resolved) schemas."""
        seen = seen or set()
        out = {} if out is None else out
        if isinstance(schema, dict) and "$ref" in schema:
            if schema["$ref"] in seen:
                return out
            seen = seen | {schema["$ref"]}
        s = self.resolve(schema)
        for key in ("allOf", "oneOf", "anyOf"):
            for sub in s.get(key, []) or []:
                self.flatten(sub, prefix, seen, out)
        types = s.get("type")
        if types == "array" or (isinstance(types, list) and "array" in types):
            self.flatten(s.get("items") or {}, prefix + "[]", seen, out)
        for name, sub in (s.get("properties") or {}).items():
            path = f"{prefix}.{name}" if prefix else name
            out[path] = self.resolve(sub)
            self.flatten(sub, path, seen, out)
        return out


def type_of(s):
    t = s.get("type")
    if isinstance(t, list):
        t = "|".join(sorted(x for x in t if x != "null"))
    return f"{t or ('object' if s.get('properties') else '?')}" + (f"({s['format']})" if s.get("format") else "")


def lint(spec):
    issues = []
    add = lambda sev, where, msg: issues.append({"severity": sev, "where": where, "message": msg})
    op_ids = {}
    error_schemas = {}
    names = {"camel": [], "snake": []}
    enums_case = {"upper": [], "lower": []}

    for path, method, op, shared in spec.operations():
        where = f"{method.upper()} {path}"
        segments = [s for s in path.split("/") if s and not s.startswith("{")]
        for seg in segments:
            head = (re.match(r"[a-z]+", seg) or re.match(r"[A-Za-z]+", seg)).group(0).lower() if re.match(r"[A-Za-z]", seg) else ""
            if head in VERBS:
                add("error", where, f"verb in path segment '{seg}': use a noun resource and the HTTP method")
            if re.search(r"[A-Z_]", seg.split(":")[0]):
                add("warning", where, f"path segment '{seg}' is not lowercase kebab-case")
        if path.endswith("/") and path != "/":
            add("warning", where, "trailing slash in path")
        oid = op.get("operationId")
        if not oid:
            add("warning", where, "no operationId (client generators need one)")
        elif oid in op_ids:
            add("error", where, f"operationId '{oid}' also used by {op_ids[oid]}")
        else:
            op_ids[oid] = where
        if "security" not in op and "security" not in spec.doc:
            add("warning", where, "no security requirement: say who may call it (use security: [] for public)")

        responses = {str(k): spec.resolve(v) for k, v in (op.get("responses") or {}).items()}
        codes = set(responses)
        if not any(c.startswith("4") or c == "default" for c in codes):
            add("warning", where, "no 4xx responses documented")
        for code, resp in responses.items():
            if code.startswith(("4", "5")) or code == "default":
                schema, _ = spec.json_schema(resp)
                raw = (resp.get("content") or {})
                media = next(iter(raw.values()), {}) if raw else {}
                ref = (media or {}).get("schema", {}).get("$ref") if isinstance((media or {}).get("schema"), dict) else None
                key = ref or (json.dumps(sorted(spec.flatten(schema)), sort_keys=True) if schema else None)
                if key:
                    error_schemas.setdefault(key, []).append(f"{where} {code}")

        params = spec.params(op, shared)
        ok = next((responses[c] for c in sorted(codes) if c.startswith("2")), None)
        body_schema, _ = spec.json_schema(ok) if ok else (None, None)
        if method == "get" and body_schema is not None:
            if body_schema.get("type") == "array":
                add("error", where, "returns a bare array: wrap it ({\"data\": [...]}) so pagination and metadata can be added")
            single = path.rstrip("/").endswith("}")
            is_list = body_schema.get("type") == "array" or (not single and any(
                k in ("data", "items", "results") and v.get("type") == "array"
                for k, v in spec.flatten(body_schema).items() if "." not in k))
            if is_list and not any(n in ("limit", "cursor", "page", "pagesize", "page_size", "per_page", "offset",
                                         "page[size]", "after", "before") for _, n in params):
                add("warning", where, "list endpoint without pagination parameters")
        if method == "post" and "201" not in codes and "202" not in codes and not re.search(r"[:/](search|query|login|verify|cancel|confirm)", path):
            add("warning", where, "POST without 201 (created) or 202 (accepted): fine for actions, not for creates")
        if method == "delete" and not ({"204", "200", "202"} & codes):
            add("warning", where, "DELETE without 204/200/202")
        if method in ("post", "put", "patch"):
            rb = spec.resolve(op.get("requestBody") or {})
            if not rb and method != "post":
                add("warning", where, "no request body documented")
            elif rb:
                rschema, _ = spec.json_schema(rb)
                if rschema is None and not (rb.get("content") or {}):
                    add("warning", where, "request body has no schema")
            if method == "post" and CREATE_OR_PAY.search(path) and ("header", "idempotency-key") not in params:
                add("warning", where, "creates orders/payments/messages without an Idempotency-Key header: retries can double it")

        schemas = []
        if body_schema:
            schemas.append(body_schema)
        rb = spec.resolve(op.get("requestBody") or {})
        if rb:
            s, _ = spec.json_schema(rb)
            if s:
                schemas.append(s)
        for s in schemas:
            for fpath, fs in spec.flatten(s).items():
                name = fpath.split(".")[-1].replace("[]", "")
                if CAMEL.match(name):
                    names["camel"].append(name)
                elif SNAKE.match(name):
                    names["snake"].append(name)
                t = fs.get("type")
                if MONEY.search(name) and t in ("number", "string") and fs.get("format") not in ("decimal",):
                    add("warning", f"{where} field '{fpath}'", f"money typed as {t}: use an integer amount in the smallest unit plus a currency")
                if TIME.search(name) and t == "string" and fs.get("format") not in ("date-time", "date"):
                    add("warning", f"{where} field '{fpath}'", "time field without format: date-time")
                for v in fs.get("enum") or []:
                    if isinstance(v, str) and v.isalpha() is False and not v.replace("_", "").isalnum():
                        continue
                    if isinstance(v, str) and v.upper() == v and v.lower() != v:
                        enums_case["upper"].append(v)
                    elif isinstance(v, str) and v.lower() == v and v.upper() != v:
                        enums_case["lower"].append(v)

    seen, unique = set(), []
    for i in issues:
        k = (i["where"], i["message"])
        if k not in seen:
            seen.add(k)
            unique.append(i)
    issues[:] = unique
    if len(error_schemas) > 1:
        shapes = "; ".join(f"{len(v)} use {k if k.startswith('#') else 'an inline shape'}" for k, v in error_schemas.items())
        add("error", "errors", f"error responses use {len(error_schemas)} different shapes ({shapes}): use one")
    if names["camel"] and names["snake"]:
        add("error", "fields", f"mixed field naming: camelCase ({', '.join(sorted(set(names['camel']))[:4])}) and "
                               f"snake_case ({', '.join(sorted(set(names['snake']))[:4])})")
    if enums_case["upper"] and enums_case["lower"]:
        add("warning", "enums", f"enum values mix UPPER ({', '.join(sorted(set(enums_case['upper']))[:3])}) and "
                                f"lower ({', '.join(sorted(set(enums_case['lower']))[:3])}) case")
    return issues


def breaking(old, new):
    out = []
    add = lambda where, msg: out.append({"severity": "breaking", "where": where, "message": msg})
    new_ops = {(p, m): (op, sh) for p, m, op, sh in new.operations()}
    for path, method, op, shared in old.operations():
        where = f"{method.upper()} {path}"
        if (path, method) not in new_ops:
            add(where, "operation removed")
            continue
        nop, nshared = new_ops[(path, method)]
        if not op.get("security") and not old.doc.get("security") and (nop.get("security") or new.doc.get("security")):
            add(where, "security added to an operation that was public")
        op_params, nparams = old.params(op, shared), new.params(nop, nshared)
        for key, p in nparams.items():
            if p.get("required") and (key not in op_params or not op_params[key].get("required")):
                add(where, f"{key[0]} parameter '{p['name']}' is now required")
        for key, p in op_params.items():
            if key not in nparams and key[0] == "path":
                add(where, f"path parameter '{p['name']}' removed")
        # request body: new required fields, type changes
        ors, _ = old.json_schema(old.resolve(op.get("requestBody") or {})) if op.get("requestBody") else (None, None)
        nrs, _ = new.json_schema(new.resolve(nop.get("requestBody") or {})) if nop.get("requestBody") else (None, None)
        if nrs is not None:
            of, nf = old.flatten(ors or {}), new.flatten(nrs)
            oreq = required_paths(old, ors or {})
            for f in required_paths(new, nrs) - oreq:
                add(where, f"request field '{f}' is now required" if f in of else f"new required request field '{f}'")
            for f, s in nf.items():
                if f in of and type_of(of[f]) != type_of(s) and "?" not in (type_of(of[f]), type_of(s)):
                    add(where, f"request field '{f}' changed type {type_of(of[f])} -> {type_of(s)}")
                if f in of and of[f].get("enum") is not None and s.get("enum") is not None:
                    gone = set(of[f]["enum"]) - set(s["enum"])
                    if gone:
                        add(where, f"request field '{f}' no longer accepts {sorted(gone)}")
        # responses
        ocodes = {str(c) for c in (op.get("responses") or {})}
        ncodes = {str(c) for c in (nop.get("responses") or {})}
        for c in sorted(ocodes - ncodes):
            if c.startswith("2"):
                add(where, f"success response {c} removed")
        for c in sorted(ocodes & ncodes):
            if not c.startswith("2"):
                continue
            os_, _ = old.json_schema(old.resolve(op["responses"][c] if c in op["responses"] else op["responses"][int(c)]))
            ns_, _ = new.json_schema(new.resolve(nop["responses"][c] if c in nop["responses"] else nop["responses"][int(c)]))
            if os_ is None or ns_ is None:
                continue
            of, nf = old.flatten(os_), new.flatten(ns_)
            for f, s in of.items():
                if f not in nf:
                    parent = f.rsplit(".", 1)[0] if "." in f else None
                    if parent and parent not in nf and parent in of:
                        continue  # reported on the parent
                    add(where, f"response field '{f}' removed or renamed")
                    continue
                if type_of(s) != type_of(nf[f]) and "?" not in (type_of(s), type_of(nf[f])):
                    add(where, f"response field '{f}' changed type {type_of(s)} -> {type_of(nf[f])}")
            for f, s in of.items():
                if f in nf and s.get("enum") is not None and nf[f].get("enum") is not None:
                    added = set(nf[f]["enum"]) - set(s["enum"])
                    if added:
                        out.append({"severity": "warning", "where": where,
                                    "message": f"new enum value(s) {sorted(added)} in response field '{f}': "
                                               f"clients that switch on every value must handle them"})
    return out


def required_paths(spec, schema, prefix=""):
    s = spec.resolve(schema)
    req = set()
    for name in s.get("required") or []:
        req.add(f"{prefix}.{name}" if prefix else name)
    for key in ("allOf",):
        for sub in s.get(key, []) or []:
            req |= required_paths(spec, sub, prefix)
    for name, sub in (s.get("properties") or {}).items():
        if name in (s.get("required") or []):
            req |= required_paths(spec, sub, f"{prefix}.{name}" if prefix else name)
    return req


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("spec", nargs="?")
    ap.add_argument("--breaking", nargs=2, metavar=("OLD", "NEW"))
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    if a.breaking:
        issues = breaking(Spec(load(a.breaking[0])), Spec(load(a.breaking[1])))
        title = f"Breaking changes from {a.breaking[0]} to {a.breaking[1]}"
    elif a.spec:
        issues = lint(Spec(load(a.spec)))
        title = f"Checked {a.spec}"
    else:
        ap.error("give a spec, or --breaking OLD NEW")
    if a.json:
        print(json.dumps(issues, indent=2))
    else:
        print(title)
        if not issues:
            print("  nothing found" + (": additive changes only" if a.breaking else ""))
        for i in issues:
            print(f"  [{i['severity']}] {i['where']}: {i['message']}")
    return 1 if any(i["severity"] in ("error", "breaking") for i in issues) else 0


if __name__ == "__main__":
    sys.exit(main())
