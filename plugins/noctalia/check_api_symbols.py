#!/usr/bin/env python3
"""Checa estaticamente se cada símbolo noctalia.*, layer.*, ui.* e cada prop ui usada
pelos .luau existe nas definições oficiais noctalia.d.luau (plugin_api 59, compatível com v5.8.0)
e, para noctalia.*/layer.*, também no fonte C++ da tag v5.8.0."""
import re, sys, pathlib

defs_path, src_root, *files = sys.argv[1:]
defs = pathlib.Path(defs_path).read_text()
src = pathlib.Path(src_root)

# membros declarados nas definições
declared = set(re.findall(r"^\s+([A-Za-z_]\w*)\s*[?]?:\s*\(", defs, re.M))
declared |= set(re.findall(r"^\s+([A-Za-z_]\w*)\s*:\s*[A-Z]\w+", defs, re.M))
ui_ctors = set(re.findall(r"^\s+([a-zA-Z]\w*):\s*\(props", defs, re.M))
# props: qualquer identificador seguido de ':' dentro dos tipos de props
props = set(re.findall(r"^\s+([A-Za-z_]\w*)\??:\s", defs, re.M))

cpp = ""
for p in (src / "src").rglob("*.cpp"):
    cpp += p.read_text(errors="ignore")

bad = 0
for f in files:
    text = pathlib.Path(f).read_text()
    text_nc = re.sub(r"--[^\n]*", "", text)
    for ns, name in sorted(set(re.findall(r"\b(noctalia|layer|ui)((?:\.[A-Za-z_]\w*)+)", text_nc))):
        parts = name.strip(".").split(".")
        sym = parts[-1]
        full = ns + name
        ok_def = sym in declared
        ok_cpp = True
        if ns in ("noctalia", "layer"):
            ok_cpp = ('"%s"' % sym) in cpp
        status = "ok" if ok_def and ok_cpp else "MISSING"
        if status != "ok":
            bad += 1
        print(f"{pathlib.Path(f).name}: {full}: defs={'yes' if ok_def else 'no'} cpp={'yes' if ok_cpp else 'no'} -> {status}")
    # props usadas em tabelas ui.xxx({ ... })
    for m in re.finditer(r"\bui\.([a-zA-Z]\w*)\(\s*\{", text_nc):
        ctor = m.group(1)
        i = m.end() - 1
        depth = 0
        j = i
        while j < len(text_nc):
            c = text_nc[j]
            if c == "{":
                depth += 1
            elif c == "}":
                depth -= 1
                if depth == 0:
                    break
            j += 1
        body = text_nc[i + 1 : j]
        # somente chaves no nível superior
        top = []
        d = 0
        k = 0
        cur = ""
        segs = []
        for c in body:
            if c in "{([":
                d += 1
            elif c in "})]":
                d -= 1
            if c == "," and d == 0:
                segs.append(cur); cur = ""
            else:
                cur += c
        segs.append(cur)
        for s in segs:
            mm = re.match(r"\s*([A-Za-z_]\w*)\s*=", s)
            if mm:
                top.append(mm.group(1))
        for prop in top:
            if prop not in props:
                bad += 1
                print(f"{pathlib.Path(f).name}: ui.{ctor} prop '{prop}' -> MISSING")
        if ctor not in ui_ctors and ctor not in declared:
            bad += 1
            print(f"{pathlib.Path(f).name}: ui.{ctor} -> MISSING ctor")
print("RESULT:", "OK" if bad == 0 else f"{bad} problema(s)")
sys.exit(1 if bad else 0)
