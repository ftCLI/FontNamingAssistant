import re,sys,pathlib
root=pathlib.Path(sys.argv[1])/"foundrytools_cli/lib"
HELP='''
def _lazy(mod, attr=None):
    import importlib
    if attr is None:
        class _M:
            def __getattr__(self, a):
                return getattr(importlib.import_module(mod), a)
        return _M()
    def _f(*a, **k):
        return getattr(importlib.import_module(mod), attr)(*a, **k)
    return _f
'''
targets={"core/glyphs.py":["defcon","cffsubr","ufo2ft"],"core/tables/cff_.py":["foundrytools_cli.lib.outlines"],
 "core/tables/glyf.py":["foundrytools_cli.lib.outlines"],"core/conversion.py":["foundrytools_cli.lib.outlines"]}
for f,pref in targets.items():
    p=root/f; s=p.read_text(); out=[]; done=False
    for line in s.splitlines():
        m=re.match(r"^from (\S+) import (\w+)(?: as (\w+))?$",line); m2=re.match(r"^import (\w+)$",line)
        if m and any(m.group(1).startswith(x) for x in pref):
            mod,attr,alias=m.groups(); name=alias or attr
            if attr=="PostProcessor": out.append(f"class _PPL:\n    def __getattr__(self,a):\n        from ufo2ft.postProcessor import PostProcessor as P\n        return getattr(P,a)\n{name} = _PPL()")
            else: out.append(f"{name} = _lazy({mod!r}, {attr!r})")
        elif m2 and m2.group(1) in pref: out.append(f"{m2.group(1)} = _lazy({m2.group(1)!r})")
        else: out.append(line)
    # insert helper after last top-level import of __future__/docstring: just after first import line
    for i,l in enumerate(out):
        if l.startswith(("import ","from ")): out.insert(i,HELP); break
    p.write_text("\n".join(out)+"\n"); print("patched",f)
