"""
Builds `longform_spec.json`, polishes `legendas.srt`, renders 2 Test & Compare thumbnails,
and exports `youtube.txt` for Longform 10 (Tue 12/01/2027 · 09:00 RR YT + FB):
"The 1903 Iroquois Theatre Fire: How 'Fireproof' Doors Killed 602 in 15 Minutes"
"""
import json
import re
import sys
from pathlib import Path
from PIL import Image, ImageEnhance

EP = Path(__file__).resolve().parent
ROOT = EP.parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import build_thumbnails as bt  # noqa: E402


def polish_srt():
    srt_p = EP / "legendas.srt"
    if not srt_p.exists():
        return
    txt = srt_p.read_text(encoding="utf-8")
    fixes = [
        ("iroquois theatre", "Iroquois Theatre"),
        ("iroquois theater", "Iroquois Theatre"),
        ("mr. blue beard", "Mr. Blue Beard"),
        ("eddie foy", "Eddie Foy"),
        ("carl prinzler", "Carl Prinzler"),
        ("nederlander theatre", "Nederlander Theatre"),
        ("west randolph street", "West Randolph Street"),
        ("randolph street", "Randolph Street"),
        ("death alley", "Death Alley"),
        ("great chicago fire", "Great Chicago Fire"),
        ("northwestern university", "Northwestern University"),
        ("3.15", "3:15"),
        ("3.30", "3:30"),
        ("heartland", "Heartland"),
    ]
    for a, b in fixes:
        txt = re.sub(re.escape(a), b, txt, flags=re.IGNORECASE)

    def _parse_ts(ts_s: str) -> float:
        h, m, rest = ts_s.split(":")
        s, ms = rest.split(",")
        return int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000.0

    def _fmt_ts(sec: float) -> str:
        ms = max(0, int(round(sec * 1000)))
        h, rem = divmod(ms, 3600000)
        m, rem = divmod(rem, 60000)
        s, rem = divmod(rem, 1000)
        return f"{h:02d}:{m:02d}:{s:02d},{rem:03d}"

    def _wrap2(text: str, limit: int = 42):
        if len(text) <= limit:
            return [text]
        mid = len(text) // 2
        best = None
        for i, ch in enumerate(text):
            if ch == " " and i <= limit and (len(text) - i - 1) <= limit:
                if best is None or abs(i - mid) < abs(best - mid):
                    best = i
        if best is not None:
            return [text[:best].strip(), text[best:].strip()]
        return None

    out_blocks = []
    cue_num = 1
    for blk in txt.strip().split("\n\n"):
        lns = blk.splitlines()
        if len(lns) < 3:
            continue
        t0, t1 = [_parse_ts(x.strip()) for x in lns[1].split("-->")]
        body = re.sub(r"\s+", " ", " ".join(lns[2:]).strip())
        body = re.sub(r"\s+-\s*", "-", body)
        w = _wrap2(body, 42)
        if w is not None:
            out_blocks.append(f"{cue_num}\n{_fmt_ts(t0)} --> {_fmt_ts(t1)}\n" + "\n".join(w) + "\n")
            cue_num += 1
        else:
            words = body.split(" ")
            half = max(1, len(words) // 2)
            p1, p2 = " ".join(words[:half]), " ".join(words[half:])
            tm = t0 + (t1 - t0) * (len(p1) / max(1, len(p1) + len(p2)))
            for sub, a, b in ((p1, t0, tm), (p2, tm, t1)):
                sw = _wrap2(sub, 42) or [sub[:42]]
                out_blocks.append(f"{cue_num}\n{_fmt_ts(a)} --> {_fmt_ts(b)}\n" + "\n".join(sw) + "\n")
                cue_num += 1
    srt_p.write_text("\n".join(out_blocks), encoding="utf-8")


def make_shots(dur: float, start_z: float = 1.02, end_z: float = 1.15, px0: float = 0.0, py0: float = 0.0, px1: float = 0.0, py1: float = 0.0, first_cut: float | None = None):
    if first_cut is not None and dur > first_cut + 2.5:
        shots = [
            {"t": 0.0, "zoom": start_z + 0.14, "pan_x": px0, "pan_y": py0, "end_zoom": start_z + 0.22, "end_pan_x": px0, "end_pan_y": py0},
            {"t": round(first_cut, 2), "zoom": start_z, "pan_x": px0, "pan_y": py0, "end_zoom": end_z, "end_pan_x": px1, "end_pan_y": py1},
        ]
        rem_t = first_cut
        while dur - rem_t > 7.2:
            mid = round(rem_t + (dur - rem_t) * 0.5, 2)
            shots[-1]["end_zoom"] = round(start_z + 0.10, 3)
            shots.append({"t": mid, "zoom": round(start_z + 0.10, 3), "pan_x": px1 * 0.5, "pan_y": py1 * 0.5, "end_zoom": end_z + 0.08, "end_pan_x": px1, "end_pan_y": py1})
            rem_t = mid
        return shots
    if dur <= 7.2:
        return [{"t": 0.0, "zoom": start_z, "pan_x": px0, "pan_y": py0, "end_zoom": end_z, "end_pan_x": px1, "end_pan_y": py1}]
    n_sub = max(2, int(round(dur / 5.2)))
    step = dur / n_sub
    shots = []
    for i in range(n_sub):
        t0 = round(i * step, 2)
        if i % 2 == 0:
            z0, z1 = start_z, min(1.22, start_z + 0.12)
            ax0, ay0, ax1, ay1 = px0, py0, px1 * 0.6, py1 * 0.6
        else:
            z0, z1 = min(1.26, start_z + 0.14), min(1.36, end_z + 0.14)
            ax0, ay0, ax1, ay1 = px1 * 0.5, py1 * 0.5, px1, py1
        shots.append({"t": t0, "zoom": round(z0, 3), "pan_x": round(ax0, 3), "pan_y": round(ay0, 3), "end_zoom": round(z1, 3), "end_pan_x": round(ax1, 3), "end_pan_y": round(ay1, 3)})
    return shots


def split_segment(start: float, end: float, items: list[dict], archive_by_path: dict) -> list[dict]:
    total_w = sum(it.get("weight", 1.0) for it in items)
    span = end - start
    cur = start
    out = []
    for idx, it in enumerate(items):
        dur = (end - cur) if idx == len(items) - 1 else round(span * (it.get("weight", 1.0) / total_w), 3)
        sc = {"id": it["id"], "type": it["type"], "duration": round(dur, 3)}
        for k in ("image", "image_b", "label_a", "label_b", "intentional_callback", "card", "graphic_type", "headline", "items", "left", "right", "parallax", "dissolve_at", "dissolve_dur", "soft_fade", "subline", "left_label", "right_label", "shots"):
            if k in it:
                sc[k] = it[k]
        if sc["type"] in ("archive", "today"):
            info = archive_by_path.get(sc.get("image", ""), {})
            w, h = info.get("width", 1920), info.get("height", 1080)
            if "frame_style" in it:
                sc["frame_style"] = it["frame_style"]
            elif w >= 1500 and (w / float(max(1, h))) >= 1.38:
                sc["frame_style"] = "fullbleed"
            else:
                sc["frame_style"] = "photo"
        elif sc["type"] in ("oldmap_to_map", "then_now"):
            info_a = archive_by_path.get(sc.get("image", ""), {})
            sc["frame_style_a"] = it.get("frame_style_a") or ("fullbleed" if (info_a.get("width", 0) >= 1500 and info_a.get("width", 0) / float(max(1, info_a.get("height", 1))) >= 1.35) else "photo")
            if sc["type"] == "then_now":
                info_b = archive_by_path.get(sc.get("image_b", ""), {})
                sc["frame_style_b"] = it.get("frame_style_b") or ("fullbleed" if (info_b.get("width", 0) >= 1500 and info_b.get("width", 0) / float(max(1, info_b.get("height", 1))) >= 1.35) else "photo")
            sc.setdefault("dissolve_at", round(dur * 0.48, 2))
            sc.setdefault("dissolve_dur", 1.25)

        if sc["type"] not in ("chapter_card", "graphic", "end_screen") and "shots" not in sc:
            sc["shots"] = make_shots(
                dur,
                start_z=it.get("z0", 1.02),
                end_z=it.get("z1", 1.15),
                px0=it.get("px0", 0.0),
                py0=it.get("py0", 0.0),
                px1=it.get("px1", 0.0),
                py1=it.get("py1", 0.0),
                first_cut=it.get("first_cut"),
            )
        elif sc["type"] == "graphic" and "shots" not in sc:
            if dur > 14.5:
                s1 = round(dur / 3.0, 2)
                s2 = round(2.0 * dur / 3.0, 2)
                sc["shots"] = [{"t": 0.0, "zoom": 1.0}, {"t": s1, "zoom": 1.02}, {"t": s2, "zoom": 1.04}]
            elif dur > 7.4:
                mid = round(dur * 0.5, 2)
                sc["shots"] = [{"t": 0.0, "zoom": 1.0}, {"t": mid, "zoom": 1.025}]

        ovs = []
        for ov in it.get("overlays", []):
            o = dict(ov)
            o.setdefault("start", 0.6)
            o.setdefault("end", max(3.8, round(dur - 0.5, 2)))
            if o["end"] > dur - 0.15:
                o["end"] = round(dur - 0.15, 2)
            if o["end"] - o["start"] >= 3.0:
                ovs.append(o)
        if sc["type"] in ("archive", "today"):
            info = archive_by_path.get(sc.get("image", ""), {})
            lic = info.get("license", "")
            if "cc by" in lic.lower():
                artist_short = info.get("artist", "Wikimedia Commons").split(",")[0][:28].strip()
                ovs.append({"type": "credit", "text": f"Photo: {artist_short} ({lic})", "start": 0.4, "end": round(dur - 0.3, 2)})
        if ovs:
            sc["overlays"] = ovs

        out.append(sc)
        cur += dur
    return out


def fmt_mmss(sec: float) -> str:
    s = int(round(sec))
    return f"{s // 60}:{s % 60:02d}"


def build_lf10_thumbnails():
    if (EP / "thumb_a_base.jpg").exists():
        lines_a = [
            ('"FIREPROOF"', (255, 206, 46)),
            ("KILLED 602", (255, 252, 242)),
            ("IN 15 MIN", (255, 252, 242)),
        ]
        bt.build_thumb(EP / "thumb_a_base.jpg", EP / "thumbnail_a_map.jpg", lines_a, badge="CHICAGO · DEC 30, 1903")

    src_p = EP / "archive" / "arc_01_iroquois_exterior.jpg"
    if src_p.exists():
        src = Image.open(src_p).convert("RGB")
        w, h = src.size
        scale = 720.0 / float(h)
        nw = int(round(w * scale))
        resized = src.resize((nw, 720), Image.Resampling.LANCZOS)
        resized = ImageEnhance.Contrast(resized).enhance(1.22)
        canvas = Image.new("RGB", (1280, 720), (16, 14, 14))
        paste_x = max(0, 1280 - nw + 150)
        canvas.paste(resized, (paste_x, 0))
        px = canvas.load()
        fade_start = max(0, paste_x - 20)
        fade_end = min(1280, paste_x + 360)
        for x in range(fade_start, fade_end):
            t = (x - fade_start) / float(max(1, fade_end - fade_start))
            t = t * t * (3.0 - 2.0 * t)
            for y in range(720):
                r, g, b = px[x, y]
                px[x, y] = (int(16 * (1 - t) + r * t), int(14 * (1 - t) + g * t), int(14 * (1 - t) + b * t))
        b_base = EP / "thumb_b_archive_base.jpg"
        canvas.save(b_base, quality=95)
        lines_b = [
            ("602 DEAD", (255, 206, 46)),
            ("LOCKED", (255, 252, 242)),
            ("INSIDE", (255, 252, 242)),
        ]
        bt.build_thumb(b_base, EP / "thumbnail_b_archive.jpg", lines_b, badge="IROQUOIS THEATRE · 1903")


def main():
    build_lf10_thumbnails()
    if not (EP / "audio_timings.json").exists():
        print("LF10 Thumbnails built! Waiting for Ethan audio + --audio-only.")
        return

    polish_srt()
    idx = json.loads((EP / "archive_index.json").read_text(encoding="utf-8"))
    archive_by_path = {it["local_path"]: it for it in idx["items"]}
    timings = json.loads((EP / "audio_timings.json").read_text(encoding="utf-8"))
    script = json.loads((EP / "script_longform.json").read_text(encoding="utf-8"))
    total_dur = float(timings["duration"])
    bmap = {b["id"]: b for b in timings["blocks"]}

    scenes = []
    chapters = []
    foley_cues = []
    silence_dips = []

    # ---- BLOCK 01: COLD OPEN ----
    b1 = bmap["01_cold_open"]
    b2 = bmap["02_promise_map"]
    chapters.append({"start": 0.0, "title": "Cold Open: How 'Fireproof' Doors Killed 602 in 15 Minutes"})
    foley_cues.append({"t": 0.5, "type": "whoosh", "gain": 0.45})
    silence_dips.append((round(b1["speech_end"] - 4.5, 2), round(b1["speech_end"] - 3.0, 2)))

    scenes += split_segment(0.0, b1["block_end"], [
        {
            "id": "s01_cold_open_loop_map", "type": "map", "image": "maps/map_01_randolph_st_loop_1903.jpg",
            "weight": 1.35, "z0": 1.04, "z1": 1.18, "px0": -0.04, "px1": 0.05, "first_cut": 2.3,
            "overlays": [{"type": "stat", "big": "602 DEAD", "label": "IROQUOIS THEATRE · CHICAGO · 15 MINUTES", "pos": "top_left", "start": 0.5, "end": 5.5}],
        },
        {
            "id": "s02_cold_open_crash_bar", "type": "today", "image": "today/today_03_crash_bar_doors.jpg",
            "frame_style": "photo",
            "weight": 1.15, "z0": 1.00, "z1": 1.12,
            "overlays": [{"type": "rodape", "title": "Born From 15 Minutes of Terror in Chicago", "subtitle": "Why every public exit door in America pushes outward today", "start": 0.6}],
        },
        {
            "id": "s03_cold_open_exterior", "type": "archive", "image": "archive/arc_01_iroquois_exterior.jpg",
            "frame_style": "photo",
            "weight": 1.25, "z0": 1.00, "z1": 1.12,
            "overlays": [{"type": "destaque", "lines": ["\"Absolutely Fireproof.\""], "attribution": "Iroquois Theatre Billboard Slogan — December 1903", "pos": "bottom", "start": 0.7}],
        },
    ], archive_by_path)

    # ---- BLOCK 02: PROMISE MAP ----
    b3 = bmap["03_cap1_absolutely_fireproof"]
    foley_cues.append({"t": round(b2["speech_start"] + 0.5, 2), "type": "parchment", "gain": 0.52})
    scenes += split_segment(b1["block_end"], b3["chapter_card_start"], [
        {
            "id": "s04_promise_chart_map", "type": "map", "image": "maps/map_05_602_vs_chicago_fire_chart.jpg",
            "weight": 1.30, "z0": 1.00, "z1": 1.02,
            "shots": [
                {"t": 0.0, "zoom": 1.00, "pan_x": 0.0, "pan_y": 0.0, "end_zoom": 1.02, "end_pan_x": 0.0, "end_pan_y": 0.0},
                {"t": 5.2, "zoom": 1.02, "pan_x": 0.0, "pan_y": 0.0, "end_zoom": 1.00, "end_pan_x": 0.0, "end_pan_y": 0.0},
                {"t": 10.4, "zoom": 1.00, "pan_x": 0.0, "pan_y": 0.0, "end_zoom": 1.02, "end_pan_x": 0.0, "end_pan_y": 0.0},
                {"t": 15.6, "zoom": 1.02, "pan_x": 0.0, "pan_y": 0.0, "end_zoom": 1.00, "end_pan_x": 0.0, "end_pan_y": 0.0},
            ],
            "overlays": [{"type": "rodape", "title": "Deadliest Single-Building Fire in U.S. History", "subtitle": "Twice the death toll of the 1871 Great Chicago Fire — in 15 minutes", "start": 0.6}],
        },
        {
            "id": "s05_promise_bluebeard", "type": "archive", "image": "archive/arc_06_bluebeard_after.jpg",
            "frame_style": "fullbleed",
            "weight": 1.25, "z0": 1.02, "z1": 1.14,
            "overlays": [{"type": "rodape", "title": "Heartland Mapped", "subtitle": "How One Holiday Matinee Rewrote Fire Safety Codes Worldwide", "start": 0.6}],
        },
    ], archive_by_path)

    # ---- CHAPTER 1: ABSOLUTELY FIREPROOF ----
    b4 = bmap["04_cap2_fifteen_minutes_of_terror"]
    chapters.append({"start": round(b3["chapter_card_start"], 2), "title": "1. The Palace Advertised as 'Absolutely Fireproof'"})
    foley_cues.append({"t": round(b3["chapter_card_start"] + 0.15, 2), "type": "parchment", "gain": 0.58})

    scenes.append({
        "id": "s06_ch1_card", "type": "chapter_card",
        "duration": round(b3["chapter_card_end"] - b3["chapter_card_start"], 3),
        "card": b3["chapter_card"], "soft_fade": True,
    })
    scenes += split_segment(b3["chapter_card_end"], b4["chapter_card_start"], [
        {
            "id": "s07_ch1_stage_cast", "type": "archive", "image": "archive/arc_03_stage_scene.jpg",
            "frame_style": "photo",
            "weight": 1.25, "z0": 1.00, "z1": 1.12,
            "overlays": [{"type": "rodape", "title": "December 30, 1903 · Holiday Matinee of Mr. Blue Beard", "subtitle": "Nearly 2,000 mothers, teachers & children packed past legal capacity", "start": 0.6}],
        },
        {
            "id": "s08_ch1_eddie_foy_pair", "type": "composite_pair",
            "image": "archive/arc_09_eddie_foy_portrait.jpg", "image_b": "archive/arc_10_eddie_foy_family.jpg",
            "label_a": "Vaudeville Star Eddie Foy Sr.", "label_b": "A Beloved Family Holiday Show",
            "weight": 1.25, "z0": 1.00, "z1": 1.08,
            "overlays": [{"type": "rodape", "title": "Rushed Open Five Weeks Before Christmas", "subtitle": "No fire alarm box, no stage sprinklers, and no water hoses", "start": 0.6}],
        },
        {
            "id": "s09_ch1_flaws_map", "type": "map", "image": "maps/map_02_fireproof_flaws_cutaway.jpg",
            "weight": 1.40, "z0": 1.00, "z1": 1.12, "px0": -0.03, "px1": 0.03,
            "overlays": [{"type": "rodape", "title": "Four Hidden Traps Built Into the 'Fireproof' Hall", "subtitle": "Nailed roof vents · Draped hidden exits · Locked gates · Inward doors", "start": 0.6}],
        },
        {
            "id": "s10_ch1_cutaway_1903", "type": "archive", "image": "archive/arc_02_cutaway_diagram.jpg",
            "frame_style": "photo",
            "weight": 1.25, "z0": 1.00, "z1": 1.12,
            "overlays": [{"type": "rodape", "title": "Inspectors Looked the Other Way", "subtitle": "A fire captain privately warned it was a deathtrap before opening night", "start": 0.6}],
        },
    ], archive_by_path)

    # ---- CHAPTER 2: 3:15 PM — THE BACKDRAFT FIREBALL ----
    b5 = bmap["05_cap3_the_deadly_doors"]
    chapters.append({"start": round(b4["chapter_card_start"], 2), "title": "2. 3:15 PM: The Stage Spark & Backdraft Fireball"})
    foley_cues.append({"t": round(b4["chapter_card_start"] + 0.15, 2), "type": "parchment", "gain": 0.60})
    foley_cues.append({"t": round(b4["speech_start"] + 34.0, 2), "type": "whoosh", "gain": 0.52})
    silence_dips.append((round(b4["speech_end"] - 5.0, 2), round(b4["speech_end"] - 3.5, 2)))

    scenes.append({
        "id": "s11_ch2_card", "type": "chapter_card",
        "duration": round(b4["chapter_card_end"] - b4["chapter_card_start"], 3),
        "card": b4["chapter_card"], "soft_fade": True,
    })
    scenes += split_segment(b4["chapter_card_end"], b5["chapter_card_start"], [
        {
            "id": "s12_ch2_french_press", "type": "archive", "image": "archive/arc_08_french_press_1904.jpg",
            "frame_style": "photo",
            "weight": 1.25, "z0": 1.00, "z1": 1.12,
            "overlays": [{"type": "rodape", "title": "3:15 PM · An Arc Light Brushed a Muslin Curtain", "subtitle": "Eddie Foy ran to the footlights begging the crowd not to stampede", "start": 0.6}],
        },
        {
            "id": "s13_ch2_backdraft_map", "type": "map", "image": "maps/map_03_backdraft_fireball_diagram.jpg",
            "weight": 1.40, "z0": 1.00, "z1": 1.12, "px0": -0.03, "px1": 0.03,
            "overlays": [{"type": "rodape", "title": "Jammed Curtain + Nailed Roof Vents + Open Rear Doors", "subtitle": "Icy alley air blasted a superheated fireball straight into the balconies", "start": 0.6}],
        },
        {
            "id": "s14_ch2_scale_graphic", "type": "graphic", "graphic_type": "scale_compare",
            "weight": 1.15,
            "headline": "THE 1903 IROQUOIS THEATRE TRAGEDY",
            "left": {"title": "GREAT CHICAGO FIRE (1871)", "value": "~300", "subtitle": "Dead over 2 days · 3.3 sq miles burned"},
            "right": {"title": "IROQUOIS THEATRE (1903)", "value": "602", "subtitle": "Dead in 15 minutes · 1 marble hall"},
        },
        {
            "id": "s15_ch2_balcony_exit", "type": "archive", "image": "archive/arc_05_balcony_exit.jpg",
            "frame_style": "photo",
            "weight": 1.25, "z0": 1.00, "z1": 1.12,
            "overlays": [{"type": "rodape", "title": "The 'Asbestos' Curtain Was Mostly Wood Pulp", "subtitle": "It snagged halfway down on a light reflector and burned like paper", "start": 0.6}],
        },
    ], archive_by_path)

    # ---- CHAPTER 3: LOCKED GATES & DEATH ALLEY ----
    b6 = bmap["06_cap4_panic_bars_and_today"]
    chapters.append({"start": round(b5["chapter_card_start"], 2), "title": "3. Locked Gates, Inward Doors & Death Alley"})
    foley_cues.append({"t": round(b5["chapter_card_start"] + 0.15, 2), "type": "parchment", "gain": 0.60})
    foley_cues.append({"t": round(b5["speech_start"] + 32.0, 2), "type": "bell", "gain": 0.46})
    silence_dips.append((round(b5["speech_end"] - 5.0, 2), round(b5["speech_end"] - 3.5, 2)))

    scenes.append({
        "id": "s16_ch3_card", "type": "chapter_card",
        "duration": round(b5["chapter_card_end"] - b5["chapter_card_start"], 3),
        "card": b5["chapter_card"], "soft_fade": True,
    })
    scenes += split_segment(b5["chapter_card_end"], b6["chapter_card_start"], [
        {
            "id": "s17_ch3_measuring_exit", "type": "archive", "image": "archive/arc_04_measuring_exit.jpg",
            "frame_style": "photo",
            "weight": 1.25, "z0": 1.00, "z1": 1.12,
            "overlays": [{"type": "rodape", "title": "Locked Iron Accordion Gates & Inward-Opening Doors", "subtitle": "Once crowds pressed against inward wood, nobody could pull doors open", "start": 0.6}],
        },
        {
            "id": "s18_ch3_death_alley_map", "type": "map", "image": "maps/map_04_death_alley_escapes.jpg",
            "weight": 1.35, "z0": 1.00, "z1": 1.12, "px0": -0.03, "px1": 0.03,
            "overlays": [{"type": "rodape", "title": "Death Alley: Unfinished Ladders & a Plank Bridge", "subtitle": "Painters across the narrow alley shoved planks out to save a dozen lives", "start": 0.6}],
        },
        {
            "id": "s19_ch3_escapees_planks", "type": "archive", "image": "archive/arc_07_escapees_planks.jpg",
            "frame_style": "fullbleed",
            "weight": 1.30, "z0": 1.02, "z1": 1.14,
            "overlays": [{"type": "rodape", "title": "Contemporary Sketch: Crossing Over Death Alley", "subtitle": "Shopkeepers dragged coats & mattresses into the icy street below", "start": 0.6}],
        },
        {
            "id": "s20_ch3_harrison_grim_pair", "type": "composite_pair",
            "image": "archive/arc_11_mayor_harrison.jpg", "image_b": "archive/arc_12_grim_teacher_1912.jpg",
            "label_a": "Mayor Carter Harrison Jr.", "label_b": "1912 Safety Lesson Cartoon",
            "weight": 1.30, "z0": 1.00, "z1": 1.08,
            "overlays": [{"type": "rodape", "title": "By 3:30 PM · 575 Dead Inside an Intact Marble Hall", "subtitle": "27 more perished in hospitals — bringing the final toll to 602", "start": 0.6}],
        },
    ], archive_by_path)

    # ---- CHAPTER 4: PANIC BARS & TODAY ----
    chapters.append({"start": round(b6["chapter_card_start"], 2), "title": "4. No Prison Time — Yet the Invention That Saved Millions"})
    foley_cues.append({"t": round(b6["chapter_card_start"] + 0.15, 2), "type": "parchment", "gain": 0.55})
    end_screen_start = round(total_dur - 19.5, 3)

    scenes.append({
        "id": "s21_ch4_card", "type": "chapter_card",
        "duration": round(b6["chapter_card_end"] - b6["chapter_card_start"], 3),
        "card": b6["chapter_card"], "soft_fade": True,
    })
    scenes += split_segment(b6["chapter_card_end"], end_screen_start, [
        {
            "id": "s22_ch4_montrose_memorial", "type": "today", "image": "today/today_05_montrose_memorial.jpg",
            "frame_style": "photo",
            "weight": 1.15, "z0": 1.00, "z1": 1.12,
            "overlays": [{"type": "rodape", "title": "Not a Single Executive Served a Day in Prison", "subtitle": "Yet public fury rewrote public-building fire laws overnight", "start": 0.6}],
        },
        {
            "id": "s23_ch4_panic_bar_map", "type": "map", "image": "maps/map_06_panic_bar_blueprint.jpg",
            "weight": 1.35, "z0": 1.00, "z1": 1.12,
            "overlays": [{"type": "rodape", "title": "1908: Carl Prinzler Invents the Panic Crash Bar", "subtitle": "One lean of body weight pops outward exit doors open instantly", "start": 0.6}],
        },
        {
            "id": "s24_ch4_crash_bars_today", "type": "today", "image": "today/today_04_automatic_bar_doors.jpg",
            "frame_style": "fullbleed",
            "weight": 1.20, "z0": 1.02, "z1": 1.14,
            "overlays": [{"type": "rodape", "title": "Outward Doors · Glowing Exit Signs · Roof Smoke Vents", "subtitle": "Adopted across America and Europe within months of Chicago's grief", "start": 0.6}],
        },
        {
            "id": "s25_ch4_death_alley_nederlander_pair", "type": "composite_pair",
            "image": "today/today_01_death_alley.jpg", "image_b": "today/today_02_oriental_nederlander.jpg",
            "label_a": "Death Alley (Couch Place) Today", "label_b": "Nederlander Theatre on Same Lot",
            "weight": 1.30, "z0": 1.00, "z1": 1.08,
            "overlays": [{"type": "rodape", "title": "TODAY · West Randolph Street, Chicago", "subtitle": "The quiet brick alley behind the theater still carries its grim name", "start": 0.6}],
        },
        {
            "id": "s26_ch4_chicago_theatre_then_now", "type": "then_now",
            "image": "today/today_06_chicago_theatre_ext.jpg", "image_b": "today/today_07_chicago_theatre_int.jpg",
            "frame_style_a": "fullbleed", "frame_style_b": "fullbleed",
            "weight": 1.25, "z0": 1.02, "z1": 1.14,
            "overlays": [{"type": "rodape", "title": "Every Crash Bar Honors 602 Lives Lost in 1903", "subtitle": "A hidden safety revolution you touch every single week", "start": 0.6}],
        },
    ], archive_by_path)

    scenes.append({
        "id": "s27_end_screen", "type": "end_screen",
        "duration": round(total_dur - end_screen_start, 3),
        "headline": "HEARTLAND MAPPED",
        "subline": "Had you ever heard of Chicago's 1903 Iroquois Theatre Fire? Comment below!",
        "left_label": "WATCH NEXT: 1915 SS EASTLAND (CHICAGO)",
        "right_label": "PLAYLIST: HEARTLAND DISASTERS",
    })

    spec = {
        "episode": "lf10_iroquois_theatre_fire_1903",
        "title": script["title"],
        "output_mp4": "video.mp4",
        "remaster_audio": False,
        "chapters": chapters,
        "foley_cues": foley_cues,
        "silence_dips": silence_dips,
        "scenes": scenes,
    }
    (EP / "longform_spec.json").write_text(json.dumps(spec, indent=2, ensure_ascii=False), encoding="utf-8")

    ch_lines = [f"{fmt_mmss(c['start'])} {c['title']}" for c in chapters]
    midroll_lines = [f"  - {fmt_mmss(c['start'])} ({c['title']})" for c in chapters[3:5]]
    src_lines = [f"- {s['label']}: {s['url']}" for s in script["research_sources"]]
    cc_credits = [f"- {info['caption']} — {info['artist']} ({info['license']}): {info['page_url']}" for info in archive_by_path.values() if "cc by" in info["license"].lower()]

    yt_txt = f"""================================================================================
HEARTLAND MAPPED — LONGO #10 (TERCA-FEIRA 12/01/2027)
THE 1903 IROQUOIS THEATRE FIRE: HOW 'FIREPROOF' DOORS KILLED 602 IN 15 MINUTES
================================================================================

DATA E HORARIO OFICIAIS (GRADE FIXA):
Terca-feira, 12/01/2027 — 09:00 (Horario de Roraima — YouTube + Facebook simultaneos!)

PASTA NO GOOGLE DRIVE:
[PENDENTE UPLOAD]

ARQUIVOS DESTE KIT:
- video.mp4 (1920x1080 | 24 FPS | {fmt_mmss(total_dur)} | -14 LUFS | Fish Audio Ethan)
- legendas.srt (Ingles revisado — subir em Subtitles -> English (United States) no YT e no FB!)
- thumbnail_a_map.jpg (1280x720 — Variante A ilustracao '"FIREPROOF" KILLED 602 IN 15 MIN')
- thumbnail_b_archive.jpg (1280x720 — Variante B foto historica Iroquois 1903 '602 DEAD LOCKED INSIDE')
- fontes_imagens.txt & fontes_musica.txt

--------------------------------------------------------------------------------
1. YOUTUBE — TITULO (COPIAR E COLAR — 78 caracteres)
--------------------------------------------------------------------------------
The 1903 Iroquois Theatre Fire: How 'Fireproof' Doors Killed 602 in 15 Minutes

(Alternativa A/B: Why Every Public Exit Door Opens Outward: Chicago's Forgotten 1903 Tragedy)

--------------------------------------------------------------------------------
2. YOUTUBE — DESCRICAO (COPIAR E COLAR)
--------------------------------------------------------------------------------
Every time you push open a steel panic bar to exit a school, movie theater, or stadium, you are touching a lifesaving invention born from fifteen minutes of pure terror in downtown Chicago.

On December 30, 1903, nearly 2,000 mothers, teachers, and children on Christmas break packed into the gleaming new Iroquois Theatre—advertised across Chicago as "Absolutely Fireproof." Fifteen minutes later, 602 people were dead—twice the death toll of the 1871 Great Chicago Fire—trapped by nailed-shut roof vents, a jammed curtain, locked balcony gates, and inward-opening doors. Discover how vaudeville star Eddie Foy risked his life onstage, why not a single executive served prison time, and how Indianapolis hardware salesman Carl Prinzler invented the panic crash bar in 1908 so no crowd would ever be trapped behind inward doors again.

CHAPTERS:
{chr(10).join(ch_lines)}

HISTORICAL SOURCES & ARCHIVES:
{chr(10).join(src_lines)}

IMAGE CREDITS (CREATIVE COMMONS & PUBLIC DOMAIN):
{chr(10).join(cc_credits)}

Had you ever heard the story of Chicago's 1903 Iroquois Theatre Fire? Tell us which state you're watching from down in the comments!

#IroquoisTheatreFire #ChicagoHistory #PanicBar #FireSafetyHistory #MidwestHistory #ForgottenHistory #AmericanHistory #HeartlandMapped

--------------------------------------------------------------------------------
3. FACEBOOK NATIVO 16:9 — TITULO E LEGENDA (PUBLICAR JUNTO TER 12/01 09:00 RR!)
--------------------------------------------------------------------------------
TITULO FACEBOOK:
Why Every Exit Door Opens Outward — The Forgotten 1903 Chicago Fire That Killed 602

LEGENDA FACEBOOK:
Every time you push a metal crash bar to walk out of a theater, school, or store, you are touching a safety device born from 15 minutes of horror in downtown Chicago. 🔥🚪

On December 30, 1903, nearly 2,000 mothers, teachers, and children packed into the brand-new Iroquois Theatre—billed as "Absolutely Fireproof." Fifteen minutes later, 602 people were dead—TWICE the death toll of the Great Chicago Fire! Why? Roof smoke vents were nailed shut, balcony gates were locked, and exit doors opened INWARD against the rushing crowd. Even worse, not one executive ever spent a day in prison—yet out of that grief came modern outward exit doors, lit exit signs, and the 1908 panic bar that has saved millions of lives worldwide.

Watch the full 8-minute documentary right here—had you ever heard this story? 👇

#IroquoisTheatre #ChicagoHistory #ForgottenHistory #MidwestHistory #USHistory #FireSafety #HeartlandMapped

--------------------------------------------------------------------------------
4. COMENTARIO PREPARADO / FIXADO (YT + FB — 5 MIN APOS PUBLICAR)
--------------------------------------------------------------------------------
Twice as deadly as the Great Chicago Fire, in just 15 minutes—and not a single executive went to prison! Yet every push-bar exit door you walk through today honors those 602 lives. Had you ever heard of the 1903 Iroquois Theatre Fire? Drop your state below! 👇🚪

--------------------------------------------------------------------------------
5. TAGS DO YOUTUBE STUDIO
--------------------------------------------------------------------------------
iroquois theatre fire 1903, chicago death alley, panic bar invention history, why exit doors open outward, carl prinzler von duprin, eddie foy iroquois theatre, deadliest building fire us history, chicago forgotten disasters, december 30 1903 chicago, midwest history documentary, heartland mapped

--------------------------------------------------------------------------------
6. CHECKLIST YOUTUBE STUDIO & FACEBOOK (TER 12/01 · 09:00 RR)
--------------------------------------------------------------------------------
- Publico: "Nao, nao e conteudo para criancas" (Not made for kids).
- Legendas: subir `legendas.srt` em English (United States) no YouTube E no Facebook!
- Miniaturas YT (Test & Compare): subir `thumbnail_a_map.jpg` vs `thumbnail_b_archive.jpg`! (No Facebook usar `thumbnail_a_map.jpg`.)
- Playlist YT: adicionar na playlist "Heartland Disasters".
- Tela final YT (ultimos 20s): Card esquerdo -> Longo #05 SS Eastland (Chicago 1915) | Card direito -> Playlist "Heartland Disasters".
- Mid-rolls manuais (se monetizado):
{chr(10).join(midroll_lines)}
"""
    (EP / "youtube.txt").write_text(yt_txt, encoding="utf-8")

    t_arch = sum(s["duration"] for s in scenes if s["type"] in ("archive", "today", "then_now", "composite_pair"))
    t_map = sum(s["duration"] for s in scenes if s["type"] == "map")
    t_content = sum(s["duration"] for s in scenes if s["type"] != "end_screen")
    print(f"Built Longo 10 (Iroquois Theatre) spec: {len(scenes)} scenes, total={sum(s['duration'] for s in scenes):.2f}s (audio={total_dur:.2f}s)")
    print(f"Visual Mix preview: archive+today={100*t_arch/t_content:.1f}%, house_map={100*t_map/t_content:.1f}%")
    for cl in ch_lines:
        print(" ", cl)


if __name__ == "__main__":
    main()
