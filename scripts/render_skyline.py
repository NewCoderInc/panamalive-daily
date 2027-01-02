#!/usr/bin/env python3
"""
Render the day's carousel in the **PTY Sky Line** template.

    python3 scripts/render_skyline.py build/poster.json \
        --out docs/2027-01-02 --stem PTYLIVE_02_2027 \
        --tx tx.json --photo assets/skyline.jpg

PTY Sky Line is the house template for the daily "Things To Do" post -- the
client's standing instruction, 2 January 2027. This script is the bridge
between what select_today.py produces and what build_skyline_poster.py wants,
and it is what the nightly workflow calls in place of build_brand_poster.py +
render_cards.py.

Three things happen here that the builder itself does not do:

* **The day JSON is reshaped.** select_today writes {date, weekday, pretty,
  total, shown:[...]}; the builder wants {date_label:{en,es}, events:[...]}
  with its own field names and a time already formatted for a reader.
* **Spanish.** The builder renders one language per call, and the post is
  bilingual: English slides, then Spanish. Event strings come from the same
  tx.json the weekly site build writes; the weekday, month and category names
  are mapped here, because nothing else in the repo needed them before.
* **Slide numbering.** The publisher picks the poster by its `00_` prefix and
  orders the carousel by filename sort, so both languages are numbered in one
  sequence: 00_STEM.jpg, 01_STEM.jpg, ... That is also why the set is capped
  at ten -- Instagram's carousel ceiling, and verify_post.py fails the run
  rather than letting Buffer reject it.
"""
import argparse, datetime as dt, json, pathlib, shutil, sys, tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import build_skyline_poster as sky
from tx import Tx

MAX_SLIDES = 10         # Instagram's carousel ceiling, both languages together

ES_WEEKDAY = {"Monday": "LUNES", "Tuesday": "MARTES", "Wednesday": "MI\u00c9RCOLES",
              "Thursday": "JUEVES", "Friday": "VIERNES", "Saturday": "S\u00c1BADO",
              "Sunday": "DOMINGO"}

ES_MONTH = {1: "ENERO", 2: "FEBRERO", 3: "MARZO", 4: "ABRIL", 5: "MAYO",
            6: "JUNIO", 7: "JULIO", 8: "AGOSTO", 9: "SEPTIEMBRE",
            10: "OCTUBRE", 11: "NOVIEMBRE", 12: "DICIEMBRE"}

# Category names are not in tx.json -- that map keys off event strings, and a
# category is furniture, not content. Anything unmapped passes through as
# written rather than being guessed at.
ES_CAT = {"Live Music": "M\u00fasica en Vivo",
          "Festivals and Concerts": "Festivales y Conciertos",
          "Theatre": "Teatro", "Theater": "Teatro",
          "Comedy": "Comedia", "Sport": "Deportes", "Sports": "Deportes",
          "Culture": "Cultura", "Nightlife": "Vida Nocturna",
          "Community": "Comunidad", "Networking": "Networking",
          "Family": "Familia", "Film": "Cine", "Movies": "Cine",
          "Food and Drink": "Comida y Bebida", "Markets": "Mercados"}


def fmt_time(t):
    """24h -> the 8:00 PM shape a reader scans fastest. Never invents one.

    Same rule as render_cards.fmt_time: an empty or unparseable value comes
    back as it went in, and the builder then draws its muted "time not
    published" row rather than a made-up hour.
    """
    t = (t or "").strip()
    if not t:
        return ""
    try:
        hh, mm = (t.split(":") + ["00"])[:2]
        hh, mm = int(hh), int(mm)
    except ValueError:
        return t
    ap = "AM" if hh < 12 else "PM"
    return "%d:%02d %s" % (hh % 12 or 12, mm, ap)


def place(e):
    """Venue, then address when it adds something the venue did not say.

    The containment test runs both ways. "Fiesta de Año Nuevo con DJ" has
    venue "Casco Antiguo" and address "Casco Antiguo, Ciudad de Panamá", and
    a one-way test printed "Casco Antiguo, Casco Antiguo, Ciudad de Panamá".
    """
    venue = (e.get("venue") or "").strip()
    addr = (e.get("address") or "").strip()
    if not addr:
        return venue
    if not venue or venue.lower() in addr.lower():
        return addr
    if addr.lower() in venue.lower():
        return venue
    return "%s, %s" % (venue, addr)


def day_json(sel, lang, tx=None):
    """One language's day, in the shape build_skyline_poster wants."""
    d = dt.date.fromisoformat(sel["date"])
    labels = {
        "en": "%s, %s %d" % (d.strftime("%A"), d.strftime("%B"), d.day),
        "es": "%s, %d DE %s" % (ES_WEEKDAY.get(d.strftime("%A"),
                                               d.strftime("%A").upper()),
                                d.day, ES_MONTH[d.month]),
    }
    events = []
    for e in sel.get("shown") or []:
        row = tx.row(e) if tx else dict(e)
        cat = (e.get("cat") or "").strip()
        events.append({
            "time": fmt_time(e.get("time")),
            "title": row.get("title"),
            "venue": place(row),
            "price": row.get("price"),
            "cat": ES_CAT.get(cat, cat) if lang == "es" else cat,
        })
    return {"date_label": {k: v.upper() for k, v in labels.items()},
            "events": events}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("day", help="select_today.py output (build/poster.json)")
    ap.add_argument("--out", required=True, help="directory for the slides")
    ap.add_argument("--stem", required=True,
                    help="house name without the NN_ prefix, e.g. PTYLIVE_02_2027")
    ap.add_argument("--photo", default="assets/skyline.jpg")
    ap.add_argument("--tx", default=None, help="tx.json for the Spanish slides")
    ap.add_argument("--quality", type=int, default=94)
    ap.add_argument("--langs", default="en,es")
    a = ap.parse_args()

    sel = json.loads(pathlib.Path(a.day).read_text(encoding="utf-8"))
    if not (sel.get("shown") or []):
        print("no events -- nothing to build")
        return 3

    outdir = pathlib.Path(a.out)
    outdir.mkdir(parents=True, exist_ok=True)
    langs = [s.strip() for s in a.langs.split(",") if s.strip()]

    # Half the ceiling each, so one long language cannot crowd the other out
    # of the carousel entirely.
    per_lang = max(1, MAX_SLIDES // max(1, len(langs)))

    written = []
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="skyline-"))
    try:
        for lang in langs:
            tx = Tx(a.tx, lang) if (a.tx and lang != "en") else None
            day = day_json(sel, lang, tx)
            print("%s: %d event(s)" % (lang.upper(), len(day["events"])))
            slides = sky.render(day, tmp / ("%s.jpg" % lang), lang=lang,
                                photo=a.photo, quality=a.quality,
                                max_pages=per_lang)
            if tx:
                print("  tx: %s" % tx.report())
            for s in slides:
                dest = outdir / ("%02d_%s.jpg" % (len(written), a.stem))
                shutil.copyfile(s, dest)
                written.append(dest)
                if len(written) >= MAX_SLIDES:
                    break
            if len(written) >= MAX_SLIDES:
                print("hit Instagram's %d-slide ceiling" % MAX_SLIDES)
                break
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    print("\nPTY Sky Line: %d slide(s) in %s" % (len(written), outdir))
    for p in written:
        print("  %s (%d KB)" % (p.name, p.stat().st_size / 1024))
    return 0


if __name__ == "__main__":
    sys.exit(main())
