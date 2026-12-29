# -*- coding: utf-8 -*-
"""命令行：python -m autocad_gb.cli spec.json -o out.dwg"""
import argparse, json, os, sys
from .acad import AcadSession
from . import gb
from . import parts


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("spec")
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--visible", action="store_true")
    a = ap.parse_args(argv)
    spec = json.load(open(a.spec, encoding="utf-8"))
    meta = spec.get("meta", {})
    sheet = meta.get("sheet", {}).get("size", "A3")
    p = spec.get("part", {})
    s = AcadSession(visible=a.visible)
    try:
        doc = s.new()
        gb.setup_drawing(doc, sheet, True)
        gb.frame_and_title(doc, sheet, True, meta)
        if p.get("type") == "flange":
            parts.draw_flange(doc, 130, 155, **{k: v for k, v in p.get("params", {}).items()})
        elif p.get("type") == "shaft":
            parts.draw_shaft(doc, 80, 155, p.get("segs"))
        else:
            raise SystemExit("unknown part type: %r" % p.get("type"))
        doc.Regen(1)
        if os.path.exists(a.out):
            os.remove(a.out)
        doc.SaveAs(os.path.abspath(a.out))
        print("SAVED", a.out, os.path.getsize(a.out))
        print("ENTITIES", doc.ModelSpace.Count)
    finally:
        s.quit()


if __name__ == "__main__":
    main()
