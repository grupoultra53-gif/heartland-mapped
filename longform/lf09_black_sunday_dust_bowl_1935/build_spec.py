"""
Builds `longform_spec.json`, polishes `legendas.srt`, renders 2 Test & Compare thumbnails,
and exports `youtube.txt` for Longform 09 (Fri 08/01/2027 · 09:00 RR YT + FB):
"Black Sunday 1935: The Day a 1,000-Mile Wall of Dirt Erased Daylight"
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
    txt = txt.replace("10 ,000", "10,000").replace("10\n,000", "10,000")
    fixes = [
        ("cruise dug", "crews dug"),
        ("sunny day and weeks", "sunny day in weeks"),
        ("wetbed sheets", "wet bedsheets"),
        ("plain states", "Plains states"),
        ("Landmarks Soil Conservation Act", "landmark Soil Conservation Act"),
        ("planes farmers", "Plains farmers"),
        ("shelterbell", "shelterbelt"),
        ("Samarran County", "Cimarron County"),
        ("mile-square-section", "mile-square section"),
        ("2.40 PM", "2:40 PM"),
        ("2.30 PM", "2:30 PM"),
        ("dust bowl", "Dust Bowl"),
        ("black sunday", "Black Sunday"),
        ("black blizzard", "Black Blizzard"),
        ("soil conservation act", "Soil Conservation Act"),
        ("soil conservation service", "Soil Conservation Service"),
        ("hugh hammond bennett", "Hugh Hammond Bennett"),
        ("robert geiger", "Robert Geiger"),
        ("guymon", "Guymon"),
        ("boise city", "Boise City"),
        ("cimarron county", "Cimarron County"),
        ("route 66", "Route 66"),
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
        ts_line = lns[1]
        t0, t1 = [_parse_ts(x.strip()) for x in ts_line.split("-->")]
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

        if sc["type"] not in ("chapter_card", "graphic", "end_screen"):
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


def build_lf09_thumbnails():
    if (EP / "thumb_a_base.jpg").exists():
        lines_a = [
            ("THE DAY", (255, 252, 242)),
            ("SUNLIGHT", (255, 206, 46)),
            ("VANISHED", (255, 252, 242)),
        ]
        bt.build_thumb(EP / "thumb_a_base.jpg", EP / "thumbnail_a_map.jpg", lines_a, badge="APRIL 14, 1935")

    src_p = EP / "archive" / "arc_01_stratford_wall_1935.jpg"
    if src_p.exists():
        src = Image.open(src_p).convert("RGB")
        w, h = src.size
        scale = 720.0 / float(h)
        nw = int(round(w * scale))
        resized = src.resize((nw, 720), Image.Resampling.LANCZOS)
        resized = ImageEnhance.Contrast(resized).enhance(1.24)
        canvas = Image.new("RGB", (1280, 720), (18, 16, 14))
        paste_x = max(0, 1280 - nw + 150)
        canvas.paste(resized, (paste_x, 0))
        px = canvas.load()
        fade_start = max(0, paste_x - 20)
        fade_end = min(1280, paste_x + 350)
        for x in range(fade_start, fade_end):
            t = (x - fade_start) / float(max(1, fade_end - fade_start))
            t = t * t * (3.0 - 2.0 * t)
            for y in range(720):
                r, g, b = px[x, y]
                px[x, y] = (
                    int(18 * (1 - t) + r * t),
                    int(16 * (1 - t) + g * t),
                    int(14 * (1 - t) + b * t),
                )
        b_base = EP / "thumb_b_archive_base.jpg"
        canvas.save(b_base, quality=95)
        lines_b = [
            ("300 MILLION", (255, 206, 46)),
            ("TONS OF", (255, 252, 242)),
            ("DIRT", (255, 252, 242)),
        ]
        bt.build_thumb(b_base, EP / "thumbnail_b_archive.jpg", lines_b, badge="BLACK SUNDAY · 1935")


def main():
    build_lf09_thumbnails()
    if not (EP / "audio_timings.json").exists():
        print("LF09 Thumbnails built! Waiting for Ethan audio + --audio-only.")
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
    chapters.append({"start": 0.0, "title": "Cold Open: Black Sunday — 300 Million Tons of Topsoil (1935)"})
    foley_cues.append({"t": 0.5, "type": "whoosh", "gain": 0.45})
    silence_dips.append((round(b1["speech_end"] - 4.5, 2), round(b1["speech_end"] - 3.0, 2)))

    scenes += split_segment(0.0, b1["block_end"], [
        {
            "id": "s01_cold_open_black_sunday_map", "type": "map", "image": "maps/map_01_black_sunday_track_1935.jpg",
            "weight": 1.35, "z0": 1.04, "z1": 1.18, "px0": -0.04, "px1": 0.05, "first_cut": 2.3,
            "overlays": [{"type": "stat", "big": "300M TONS", "label": "BLACK SUNDAY · APRIL 14, 1935 · 60 MPH WALL", "pos": "top_left", "start": 0.5, "end": 5.5}],
        },
        {
            "id": "s02_cold_open_stratford_wall", "type": "archive", "image": "archive/arc_01_stratford_wall_1935.jpg",
            "frame_style": "fullbleed",
            "weight": 1.25, "z0": 1.02, "z1": 1.14,
            "overlays": [{"type": "rodape", "title": "A 1,000-Foot-Tall Wall of Pitch-Black Earth", "subtitle": "More soil lifted in one storm than excavated for the Panama Canal", "start": 0.6}],
        },
        {
            "id": "s03_cold_open_spearman", "type": "archive", "image": "archive/arc_02_spearman_black_sunday.jpg",
            "frame_style": "fullbleed",
            "weight": 1.25, "z0": 1.02, "z1": 1.14,
            "overlays": [{"type": "destaque", "lines": ["\"Nature did not create\"", "\"this catastrophe alone.\""], "attribution": "Spearman, Texas — April 14, 1935", "pos": "bottom", "start": 0.7}],
        },
    ], archive_by_path)

    # ---- BLOCK 02: PROMISE MAP ----
    b3 = bmap["03_cap1_the_great_plow_up"]
    foley_cues.append({"t": round(b2["speech_start"] + 0.5, 2), "type": "parchment", "gain": 0.52})
    scenes += split_segment(b1["block_end"], b3["chapter_card_start"], [
        {
            "id": "s04_promise_texas_highway", "type": "archive", "image": "archive/arc_08_texas_panhandle_fsa.jpg",
            "frame_style": "fullbleed",
            "weight": 1.25, "z0": 1.02, "z1": 1.14,
            "overlays": [{"type": "stat", "big": "6 STATES", "label": "MIDDAY TURNED DARKER THAN MIDNIGHT", "pos": "top_left", "start": 0.5}],
        },
        {
            "id": "s05_promise_300m_map", "type": "map", "image": "maps/map_03_300m_tons_to_dc.jpg",
            "weight": 1.25, "z0": 1.00, "z1": 1.12,
            "overlays": [{"type": "rodape", "title": "Heartland Mapped", "subtitle": "How America Broke the Prairie—and the Law That Finally Healed It", "start": 0.6}],
        },
    ], archive_by_path)

    # ---- CHAPTER 1: THE GREAT PLOW-UP ----
    b4 = bmap["04_cap2_april_14_1935"]
    chapters.append({"start": round(b3["chapter_card_start"], 2), "title": "1. The Great Plow-Up: How America Broke the Prairie (1910–1934)"})
    foley_cues.append({"t": round(b3["chapter_card_start"] + 0.15, 2), "type": "parchment", "gain": 0.58})

    scenes.append({
        "id": "s06_ch1_card", "type": "chapter_card",
        "duration": round(b3["chapter_card_end"] - b3["chapter_card_start"], 3),
        "card": b3["chapter_card"], "soft_fade": True,
    })
    scenes += split_segment(b3["chapter_card_end"], b4["chapter_card_start"], [
        {
            "id": "s07_ch1_kansas_harvester", "type": "archive", "image": "archive/arc_11_kansas_wheat_harvester.jpg",
            "frame_style": "photo",
            "weight": 1.25, "z0": 1.00, "z1": 1.12,
            "overlays": [{"type": "rodape", "title": "'Rain Follows the Plow' (1915 to 1930)", "subtitle": "Gasoline tractors ripped up more than 30 million acres of ancient sod", "start": 0.6}],
        },
        {
            "id": "s08_ch1_prairie_roots_map", "type": "map", "image": "maps/map_02_prairie_roots_vs_plow.jpg",
            "weight": 1.40, "z0": 1.00, "z1": 1.14, "px0": -0.04, "px1": 0.04,
            "overlays": [{"type": "rodape", "title": "Six-Foot Buffalo Grass vs. Bare Plowed Dirt", "subtitle": "For 10,000 years, native prairie roots locked the Great Plains in place", "start": 0.6}],
        },
        {
            "id": "s09_ch1_dallas_sd_eroded", "type": "archive", "image": "archive/arc_09_dallas_sd_1936.jpg",
            "frame_style": "fullbleed",
            "weight": 1.25, "z0": 1.02, "z1": 1.14,
            "overlays": [{"type": "rodape", "title": "1931: The Rains Shut Off", "subtitle": "100 million acres of exposed farmland dried into loose powder", "start": 0.6}],
        },
        {
            "id": "s10_ch1_dalhart_farm", "type": "archive", "image": "archive/arc_07_dalhart_farm_1938.jpg",
            "frame_style": "fullbleed",
            "weight": 1.25, "z0": 1.02, "z1": 1.14,
            "overlays": [{"type": "rodape", "title": "Waiting for One Fierce Arctic Front", "subtitle": "Fence lines and farm equipment began disappearing beneath drifted soil", "start": 0.6}],
        },
    ], archive_by_path)

    # ---- CHAPTER 2: APRIL 14, 1935 — BLACK SUNDAY ----
    b5 = bmap["05_cap3_dust_pneumonia_and_washington"]
    chapters.append({"start": round(b4["chapter_card_start"], 2), "title": "2. April 14, 1935: The Day Daylight Vanished"})
    foley_cues.append({"t": round(b4["chapter_card_start"] + 0.15, 2), "type": "parchment", "gain": 0.60})
    foley_cues.append({"t": round(b4["speech_start"] + 34.0, 2), "type": "whoosh", "gain": 0.50})
    silence_dips.append((round(b4["speech_end"] - 5.0, 2), round(b4["speech_end"] - 3.5, 2)))

    scenes.append({
        "id": "s11_ch2_card", "type": "chapter_card",
        "duration": round(b4["chapter_card_end"] - b4["chapter_card_start"], 3),
        "card": b4["chapter_card"], "soft_fade": True,
    })
    scenes += split_segment(b4["chapter_card_end"], b5["chapter_card_start"], [
        {
            "id": "s12_ch2_weather_analysis_pair", "type": "composite_pair",
            "image": "archive/arc_03_weather_map_april_15_1935.jpg", "image_b": "archive/arc_04_beaver_ok_april_1935.jpg",
            "label_a": "April 1935 Arctic Cold Front", "label_b": "Beaver, OK Weather Log",
            "weight": 1.30, "z0": 1.00, "z1": 1.08,
            "overlays": [{"type": "rodape", "title": "2:40 PM · Dodge City, Kansas Goes Pitch Black", "subtitle": "Temperatures fell 25°F in minutes as visibility dropped to zero", "start": 0.6}],
        },
        {
            "id": "s13_ch2_black_sunday_callback", "type": "map", "image": "maps/map_01_black_sunday_track_1935.jpg",
            "intentional_callback": True,
            "weight": 1.25, "z0": 1.06, "z1": 1.18, "px0": 0.00, "px1": 0.04,
            "overlays": [
                {"type": "highlight_ring", "cx": 0.52, "cy": 0.54, "radius": 0.13, "color": "red", "start": 1.0, "end": 5.5},
                {"type": "rodape", "title": "Dodge City · Guymon · Boise City · Amarillo", "subtitle": "Static electricity leaped off barbed wire and shorted car ignitions", "start": 0.6},
            ],
        },
        {
            "id": "s14_ch2_rothstein_cimarron_pair", "type": "composite_pair",
            "image": "archive/arc_05_rothstein_cimarron_walk.jpg", "image_b": "archive/arc_06_cimarron_abandoned_farm.jpg",
            "label_a": "Cimarron County, OK (FSA)", "label_b": "Buried Homestead, OK",
            "weight": 1.35, "z0": 1.00, "z1": 1.08,
            "overlays": [{"type": "rodape", "title": "Wet Sheets Over Windows & Rags Over Mouths", "subtitle": "Razor-fine grit still drifted like black snow across cribs and tables", "start": 0.6}],
        },
        {
            "id": "s15_ch2_texas_county_ok", "type": "archive", "image": "archive/arc_10_texas_county_ok.jpg",
            "frame_style": "photo",
            "weight": 1.20, "z0": 1.00, "z1": 1.12,
            "overlays": [{"type": "rodape", "title": "April 15, 1935: 'The Dust Bowl' Is Named", "subtitle": "Reporter Robert Geiger wired the phrase from Guymon, Oklahoma", "start": 0.6}],
        },
    ], archive_by_path)

    # ---- CHAPTER 3: DUST PNEUMONIA, EXODUS & WASHINGTON ----
    b6 = bmap["06_cap4_healing_and_today"]
    chapters.append({"start": round(b5["chapter_card_start"], 2), "title": "3. Dust Pneumonia, 2.5M Displaced & the Storm Over Congress"})
    foley_cues.append({"t": round(b5["chapter_card_start"] + 0.15, 2), "type": "parchment", "gain": 0.60})
    foley_cues.append({"t": round(b5["speech_start"] + 40.0, 2), "type": "bell", "gain": 0.46})
    silence_dips.append((round(b5["speech_end"] - 5.0, 2), round(b5["speech_end"] - 3.5, 2)))

    scenes.append({
        "id": "s16_ch3_card", "type": "chapter_card",
        "duration": round(b5["chapter_card_end"] - b5["chapter_card_start"], 3),
        "card": b5["chapter_card"], "soft_fade": True,
    })
    scenes += split_segment(b5["chapter_card_end"], b6["chapter_card_start"], [
        {
            "id": "s17_ch3_lange_abandoned", "type": "archive", "image": "archive/arc_12_lange_abandoned_home.jpg",
            "frame_style": "fullbleed",
            "weight": 1.20, "z0": 1.02, "z1": 1.14,
            "overlays": [{"type": "rodape", "title": "Dust Pneumonia & 20-Foot Dunes", "subtitle": "Microscopic silica claimed children & elderly farmworkers across the Plains", "start": 0.6}],
        },
        {
            "id": "s18_ch3_exodus_map", "type": "map", "image": "maps/map_04_route66_exodus.jpg",
            "weight": 1.35, "z0": 1.00, "z1": 1.14, "px0": -0.04, "px1": 0.04,
            "overlays": [{"type": "rodape", "title": "2.5 Million Fled West Along Route 66", "subtitle": "The largest internal migration in United States history", "start": 0.6}],
        },
        {
            "id": "s19_ch3_lange_refugees_pair", "type": "composite_pair",
            "image": "archive/arc_13_lange_refugees_roadside.jpg", "image_b": "archive/arc_14_lange_missouri_family.jpg",
            "label_a": "Oklahoma Refugees (D. Lange)", "label_b": "Midwest Family Bound West",
            "weight": 1.30, "z0": 1.00, "z1": 1.08,
            "overlays": [{"type": "rodape", "title": "Everything Owned Tied to a Model T", "subtitle": "Families left generations of homesteads buried under barren silt", "start": 0.6}],
        },
        {
            "id": "s20_ch3_scale_graphic", "type": "graphic", "graphic_type": "scale_compare",
            "weight": 1.10,
            "headline": "SCALE OF BLACK SUNDAY (APRIL 14, 1935)",
            "left": {"title": "PANAMA CANAL DIG", "value": "240M", "subtitle": "Cubic yards over 10 years"},
            "right": {"title": "BLACK SUNDAY STORM", "value": "300M", "subtitle": "Tons of topsoil in ONE storm"},
        },
        {
            "id": "s21_ch3_bennett_senate_pair", "type": "composite_pair",
            "image": "archive/arc_15_bennett_senate_1935.jpg", "image_b": "archive/arc_16_bennett_south_dakota.jpg",
            "label_a": "Bennett Before U.S. Senate", "label_b": "Inspecting Plains Erosion",
            "weight": 1.35, "z0": 1.00, "z1": 1.08,
            "overlays": [{"type": "rodape", "title": "Kansas Dirt Darkened the U.S. Capitol", "subtitle": "Hugh Hammond Bennett: 'This, gentlemen, is what I have been talking about'", "start": 0.6}],
        },
    ], archive_by_path)

    # ---- CHAPTER 4: HEALING THE HEARTLAND & TODAY ----
    chapters.append({"start": round(b6["chapter_card_start"], 2), "title": "4. How America Healed the Plains & What's Left Today"})
    foley_cues.append({"t": round(b6["chapter_card_start"] + 0.15, 2), "type": "parchment", "gain": 0.55})
    end_screen_start = round(total_dur - 19.5, 3)

    scenes.append({
        "id": "s22_ch4_card", "type": "chapter_card",
        "duration": round(b6["chapter_card_end"] - b6["chapter_card_start"], 3),
        "card": b6["chapter_card"], "soft_fade": True,
    })
    scenes += split_segment(b6["chapter_card_end"], end_screen_start, [
        {
            "id": "s23_ch4_healing_map", "type": "map", "image": "maps/map_05_healing_shelterbelt.jpg",
            "weight": 1.30, "z0": 1.00, "z1": 1.12,
            "overlays": [{"type": "rodape", "title": "April 27, 1935: The Soil Conservation Act", "subtitle": "Signed just 13 days after Black Sunday — launching a 1,000-mile windbreak", "start": 0.6}],
        },
        {
            "id": "s24_ch4_shelterbelt_pair", "type": "composite_pair",
            "image": "archive/arc_17_shelterbelt_nebraska_1938.jpg", "image_b": "archive/arc_18_shelterbelt_windbreak_dpla.jpg",
            "label_a": "Nebraska Shelterbelt (1938)", "label_b": "Plains Windbreak Planting",
            "weight": 1.30, "z0": 1.00, "z1": 1.08,
            "overlays": [{"type": "rodape", "title": "200+ Million Trees & Contour Plowing", "subtitle": "Blowing soil across the Southern Plains fell by more than 60% by 1939", "start": 0.6}],
        },
        {
            "id": "s25_ch4_contour_grassland_pair", "type": "composite_pair",
            "image": "today/today_01_contour_plowing_usda.jpg", "image_b": "today/today_02_cimarron_grassland.jpg",
            "label_a": "USDA Contour Strip Cropping", "label_b": "Cimarron National Grassland",
            "weight": 1.25, "z0": 1.00, "z1": 1.08,
            "overlays": [{"type": "rodape", "title": "Millions of Fragile Acres Returned to Grass", "subtitle": "National Grasslands & strip cropping hold the Plains together today", "start": 0.6}],
        },
        {
            "id": "s26_ch4_today_map", "type": "map", "image": "maps/map_06_dust_bowl_today.jpg",
            "weight": 1.20, "z0": 1.00, "z1": 1.12,
            "overlays": [{"type": "rodape", "title": "Echoes of 1935 Still Visible Across the Plains", "subtitle": "Cimarron County · Dodge City · Shelterbelt tree rows along section roads", "start": 0.6}],
        },
        {
            "id": "s27_ch4_kansas_then_now", "type": "then_now",
            "image": "today/today_03_kansas_wheat_panorama.jpg", "image_b": "today/today_04_kansas_fields_fema.jpg",
            "frame_style_a": "fullbleed", "frame_style_b": "fullbleed",
            "weight": 1.30, "z0": 1.02, "z1": 1.14,
            "overlays": [{"type": "rodape", "title": "TODAY · A Heartland Saved From Darkness", "subtitle": "Modern agriculture built on conservation lessons born on Black Sunday", "start": 0.6}],
        },
    ], archive_by_path)

    scenes.append({
        "id": "s28_end_screen", "type": "end_screen",
        "duration": round(total_dur - end_screen_start, 3),
        "headline": "HEARTLAND MAPPED",
        "subline": "Did anyone in your family live through the Dust Bowl? Tell us below!",
        "left_label": "WATCH NEXT: 1925 TRI-STATE TORNADO",
        "right_label": "PLAYLIST: HEARTLAND DISASTERS",
    })

    spec = {
        "episode": "lf09_black_sunday_dust_bowl_1935",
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
HEARTLAND MAPPED — LONGO #09 (SEXTA-FEIRA 08/01/2027)
BLACK SUNDAY 1935: THE DAY A 1,000-MILE WALL OF DIRT ERASED DAYLIGHT
================================================================================

DATA E HORARIO OFICIAIS (GRADE FIXA):
Sexta-feira, 08/01/2027 — 09:00 (Horario de Roraima — YouTube + Facebook simultaneos!)

PASTA NO GOOGLE DRIVE:
[PENDENTE UPLOAD]

ARQUIVOS DESTE KIT:
- video.mp4 (1920x1080 | 24 FPS | {fmt_mmss(total_dur)} | -14 LUFS | Fish Audio Ethan)
- legendas.srt (Ingles revisado — subir em Subtitles -> English (United States) no YT e no FB!)
- thumbnail_a_map.jpg (1280x720 — Variante A ilustracao "THE DAY SUNLIGHT VANISHED")
- thumbnail_b_archive.jpg (1280x720 — Variante B foto historica 1935 Stratford "300 MILLION TONS OF DIRT")
- fontes_imagens.txt & fontes_musica.txt

--------------------------------------------------------------------------------
1. YOUTUBE — TITULO (COPIAR E COLAR — 68 caracteres)
--------------------------------------------------------------------------------
Black Sunday 1935: The Day a 1,000-Mile Wall of Dirt Erased Daylight

(Alternativa A/B: How One 1935 Dust Storm Lifted More Dirt Than the Panama Canal: Black Sunday)

--------------------------------------------------------------------------------
2. YOUTUBE — DESCRICAO (COPIAR E COLAR)
--------------------------------------------------------------------------------
On the peaceful afternoon of Sunday, April 14, 1935, families across Kansas, Oklahoma, and Texas stepped out of church beneath a clear blue sky—and minutes later watched a 1,000-foot-tall wall of pitch-black earth swallow the sun at 60 mph.

Black Sunday tore an estimated 300 million tons of fertile prairie topsoil straight off the Great Plains—more dirt in ONE storm than crews excavated to build the entire Panama Canal. Yet nature didn't cause the Dust Bowl alone: decades of the reckless "Great Plow-Up" had stripped away 30 million acres of deep-rooted buffalo grass. Discover how Black Sunday turned midday darker than midnight, sparked the Route 66 exodus of 2.5 million people, and forced Congress—after Kansas dust literally darkened the U.S. Capitol—to pass the Soil Conservation Act just 13 days later.

CHAPTERS:
{chr(10).join(ch_lines)}

HISTORICAL SOURCES & ARCHIVES:
{chr(10).join(src_lines)}

IMAGE CREDITS (CREATIVE COMMONS & PUBLIC DOMAIN):
All historical Farm Security Administration (FSA) photographs (Arthur Rothstein, Dorothea Lange), NOAA weather maps, and USDA conservation records are Public Domain or Creative Commons licensed:
{chr(10).join(cc_credits)}

Did anyone in your family live through Black Sunday or the Dust Bowl years—or make the journey west along Route 66? Tell us which state you're watching from down in the comments!

#BlackSunday1935 #DustBowl #GreatPlains #OklahomaHistory #KansasHistory #MidwestHistory #AmericanHistory #ForgottenHistory #HeartlandMapped

--------------------------------------------------------------------------------
3. FACEBOOK NATIVO 16:9 — TITULO E LEGENDA (PUBLICAR JUNTO SEX 08/01 09:00 RR!)
--------------------------------------------------------------------------------
TITULO FACEBOOK:
Black Sunday 1935 — The Storm That Lifted More Dirt Than the Panama Canal

LEGENDA FACEBOOK:
On April 14, 1935, families across Kansas, Oklahoma, and Texas walked out of church into bright sunshine—and minutes later midday turned DARKER THAN MIDNIGHT beneath a 1,000-foot-tall wall of dirt racing at 60 mph. 🌪️🗺️

"Black Sunday" stripped an estimated 300 MILLION TONS of prairie topsoil off the Great Plains—more dirt in a single storm than crews dug to build the entire Panama Canal. Static electricity killed car engines on highways, dust pneumonia claimed lives, and 2.5 million people fled west. What finally made Washington act? A Kansas dust cloud swept 2,000 miles east and darkened the windows of the U.S. Capitol while soil scientist Hugh Hammond Bennett was testifying before Congress!

Watch the full 8-minute documentary right here—and tell us if anyone in your family remembered the Dust Bowl years! 👇

#BlackSunday #DustBowl #Oklahoma #Kansas #TexasPanhandle #GreatPlains #MidwestHistory #USHistory #HeartlandMapped

--------------------------------------------------------------------------------
4. COMENTARIO PREPARADO / FIXADO (YT + FB — 5 MIN APOS PUBLICAR)
--------------------------------------------------------------------------------
300 MILLION TONS of prairie dirt lifted in a single storm—and a dust plume from Kansas literally darkened the U.S. Capitol mid-Senate hearing! Did anyone in your family live through the Dust Bowl years? Drop your state below! 👇🌾

--------------------------------------------------------------------------------
5. TAGS DO YOUTUBE STUDIO
--------------------------------------------------------------------------------
black sunday 1935, dust bowl documentary, april 14 1935 dust storm, great plow up prairie grass, hugh hammond bennett senate dust, soil conservation act 1935, great plains shelterbelt trees, dodge city 1935 black sunday, cimarron county oklahoma dust bowl, dorothea lange dust bowl, route 66 exodus, midwest history, heartland mapped

--------------------------------------------------------------------------------
6. CHECKLIST YOUTUBE STUDIO & FACEBOOK (SEX 08/01 · 09:00 RR)
--------------------------------------------------------------------------------
- Publico: "Nao, nao e conteudo para criancas" (Not made for kids).
- Legendas: subir `legendas.srt` em English (United States) no YouTube E no Facebook!
- Miniaturas YT (Test & Compare): subir `thumbnail_a_map.jpg` vs `thumbnail_b_archive.jpg`! (No Facebook usar `thumbnail_a_map.jpg`.)
- Playlist YT: adicionar na playlist "Heartland Disasters".
- Tela final YT (ultimos 20s): Card esquerdo -> Longo #07 Tri-State Tornado (1925) | Card direito -> Playlist "Heartland Disasters".
- Mid-rolls manuais (se monetizado):
{chr(10).join(midroll_lines)}
"""
    (EP / "youtube.txt").write_text(yt_txt, encoding="utf-8")

    t_arch = sum(s["duration"] for s in scenes if s["type"] in ("archive", "today", "then_now", "composite_pair"))
    t_map = sum(s["duration"] for s in scenes if s["type"] == "map")
    t_content = sum(s["duration"] for s in scenes if s["type"] != "end_screen")
    print(f"Built Longo 9 (Black Sunday Dust Bowl) spec: {len(scenes)} scenes, total={sum(s['duration'] for s in scenes):.2f}s (audio={total_dur:.2f}s)")
    print(f"Visual Mix preview: archive+today={100*t_arch/t_content:.1f}%, house_map={100*t_map/t_content:.1f}%")
    for cl in ch_lines:
        print(" ", cl)


if __name__ == "__main__":
    main()
