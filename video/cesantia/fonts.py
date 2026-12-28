"""Convierte los woff2 de @fontsource a ttf y deja Playfair con cifras modernas (lnum) por defecto."""
import glob, os
from fontTools.ttLib import TTFont
FD = os.environ.get("FONTS", "/tmp/claude-0/s/886543919834/scratchpad/fonts")
for f in glob.glob(f"{FD}/*/package/files/*-latin-*.woff2"):
    if "-latin-ext-" in f or not any(w in f for w in ("-600-", "-700-", "-800-", "-900-")): continue
    t = TTFont(f); t.flavor = None; n = 0
    if "playfair" in f:
        g = t["GSUB"].table; m = {}
        for fr in g.FeatureList.FeatureRecord:
            if fr.FeatureTag == "lnum":
                for i in fr.Feature.LookupListIndex:
                    for st in g.LookupList.Lookup[i].SubTable: m.update(getattr(getattr(st, "ExtSubTable", st), "mapping", {}))
        for tb in t["cmap"].tables:
            for k in range(48, 58):
                if tb.cmap.get(k) in m: tb.cmap[k] = m[tb.cmap[k]]; n += 1
        print(os.path.basename(f), n)
    t.save(f"{FD}/{os.path.basename(f)[:-6]}.ttf")
