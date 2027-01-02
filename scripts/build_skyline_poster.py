#!/usr/bin/env python3
"""
"PTY SKY LINE" -- the dense agenda poster, in the house light palette.

    python3 build_skyline_poster.py day_en.json --out EN.jpg --lang en --photo skyline.jpg
    python3 build_skyline_poster.py day_es.json --out ES.jpg --lang es --photo skyline.jpg

A second named template, standing alongside Couple in Pty, which is unchanged
and stays as it is. Same day JSON drives both: one sourcing pass, two looks.

Where Couple in Pty gives three or so events a lot of air, this one is the
listing -- a skyline band across the top, then every event of the day as a
tight row, grouped under category chips, times down the left and prices down
the right. It carries a heavy day on one slide where Couple in Pty would need
three.

It is the old dark "THINGS TO DO" poster's structure with the cream palette:
the client wanted the two templates to read as one brand, so the body is
CREAM/NAVY/RED/GOLD and only the band is dark.
"""
import argparse, json, pathlib, sys
from PIL import Image, ImageFilter

NAVY, RED, GOLD = "#030a64", "#cd2c24", "#f0b23c"
CREAM, INK = "#fbf7ee", "#0a1550"
MUTED = "#6b7394"
W, H = 1080, 1350
BAND_W, BAND_H = 1080, 400          # the skyline strip
FOOT_H = 112
LIST_TOP, LIST_BOT = 436, H - FOOT_H - 18

FURNITURE = {
    "en": {"kicker": "LIVE &middot; EXPLORE &middot; EXPERIENCE",
           "l1": "THINGS TO DO",
           "count": "%(n)d EVENTS ACROSS PANAMA CITY",
           "count1": "1 EVENT IN PANAMA CITY",
           "cue": "SWIPE FOR MORE", "cue_end": "SWIPE FOR ESPA&Ntilde;OL",
           "notime": "time<br>not published", "noprice": "price not published",
           "footl": "PANAMALIVE.AI", "footls": "DISCOVER &middot; PLAN &middot; ENJOY",
           "footr": "@thepanamalive.ai", "footrs": "DAILY &middot; 7 DAYS A WEEK"},
    "es": {"kicker": "VIVE &middot; EXPLORA &middot; DISFRUTA",
           "l1": "QU&Eacute; HACER HOY",
           "count": "%(n)d EVENTOS EN LA CIUDAD DE PANAM&Aacute;",
           "count1": "1 EVENTO EN LA CIUDAD DE PANAM&Aacute;",
           "cue": "DESLIZA PARA VER M&Aacute;S", "cue_end": "M&Aacute;S EN PANAMALIVE.AI",
           "notime": "hora<br>no publicada", "noprice": "precio no publicado",
           "footl": "PANAMALIVE.AI", "footls": "DESCUBRE &middot; PLANIFICA &middot; DISFRUTA",
           "footr": "@thepanamalive.ai", "footrs": "DIARIO &middot; 7 D&Iacute;AS"},
}

TBC = ("Time TBC", "Hora por confirmar", "Venue TBC", "Sede por confirmar",
       "Por confirmar")

PAGE = """<!doctype html><meta charset="utf-8"><style>
*{margin:0;padding:0;box-sizing:border-box}
html,body{background:#000}
.poster{position:relative;width:%(W)dpx;height:%(H)dpx;overflow:hidden;
  background:%(CREAM)s;font-family:Inter,"Inter Display","DejaVu Sans",sans-serif}

/* The skyline band. Only the top of the poster is dark; the list below is
   cream, so the two templates sit in the same palette. */
.band{position:absolute;top:0;left:0;width:%(BW)dpx;height:%(BH)dpx;
  background-image:url('%(PHOTO)s');background-size:%(BW)dpx %(BH)dpx}
.band:after{content:"";position:absolute;inset:0;
  background:linear-gradient(180deg,rgba(3,10,100,.34) 0%%,
    rgba(3,10,100,.20) 46%%,rgba(3,10,100,.52) 100%%)}

.head{position:absolute;top:34px;left:0;right:0;text-align:center;color:#fff}
.mark{font-size:58px;font-weight:800;letter-spacing:-.022em;line-height:1}
.mark i{font-style:normal;color:%(GOLD)s}
.kick{margin-top:9px;font-size:21px;font-weight:700;letter-spacing:.34em;
  opacity:.92}
.l1 span,.l2 span,.chiprow span{display:inline-block}
.l1{margin-top:20px;font-size:%(L1)dpx;font-weight:900;letter-spacing:-.012em;
  line-height:1;text-shadow:0 3px 18px rgba(3,10,100,.45)}
.l2{margin-top:8px;font-size:%(L2)dpx;font-weight:900;color:%(GOLD)s;
  letter-spacing:-.016em;line-height:1;white-space:nowrap;
  text-shadow:0 3px 18px rgba(3,10,100,.45)}

/* The count chip straddles the band's lower edge, as it did on the original. */
.chiprow{position:absolute;top:%(CHIPY)dpx;left:0;right:0;display:flex;
  align-items:center;justify-content:center;gap:16px}
.chip{background:%(RED)s;color:#fff;border-radius:999px;white-space:nowrap;
  padding:15px 32px 13px;font-size:28px;font-weight:800;letter-spacing:.055em;
  box-shadow:0 10px 26px rgba(3,10,100,.22)}
.cue{background:%(GOLD)s;color:%(NAVY)s;border-radius:999px;white-space:nowrap;
  padding:14px 24px 12px;font-size:23px;font-weight:800;letter-spacing:.04em;
  box-shadow:0 10px 26px rgba(3,10,100,.18)}
.cue u{text-decoration:none;font-size:27px;letter-spacing:-.06em}

.list{position:absolute;top:%(LT)dpx;left:58px;right:58px}

/* Category chip, with a hairline running out to the right margin. */
.cat{display:flex;align-items:center;gap:18px;margin:%(CATTOP)dpx 0 %(CATBOT)dpx}
.cat:first-child{margin-top:0}
.cat b{flex:none;background:%(RED)s;color:#fff;border-radius:999px;
  padding:9px 20px 7px;font-size:%(CS)dpx;font-weight:800;letter-spacing:.14em}
.cat s{flex:1;height:2px;background:rgba(3,10,100,.14);text-decoration:none}

.row{display:flex;align-items:flex-start;gap:20px;
  padding:0 0 %(RPAD)dpx;margin-bottom:%(RGAP)dpx;
  border-bottom:2px solid rgba(3,10,100,.09)}
.when{flex:none;width:%(TW)dpx;padding-top:3px;font-size:%(TS)dpx;
  font-weight:800;color:%(RED)s;letter-spacing:-.01em;line-height:1.12}
.when.tbc{font-size:%(TSS)dpx;font-weight:700;color:%(MUTED)s;
  letter-spacing:.01em}
.what{flex:1;min-width:0}
.ti{font-size:%(TI)dpx;font-weight:800;color:%(NAVY)s;letter-spacing:-.012em;
  line-height:1.12;text-transform:uppercase;overflow:hidden;
  display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical}
.ve{margin-top:5px;font-size:%(VS)dpx;font-weight:500;color:%(INK)s;
  letter-spacing:-.008em;white-space:nowrap;overflow:hidden;
  text-overflow:ellipsis;opacity:.86}
.pr{flex:none;padding-top:3px;text-align:right;font-size:%(PS)dpx;
  font-weight:800;color:%(NAVY)s;letter-spacing:-.012em;white-space:nowrap}
.pr.none{font-size:%(PSS)dpx;font-weight:700;color:%(MUTED)s;
  letter-spacing:.012em}

.foot{position:absolute;left:0;right:0;bottom:0;height:%(FH)dpx;
  background:%(NAVY)s;color:#fff;display:flex;align-items:center;
  justify-content:space-between;padding:0 58px}
.foot .l{font-size:42px;font-weight:900;letter-spacing:-.01em;line-height:1}
.foot .r{font-size:34px;font-weight:800;letter-spacing:-.01em;line-height:1;
  text-align:right}
.foot small{display:block;margin-top:7px;font-size:17px;font-weight:700;
  letter-spacing:.2em;opacity:.78}
.foot .r small{letter-spacing:.17em}
</style>
<div class="poster">
 <div class="band"></div>
 <div class="head">
  <div class="mark">Panama<i>Live.AI</i></div>
  <div class="kick">%(KICK)s</div>
  <div class="l1"><span>%(H1)s</span></div>
  <div class="l2"><span>%(DATE)s</span></div>
 </div>
 <div class="chiprow"><div class="chip">%(COUNT)s</div>%(CUE)s</div>
 <div class="list">%(ROWS)s</div>
 <div class="foot">
  <div class="l">%(FOOTL)s<small>%(FOOTLS)s</small></div>
  <div class="r">%(FOOTR)s<small>%(FOOTRS)s</small></div>
 </div>
</div>"""

# The headline is centred and must not wrap: "QUÉ HACER HOY" and a long
# Spanish date both run wider than the English. Shrink to the one line the
# layout assumes, and shrink the date independently of the title.
FIT = """
(function () {
  var room = %d;
  function fit(el, size, floor, box) {
    var ink = el.querySelector('span') || el;
    el.style.fontSize = size + 'px';
    while (ink.getBoundingClientRect().width > (box || room) && size > floor) {
      size -= 2; el.style.fontSize = size + 'px';
    }
    return size;
  }
  var a = fit(document.querySelector('.l1'), %d, 44);
  var b = fit(document.querySelector('.l2'), %d, 40);
  // the count chip and the swipe pill share one centred line
  var row = document.querySelector('.chiprow'), cs = 28;
  while (row.getBoundingClientRect().width > room && cs > 17) {
    cs -= 1;
    row.querySelector('.chip').style.fontSize = cs + 'px';
    var q = row.querySelector('.cue');
    if (q) q.style.fontSize = Math.round(cs * 0.82) + 'px';
  }
  return [a, b];
})();
"""

# Every event of the day on one slide is the point of this template, so the
# list is fitted to the space rather than the space to the list: squeeze the
# row gaps first, then step the type down, and only paginate if it still will
# not go.
FIT_LIST = """
(function () {
  var list = document.querySelector('.list'), limit = %d;
  var over = function () { return list.getBoundingClientRect().bottom > limit; };
  var rows = [].slice.call(document.querySelectorAll('.row'));
  var cats = [].slice.call(document.querySelectorAll('.cat'));
  var gap = %d, pad = %d, ctop = %d, cbot = %d;
  while (over() && gap > 6) {
    gap -= 2; pad = Math.max(8, pad - 1);
    ctop = Math.max(10, ctop - 2); cbot = Math.max(6, cbot - 1);
    rows.forEach(function (r) {
      r.style.marginBottom = gap + 'px'; r.style.paddingBottom = pad + 'px';
    });
    cats.forEach(function (c, i) {
      c.style.marginTop = (i ? ctop : 0) + 'px';
      c.style.marginBottom = cbot + 'px';
    });
  }
  var base = [%d, %d, %d, %d, %d, %d, %d], scale = 1;
  var sel = ['.ti', '.ve', '.when', '.pr', '.cat b',
             '.when.tbc', '.pr.none'];
  while (over() && scale > 0.64) {
    scale -= 0.04;
    sel.forEach(function (q, k) {
      [].forEach.call(document.querySelectorAll(q), function (el) {
        el.style.fontSize = Math.round(base[k] * scale) + 'px';
      });
    });
  }
  return [gap, Math.round(scale * 100), over() ? 1 : 0];
})();
"""

# One carousel, one rhythm: the tightest slide's gap and scale are applied to
# every slide, or the set reads as separate posts.
APPLY_LIST = """
(function () {
  [].forEach.call(document.querySelectorAll('.row'), function (r) {
    r.style.marginBottom = %d + 'px'; r.style.paddingBottom = %d + 'px';
  });
  var base = [%d, %d, %d, %d, %d, %d, %d];
  var sel = ['.ti', '.ve', '.when', '.pr', '.cat b',
             '.when.tbc', '.pr.none'];
  sel.forEach(function (q, k) {
    [].forEach.call(document.querySelectorAll(q), function (el) {
      el.style.fontSize = base[k] + 'px';
    });
  });
  return true;
})();
"""

ROW = """<div class="row">
 <div class="when%(tbc)s">%(when)s</div>
 <div class="what"><div class="ti">%(ti)s</div>%(ve)s</div>
 <div class="pr%(pn)s">%(pr)s</div>
</div>"""


def esc(s):
    return (str(s or "").replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;"))


def fit_band(src, dest):
    """Resample the skyline to exactly the band, Lanczos plus unsharp.

    Same lesson as the other template: letting the browser scale the bitmap
    reads as soft. The strip is 1080x323 and the band is 1080x400, so it is
    scaled up on height and cropped on width rather than stretched.
    """
    im = Image.open(src).convert("RGB")
    s = max(BAND_W / float(im.width), BAND_H / float(im.height))
    w, h = int(round(im.width * s)), int(round(im.height * s))
    im = im.resize((w, h), Image.LANCZOS)
    x = (w - BAND_W) // 2
    im = im.crop((x, 0, x + BAND_W, BAND_H))
    im = im.filter(ImageFilter.UnsharpMask(radius=1.5, percent=130, threshold=2))
    im.save(dest, quality=95, subsampling=0)
    return s


def group(events):
    """Category blocks in first-appearance order.

    Breaking on a category *change* is how a caption once grew two COMMUNITY
    headers; group into blocks instead.
    """
    order, blocks = [], {}
    for e in events:
        c = (e.get("cat") or "").strip()
        if c not in blocks:
            order.append(c)
            blocks[c] = []
        blocks[c].append(e)
    return [(c, blocks[c]) for c in order]


def build(d, lang, rows, page=0, pages=1, total=None):
    f = FURNITURE[lang]
    total = total if total is not None else len(rows)
    html = []
    for cat, items in group(rows):
        if cat:
            html.append('<div class="cat"><b>%s</b><s></s></div>' % esc(cat))
        for e in items:
            when, tbc = e.get("time") or "", ""
            if not when or when in TBC:
                when, tbc = f["notime"], " tbc"
            else:
                when = esc(when)
            price, pn = e.get("price") or "", ""
            if not price:
                price, pn = f["noprice"], " none"
            else:
                price = esc(price)
            ve = e.get("venue") or ""
            html.append(ROW % {
                "when": when, "tbc": tbc,
                "ti": esc(e.get("title")),
                "ve": ('<div class="ve">%s</div>' % esc(ve)) if ve else "",
                "pr": price, "pn": pn})

    count = (f["count1"] if total == 1 else f["count"] % {"n": total})
    cue = ""
    if pages > 1 or lang == "en":
        last = page == pages - 1
        text = f["cue_end"] if last else f["cue"]
        tail = "" if (last and lang == "es") else " <u>&rsaquo;&rsaquo;</u>"
        cue = '<div class="cue">%s%s</div>' % (text, tail)

    return PAGE % {
        "W": W, "H": H, "BW": BAND_W, "BH": BAND_H, "FH": FOOT_H,
        "CREAM": CREAM, "NAVY": NAVY, "RED": RED, "GOLD": GOLD, "INK": INK,
        "MUTED": MUTED, "PHOTO": d["photo"],
        "L1": 76, "L2": 86, "CHIPY": BAND_H - 34,
        "LT": LIST_TOP,
        "KICK": f["kicker"], "H1": f["l1"], "DATE": esc(d["date_label"][lang]),
        "COUNT": count, "CUE": cue, "ROWS": "\n".join(html),
        "CATTOP": 24, "CATBOT": 12, "CS": 22,
        "RGAP": 18, "RPAD": 16, "TW": 168, "TS": 28, "TSS": 20,
        "TI": 30, "VS": 23, "PS": 28, "PSS": 20,
        "FOOTL": f["footl"], "FOOTLS": f["footls"],
        "FOOTR": f["footr"], "FOOTRS": f["footrs"]}


MIN_SCALE = 82          # below this the rows stop being readable on a phone


def split(events, pages):
    """Balanced split into exactly `pages` slides."""
    n = len(events)
    base, extra = divmod(n, pages)
    out, i = [], 0
    for k in range(pages):
        take = base + (1 if k < extra else 0)
        out.append(events[i:i + take])
        i += take
    return out


def render(day, out, lang="en", photo="assets/skyline.jpg", quality=94,
           max_pages=None):
    """Render one language's slides. Returns the paths written.

    Importable so the nightly runner can drive EN and ES through one
    Chromium launch instead of two; main() is the CLI wrapper.
    """
    d = dict(day)
    events = d.get("events") or []
    if not events:
        return []

    out = pathlib.Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    band = out.with_name(".band_%s.jpg" % out.stem)
    s = fit_band(photo, band)
    print("  skyline -> %dx%d (%.2fx, lanczos+unsharp)" % (BAND_W, BAND_H, s))
    d["photo"] = band.resolve().as_uri()

    curve = (LIST_BOT, 18, 16, 24, 12, 30, 23, 28, 28, 22, 20, 20)
    written = []

    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--force-color-profile=srgb"])
        pg = b.new_page(viewport={"width": W, "height": H},
                        device_scale_factor=1)

        def measure(pages):
            """Worst gap and type scale this pagination forces."""
            gap, pct = 18, 100
            for i, rows in enumerate(pages):
                html = out.with_suffix(".probe.html")
                html.write_text(
                    build(d, lang, rows, i, len(pages), len(events)),
                    encoding="utf-8")
                pg.goto(html.resolve().as_uri())
                pg.wait_for_timeout(380)
                pg.evaluate(FIT % (W - 116, 76, 86))
                g, s_, _ = pg.evaluate(FIT_LIST % curve)
                gap, pct = min(gap, g), min(pct, s_)
                html.unlink(missing_ok=True)
            return gap, pct

        # Add a slide rather than shrink the rows past legibility. One slide
        # is the point of this template, but not at 64% type on a phone.
        ceiling = max(1, -(-len(events) // 3))
        if max_pages:
            ceiling = min(ceiling, max_pages)
        npages, gap, pct = 1, 18, 100
        while npages <= ceiling:
            gap, pct = measure(split(events, npages))
            if pct >= MIN_SCALE:
                break
            npages += 1
        npages = min(npages, ceiling)
        pages = split(events, npages)
        print("  %d event(s) over %d slide(s): row type %d%%, gap %dpx"
              % (len(events), npages, pct, gap))

        for i, rows in enumerate(pages):
            dest = out if i == 0 else out.with_name(
                "%s_%d%s" % (out.stem, i + 1, out.suffix))
            html = dest.with_suffix(".html")
            html.write_text(build(d, lang, rows, i, len(pages), len(events)),
                            encoding="utf-8")
            pg.goto(html.resolve().as_uri())
            pg.wait_for_timeout(380)
            h1, h2 = pg.evaluate(FIT % (W - 116, 76, 86))
            k = pct / 100.0
            pg.evaluate(APPLY_LIST % (gap, max(8, gap - 2),
                                      round(30 * k), round(23 * k),
                                      round(28 * k), round(28 * k),
                                      round(22 * k), round(20 * k),
                                      round(20 * k)))
            pg.query_selector(".poster").screenshot(
                path=str(dest), type="jpeg", quality=quality)
            html.unlink(missing_ok=True)
            written.append(dest)
            print("  slide %d/%d: %d rows, headline %d/%dpx -> %s (%d KB)"
                  % (i + 1, len(pages), len(rows), h1, h2, dest.name,
                     dest.stat().st_size / 1024))
        b.close()
    band.unlink(missing_ok=True)

    print("wrote %d slide(s), %dx%d, %s" % (len(written), W, H, lang))
    return written


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("day")
    ap.add_argument("--out", required=True)
    ap.add_argument("--lang", choices=("en", "es"), default="en")
    ap.add_argument("--photo", default="assets/skyline.jpg")
    ap.add_argument("--per-page", type=int, default=12)
    ap.add_argument("--quality", type=int, default=94)
    a = ap.parse_args()

    d = json.loads(pathlib.Path(a.day).read_text(encoding="utf-8"))
    if not (d.get("events") or []):
        print("nothing to build")
        return 3
    render(d, a.out, a.lang, a.photo, a.quality)
    return 0


if __name__ == "__main__":
    sys.exit(main())
