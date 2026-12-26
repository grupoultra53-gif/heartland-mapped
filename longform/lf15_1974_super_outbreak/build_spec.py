"""
Builds `longform_spec.json`, polishes `legendas.srt`, renders 2 Test & Compare thumbnails,
and exports `youtube.txt` for Longform 15 (Fri 29/01/2027 · 09:00 RR YT + FB):
"The 1974 Super Outbreak: 148 Tornadoes in 24 Hours & the Scientist Who Changed Radar Forever"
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
        ("xenia", "Xenia"),
        ("wilberforce", "Wilberforce"),
        ("central state university", "Central State University"),
        ("brandenburg", "Brandenburg"),
        ("monticello", "Monticello"),
        ("sayler park", "Sayler Park"),
        ("cincinnati", "Cincinnati"),
        ("louisville", "Louisville"),
        ("cherokee park", "Cherokee Park"),
        ("guin", "Guin"),
        ("tanner", "Tanner"),
        ("tetsuya", "Tetsuya"),
        ("ted fujita", "Ted Fujita"),
        ("fujita", "Fujita"),
        ("bruce boyd", "Bruce Boyd"),
        ("cessna", "Cessna"),
        ("wsr-57", "WSR-57"),
        ("wsr 57", "WSR-57"),
        ("wsr-88d", "WSR-88D"),
        ("wsr 88d", "WSR-88D"),
        ("nexrad", "NEXRAD"),
        ("doppler", "Doppler"),
        ("noaa", "NOAA"),
        ("storm prediction center", "Storm Prediction Center"),
        ("national severe storms laboratory", "National Severe Storms Laboratory"),
        ("norman", "Norman"),
        ("kansas city", "Kansas City"),
        ("ohio valley", "Ohio Valley"),
        ("super outbreak", "Super Outbreak"),
        ("heartland", "Heartland"),
    ]
    for a, b in fixes:
        txt = re.sub(r"\b" + re.escape(a) + r"\b", b, txt, flags=re.IGNORECASE)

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
            import math
            n_g = max(2, int(math.ceil(dur / 5.8)))
            sc["shots"] = [{"t": round(i * dur / n_g, 2), "zoom": round(1.0 + 0.015 * (i % 3), 3)} for i in range(n_g)]
        elif "shots" in sc and sc["type"] not in ("chapter_card", "end_screen"):
            import math
            # Guarantee no static hold ever exceeds 6.2s even on long custom-shot charts
            shs = [sh for sh in sc["shots"] if sh["t"] < dur - 0.8]
            while shs and (dur - shs[-1]["t"]) > 6.2:
                next_t = round(shs[-1]["t"] + 5.2, 2)
                if next_t >= dur - 0.8:
                    break
                z_a = shs[-1].get("end_zoom", shs[-1].get("zoom", 1.0))
                z_b = 1.02 if z_a <= 1.01 else 1.00
                shs.append({"t": next_t, "zoom": z_a, "end_zoom": z_b})
            sc["shots"] = shs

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


def build_lf15_thumbnails():
    if (EP / "thumb_a_base.jpg").exists():
        lines_a = [
            ("148 TWISTERS", (255, 206, 46)),
            ("IN JUST", (255, 252, 242)),
            ("24 HOURS", (255, 252, 242)),
        ]
        bt.build_thumb(EP / "thumb_a_base.jpg", EP / "thumbnail_a_map.jpg", lines_a, badge="SUPER OUTBREAK · 1974")

    src_p = EP / "archive" / "arc_04_xenia_csu_damage.jpg"
    if src_p.exists():
        src = Image.open(src_p).convert("RGB")
        w, h = src.size
        scale = 720.0 / float(h)
        nw = int(round(w * scale))
        resized = src.resize((nw, 720), Image.Resampling.LANCZOS)
        resized = ImageEnhance.Contrast(resized).enhance(1.22)
        canvas = Image.new("RGB", (1280, 720), (16, 18, 22))
        paste_x = max(0, 1280 - nw + 140)
        canvas.paste(resized, (paste_x, 0))
        px = canvas.load()
        fade_start = max(0, paste_x - 20)
        fade_end = min(1280, paste_x + 360)
        for x in range(fade_start, fade_end):
            t = (x - fade_start) / float(max(1, fade_end - fade_start))
            t = t * t * (3.0 - 2.0 * t)
            for y in range(720):
                r, g, b = px[x, y]
                px[x, y] = (int(16 * (1 - t) + r * t), int(18 * (1 - t) + g * t), int(22 * (1 - t) + b * t))
        b_base = EP / "thumb_b_archive_base.jpg"
        canvas.save(b_base, quality=95)
        lines_b = [
            ("30 F4 & F5", (255, 206, 46)),
            ("MONSTERS", (255, 252, 242)),
            ("ONE DAY", (255, 252, 242)),
        ]
        bt.build_thumb(b_base, EP / "thumbnail_b_archive.jpg", lines_b, badge="APRIL 3, 1974 · XENIA, OH")


def main():
    build_lf15_thumbnails()
    if not (EP / "audio_timings.json").exists():
        print("LF15 Thumbnail B built! Waiting for Ethan audio + maps.")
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
    chapters.append({"start": 0.0, "title": "Cold Open: 148 Tornadoes in 24 Hours (April 3, 1974)"})
    foley_cues.append({"t": 0.5, "type": "whoosh", "gain": 0.45})
    silence_dips.append((round(b1["speech_end"] - 4.5, 2), round(b1["speech_end"] - 3.0, 2)))

    scenes += split_segment(0.0, b1["block_end"], [
        {
            "id": "s01_cold_open_13_states_map", "type": "map", "image": "maps/map_01_1974_148_tornadoes_map.jpg",
            "weight": 1.30, "z0": 1.04, "z1": 1.18, "px0": -0.04, "px1": 0.04, "first_cut": 2.3,
            "overlays": [{"type": "stat", "big": "148 TWISTERS", "label": "APRIL 3–4, 1974 · 13 STATES IN 24 HOURS", "pos": "top_left", "start": 0.5, "end": 5.5}],
        },
        {
            "id": "s02_cold_open_xenia_f5", "type": "archive", "image": "archive/arc_01_xenia_tornado_1974.jpg",
            "frame_style": "fullbleed",
            "weight": 1.30, "z0": 1.02, "z1": 1.14,
            "overlays": [{"type": "rodape", "title": "30 Monster F4 & F5 Tornadoes in One Single Day", "subtitle": "Half of Xenia, Ohio vanished in minutes — 315+ dead, 6,000 injured", "start": 0.6}],
        },
        {
            "id": "s03_cold_open_fujita", "type": "archive", "image": "archive/arc_12_fujita_portrait_1972.jpg",
            "frame_style": "photo",
            "weight": 1.20, "z0": 1.00, "z1": 1.12,
            "overlays": [{"type": "destaque", "lines": ["\"One scientist in a tiny Cessna\"", "\"changed weather radar forever.\""], "attribution": "Dr. Tetsuya 'Ted' Fujita — University of Chicago", "pos": "bottom", "start": 0.7}],
        },
    ], archive_by_path)

    # ---- BLOCK 02: PROMISE MAP ----
    b3 = bmap["03_cap1_loaded_gun_atmosphere"]
    foley_cues.append({"t": round(b2["speech_start"] + 0.5, 2), "type": "parchment", "gain": 0.52})
    scenes += split_segment(b1["block_end"], b3["chapter_card_start"], [
        {
            "id": "s04_promise_radar_pair", "type": "composite_pair",
            "image": "archive/arc_14_wsr57_console.jpg", "image_b": "archive/arc_07_xenia_hook_echo.jpg",
            "label_a": "1950s WSR-57 Radar Console", "label_b": "1974 Monochrome Hook Echo",
            "weight": 1.30, "z0": 1.00, "z1": 1.08,
            "overlays": [{"type": "stat", "big": "BLIND RADAR", "label": "1974 SCREENS COULD NOT MEASURE WIND ROTATION", "pos": "top_left", "start": 0.5}],
        },
        {
            "id": "s05_promise_loaded_gun_map", "type": "map", "image": "maps/map_02_loaded_gun_air_masses.jpg",
            "weight": 1.00, "z0": 1.00, "z1": 1.12,
            "overlays": [{"type": "rodape", "title": "Heartland Mapped", "subtitle": "Xenia, Brandenburg, Dr. Ted Fujita & Today's NEXRAD Doppler Shield", "start": 0.6}],
        },
    ], archive_by_path)

    # ---- CHAPTER 1: THE LOADED GUN ATMOSPHERE ----
    b4 = bmap["04_cap2_xenia_brandenburg_monticello"]
    chapters.append({"start": round(b3["chapter_card_start"], 2), "title": "1. April 3, 1974 — The 'Loaded Gun' Over the Heartland"})
    foley_cues.append({"t": round(b3["chapter_card_start"] + 0.15, 2), "type": "parchment", "gain": 0.58})

    scenes.append({
        "id": "s06_ch1_card", "type": "chapter_card",
        "duration": round(b3["chapter_card_end"] - b3["chapter_card_start"], 3),
        "card": b3["chapter_card"], "soft_fade": True,
    })
    scenes += split_segment(b3["chapter_card_end"], b4["chapter_card_start"], [
        {
            "id": "s07_ch1_surface_analysis", "type": "archive", "image": "archive/arc_10_surface_analysis_21gmt.jpg",
            "frame_style": "photo",
            "weight": 1.25, "z0": 1.00, "z1": 1.12,
            "overlays": [{"type": "rodape", "title": "Three Incompatible Air Masses + 140 MPH Jet Stream", "subtitle": "Gulf moisture, dry desert air & howling shear collided across the Ohio Valley", "start": 0.6}],
        },
        {
            "id": "s08_ch1_wsr57_and_wpafb", "type": "composite_pair",
            "image": "archive/arc_15_wsr57_antenna.jpg", "image_b": "archive/arc_06_xenia_wright_patterson_radar.jpg",
            "label_a": "Pre-Doppler WSR-57 Dish", "label_b": "Wright-Patterson 4:40 PM Radar",
            "weight": 1.35, "z0": 1.00, "z1": 1.08,
            "overlays": [{"type": "rodape", "title": "No Doppler Wind Velocity · Relying on Rotary-Phone Spotters", "subtitle": "Dozens of rural counties had zero outdoor sirens when power failed", "start": 0.6}],
        },
        {
            "id": "s09_ch1_outbreak_map_callback", "type": "map", "image": "maps/map_01_1974_148_tornadoes_map.jpg",
            "intentional_callback": True,
            "weight": 1.00, "z0": 1.04, "z1": 1.16, "px0": -0.03, "px1": 0.03,
            "overlays": [
                {"type": "highlight_ring", "cx": 0.56, "cy": 0.48, "radius": 0.14, "color": "red", "start": 0.8, "end": 5.5},
                {"type": "rodape", "title": "Three Massive Squall Lines Erupted Simultaneously", "subtitle": "At peak intensity, 15 tornadoes were carving across America at once", "start": 0.6},
            ],
        },
    ], archive_by_path)

    # ---- CHAPTER 2: XENIA, BRANDENBURG & MONTICELLO ----
    b5 = bmap["05_cap3_dr_ted_fujita_survey"]
    chapters.append({"start": round(b4["chapter_card_start"], 2), "title": "2. Xenia, Monticello & Brandenburg — The Monster F5s"})
    foley_cues.append({"t": round(b4["chapter_card_start"] + 0.15, 2), "type": "parchment", "gain": 0.60})
    foley_cues.append({"t": round(b4["speech_start"] + 28.0, 2), "type": "whoosh", "gain": 0.50})
    silence_dips.append((round(b4["speech_end"] - 5.0, 2), round(b4["speech_end"] - 3.5, 2)))

    scenes.append({
        "id": "s10_ch2_card", "type": "chapter_card",
        "duration": round(b4["chapter_card_end"] - b4["chapter_card_start"], 3),
        "card": b4["chapter_card"], "soft_fade": True,
    })
    scenes += split_segment(b4["chapter_card_end"], b5["chapter_card_start"], [
        {
            "id": "s11_ch2_xenia_path_map", "type": "map", "image": "maps/map_03_xenia_f5_corridor_map.jpg",
            "weight": 1.35, "z0": 1.00, "z1": 1.14, "px0": -0.04, "px1": 0.04,
            "overlays": [{"type": "rodape", "title": "4:40 PM · Xenia, Ohio Hit by a Half-Mile-Wide F5 Monster", "subtitle": "Zero sirens · 1,400+ buildings flattened · 32 dead · CSU & Wilberforce slammed", "start": 0.6}],
        },
        {
            "id": "s12_ch2_xenia_damage_pair", "type": "composite_pair",
            "image": "archive/arc_03_xenia_centerville_1974.jpg", "image_b": "archive/arc_04_xenia_csu_damage.jpg",
            "label_a": "Xenia F5 Funnel Approaching", "label_b": "Central State University Ruins",
            "weight": 1.35, "z0": 1.00, "z1": 1.08,
            "overlays": [{"type": "rodape", "title": "School Buses Hurled Straight Onto the High School Stage", "subtitle": "Students rehearsing a play sprinted into hallways seconds before impact", "start": 0.6}],
        },
        {
            "id": "s13_ch2_brandenburg_pair", "type": "composite_pair",
            "image": "archive/arc_08_brandenburg_bus_garage.jpg", "image_b": "archive/arc_09_brandenburg_devastation.jpg",
            "label_a": "Brandenburg, KY Bus Garage", "label_b": "Brandenburg F5 (31 Dead)",
            "weight": 1.35, "z0": 1.00, "z1": 1.08,
            "overlays": [{"type": "rodape", "title": "Brandenburg F5 · Monticello 121-Mile F4 · Louisville F4", "subtitle": "Guin & Tanner, Alabama suffered two violent F5 strikes 30 minutes apart", "start": 0.6}],
        },
    ], archive_by_path)

    # ---- CHAPTER 3: DR. TED FUJITA AERIAL SURVEY ----
    b6 = bmap["06_cap4_nexrad_and_today"]
    chapters.append({"start": round(b5["chapter_card_start"], 2), "title": "3. Dr. Ted Fujita's Aerial Survey Changes Meteorology"})
    foley_cues.append({"t": round(b5["chapter_card_start"] + 0.15, 2), "type": "parchment", "gain": 0.60})
    silence_dips.append((round(b5["speech_end"] - 5.0, 2), round(b5["speech_end"] - 3.5, 2)))

    scenes.append({
        "id": "s14_ch3_card", "type": "chapter_card",
        "duration": round(b5["chapter_card_end"] - b5["chapter_card_start"], 3),
        "card": b5["chapter_card"], "soft_fade": True,
    })
    scenes += split_segment(b5["chapter_card_end"], b6["chapter_card_start"], [
        {
            "id": "s15_ch3_scale_graphic", "type": "graphic", "graphic_type": "scale_compare",
            "weight": 1.15,
            "headline": "APRIL 3–4, 1974 SUPER OUTBREAK BY THE NUMBERS",
            "left": {"title": "TOTAL TORNADOES", "value": "148", "subtitle": "2,600+ combined miles of damage scars"},
            "right": {"title": "VIOLENT F4 / F5", "value": "30", "subtitle": "More violent twisters in 24 hrs than multi-year totals"},
        },
        {
            "id": "s16_ch3_fujita_atlas_pair", "type": "composite_pair",
            "image": "archive/arc_13_fujita_1977.jpg", "image_b": "archive/arc_11_fujita_color_map_monticello.jpg",
            "label_a": "Dr. Tetsuya 'Ted' Fujita", "label_b": "Fujita's 121-Mile Monticello Track",
            "weight": 1.35, "z0": 1.00, "z1": 1.08,
            "overlays": [{"type": "rodape", "title": "Months in a Small Cessna Mapping 2,600 Miles of Scars", "subtitle": "Studying cycloid cornfield marks & 16-year-old Bruce Boyd's 8mm film", "start": 0.6}],
        },
        {
            "id": "s17_ch3_multivortex_cutaway", "type": "map", "image": "maps/map_04_multivortex_suction_diagram.jpg",
            "weight": 1.10, "z0": 1.00, "z1": 1.03,
            "shots": [{"t": 0.0, "zoom": 1.00, "end_zoom": 1.02}, {"t": 5.2, "zoom": 1.02, "end_zoom": 1.04}, {"t": 10.4, "zoom": 1.04, "end_zoom": 1.02}, {"t": 15.6, "zoom": 1.02, "end_zoom": 1.00}],
            "overlays": [{"type": "rodape", "title": "The Multi-Vortex Breakthrough · 260+ MPH Suction Vortices", "subtitle": "Solved why one house vanished to its slab while the neighbor stood intact", "start": 0.6}],
        },
        {
            "id": "s18_ch3_xenia_aerial", "type": "archive", "image": "archive/arc_05_xenia_wilberforce_aerial.jpg",
            "frame_style": "photo",
            "weight": 1.15, "z0": 1.00, "z1": 1.14,
            "overlays": [{"type": "rodape", "title": "The Rosetta Stone of Modern Severe-Storm Science", "subtitle": "Proved once and for all that 1950s radar was dangerously obsolete", "start": 0.6}],
        },
    ], archive_by_path)

    # ---- CHAPTER 4: NEXRAD DOPPLER & TODAY ----
    chapters.append({"start": round(b6["chapter_card_start"], 2), "title": "4. From 1974 to NEXRAD Doppler Radar Today"})
    foley_cues.append({"t": round(b6["chapter_card_start"] + 0.15, 2), "type": "parchment", "gain": 0.55})
    end_screen_start = round(total_dur - 19.5, 3)

    scenes.append({
        "id": "s19_ch4_card", "type": "chapter_card",
        "duration": round(b6["chapter_card_end"] - b6["chapter_card_start"], 3),
        "card": b6["chapter_card"], "soft_fade": True,
    })
    scenes += split_segment(b6["chapter_card_end"], end_screen_start, [
        {
            "id": "s20_ch4_radar_evolution_chart", "type": "map", "image": "maps/map_05_1974_vs_nexrad_leadtime.jpg",
            "weight": 1.05, "z0": 1.00, "z1": 1.03,
            "shots": [{"t": 0.0, "zoom": 1.00, "end_zoom": 1.02}, {"t": 5.2, "zoom": 1.02, "end_zoom": 1.04}, {"t": 10.4, "zoom": 1.04, "end_zoom": 1.02}, {"t": 15.6, "zoom": 1.02, "end_zoom": 1.00}],
            "overlays": [{"type": "rodape", "title": "Warning Lead Times Leaped From Minutes to 13–15 Minutes", "subtitle": "NEXRAD WSR-88D Doppler radar reads wind spin directly inside storm clouds", "start": 0.6}],
        },
        {
            "id": "s21_ch4_nexrad_and_radio", "type": "composite_pair",
            "image": "today/today_01_nexrad_dome.jpg", "image_b": "today/today_04_noaa_weather_radio_ky.jpg",
            "label_a": "NEXRAD WSR-88D Doppler Dome", "label_b": "NOAA Weather Radio Network",
            "weight": 1.30, "z0": 1.00, "z1": 1.08,
            "overlays": [{"type": "rodape", "title": "The Nationwide Shield Built From April 3, 1974", "subtitle": "Outdoor sirens, NOAA Weather Radio, SPC outlooks & smartphone alerts", "start": 0.6}],
        },
        {
            "id": "s22_ch4_heartland_shield_map", "type": "map", "image": "maps/map_06_nexrad_heartland_shield.jpg",
            "weight": 1.25, "z0": 1.00, "z1": 1.12,
            "overlays": [{"type": "rodape", "title": "Protecting Millions of Midwest Families Every Spring", "subtitle": "Gleaming Doppler domes stand watch over every state struck in 1974", "start": 0.6}],
        },
        {
            "id": "s23_ch4_xenia_rebuilt_pair", "type": "then_now",
            "image": "today/today_03_xenia_2010_path.jpg", "image_b": "today/today_02_xenia_tornado_marker.jpg",
            "frame_style_a": "fullbleed", "frame_style_b": "fullbleed",
            "weight": 1.35, "z0": 1.02, "z1": 1.14,
            "overlays": [{"type": "rodape", "title": "TODAY · Rebuilt Xenia, Ohio & the 1974 Tornado Memorial", "subtitle": "Honoring the 315 lives lost — and the millions saved by modern radar", "start": 0.6}],
        },
    ], archive_by_path)

    scenes.append({
        "id": "s24_end_screen", "type": "end_screen",
        "duration": round(total_dur - end_screen_start, 3),
        "headline": "HEARTLAND MAPPED",
        "subline": "Do you or your family remember April 3, 1974? Tell us below!",
        "left_label": "WATCH NEXT: 1925 TRI-STATE TORNADO",
        "right_label": "PLAYLIST: HEARTLAND DISASTERS",
    })

    spec = {
        "episode": "lf15_1974_super_outbreak",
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
HEARTLAND MAPPED — LONGO #15 (SEXTA-FEIRA 29/01/2027)
THE 1974 SUPER OUTBREAK: 148 TORNADOES IN 24 HOURS & THE DOPPLER REVOLUTION
================================================================================

DATA E HORARIO OFICIAIS (GRADE FIXA):
Sexta-feira, 29/01/2027 — 09:00 (Horario de Roraima — YouTube + Facebook simultaneos!)

PASTA NO GOOGLE DRIVE:
[PENDENTE UPLOAD]

ARQUIVOS DESTE KIT:
- video.mp4 (1920x1080 | 24 FPS | {fmt_mmss(total_dur)} | -14 LUFS | Fish Audio Ethan)
- legendas.srt (Ingles revisado — subir em Subtitles -> English (United States) no YT e no FB!)
- thumbnail_a_map.jpg (1280x720 — Variante A ilustracao '148 TWISTERS IN JUST 24 HOURS')
- thumbnail_b_archive.jpg (1280x720 — Variante B foto real Xenia F5 '30 F4 & F5 MONSTERS · ONE DAY')
- fontes_imagens.txt & fontes_musica.txt

--------------------------------------------------------------------------------
1. YOUTUBE — TITULO (COPIAR E COLAR — 92 caracteres)
--------------------------------------------------------------------------------
The 1974 Super Outbreak: 148 Tornadoes in 24 Hours & the Scientist Who Changed Radar Forever

(Alternativa A/B: 148 Tornadoes in One Day: How the 1974 Super Outbreak Built Modern Doppler Radar)

--------------------------------------------------------------------------------
2. YOUTUBE — DESCRICAO (COPIAR E COLAR)
--------------------------------------------------------------------------------
Between noon on April 3, 1974 and sunrise the next morning, 148 tornadoes ripped across 13 U.S. states and Ontario—including 30 violent F4 and F5 monsters, more extreme tornadoes in 24 hours than America normally sees across several years combined.

At 4:40 PM, an F5 multi-vortex tornado struck Xenia, Ohio with zero working outdoor sirens, flattening half the town and killing 32 residents while twin catastrophes struck Brandenburg, Kentucky, Monticello, Indiana, and Alabama. Discover how University of Chicago scientist Dr. Tetsuya "Ted" Fujita chartered small Cessnas to map 2,600 miles of scars, proved the existence of lethal multi-vortex suction vortices, and sparked the nationwide NEXRAD Doppler radar network that protects every Heartland family today.

CHAPTERS:
{chr(10).join(ch_lines)}

HISTORICAL SOURCES & ARCHIVES:
{chr(10).join(src_lines)}

IMAGE CREDITS (CREATIVE COMMONS & PUBLIC DOMAIN):
{chr(10).join(cc_credits)}

Do you—or anyone in your family—remember where you were on April 3, 1974? Tell us which state you're watching from down in the comments!

#1974SuperOutbreak #XeniaTornado #TedFujita #DopplerRadar #NEXRAD #TornadoHistory #MidwestHistory #WeatherHistory #HeartlandMapped

--------------------------------------------------------------------------------
3. FACEBOOK NATIVO 16:9 — TITULO E LEGENDA (PUBLICAR JUNTO SEX 29/01 09:00 RR!)
--------------------------------------------------------------------------------
TITULO FACEBOOK:
148 Tornadoes in 24 Hours — How the 1974 Super Outbreak Changed Weather Radar Forever

LEGENDA FACEBOOK:
Between noon on April 3, 1974 and sunrise the next morning, 148 TORNADOES tore across 13 states—including 30 violent F4 and F5 monsters and 15 funnels on the ground AT THE EXACT SAME MINUTE! 🌪️🗺️

Half of Xenia, Ohio vanished with ZERO working sirens, Brandenburg, Kentucky lost 31 residents, and Monticello, Indiana endured a 121-mile monster while forecasters watched grainy 1950s radar screens that couldn't even see wind rotation. Discover how Dr. Ted Fujita's aerial Cessna survey uncovered multi-vortex tornadoes—and built today's life-saving NEXRAD Doppler radar domes!

Watch the full 8-minute documentary right here—and tell us if you or your family remember April 3, 1974! 👇

#1974SuperOutbreak #XeniaOhio #BrandenburgKY #TornadoHistory #MidwestHistory #TedFujita #WeatherHistory #HeartlandMapped

--------------------------------------------------------------------------------
4. COMENTARIO PREPARADO / FIXADO (YT + FB — 5 MIN APOS PUBLICAR)
--------------------------------------------------------------------------------
148 tornadoes in 24 hours, 30 violent F4/F5 monsters, and 15 funnels tearing across America at the exact same minute—yet out of that dark Wednesday came Dr. Ted Fujita's multi-vortex breakthrough and today's NEXRAD Doppler radar! Do you or your family remember April 3, 1974? Drop your state below! 👇🌪️

--------------------------------------------------------------------------------
5. TAGS DO YOUTUBE STUDIO
--------------------------------------------------------------------------------
1974 super outbreak documentary, april 3 1974 tornadoes, xenia ohio f5 tornado 1974, brandenburg kentucky tornado 1974, monticello indiana tornado 1974, dr ted fujita tornado scale, multi vortex tornado discovery, nexrad doppler radar history, wsr-57 radar 1974, midwest weather disasters, heartland mapped

--------------------------------------------------------------------------------
6. CHECKLIST YOUTUBE STUDIO & FACEBOOK (SEX 29/01 · 09:00 RR)
--------------------------------------------------------------------------------
- Publico: "Nao, nao e conteudo para criancas" (Not made for kids).
- Legendas: subir `legendas.srt` em English (United States) no YouTube E no Facebook!
- Miniaturas YT (Test & Compare): subir `thumbnail_a_map.jpg` vs `thumbnail_b_archive.jpg`! (No Facebook usar `thumbnail_a_map.jpg`.)
- Playlist YT: adicionar na playlist "Heartland Disasters".
- Tela final YT (ultimos 20s): Card esquerdo -> Longo #07 1925 Tri-State Tornado | Card direito -> Playlist "Heartland Disasters".
- Mid-rolls manuais (se monetizado):
{chr(10).join(midroll_lines)}
"""
    (EP / "youtube.txt").write_text(yt_txt, encoding="utf-8")

    t_arch = sum(s["duration"] for s in scenes if s["type"] in ("archive", "today", "then_now", "composite_pair"))
    t_map = sum(s["duration"] for s in scenes if s["type"] == "map")
    t_content = sum(s["duration"] for s in scenes if s["type"] != "end_screen")
    print(f"Built Longo 15 (1974 Super Outbreak) spec: {len(scenes)} scenes, total={sum(s['duration'] for s in scenes):.2f}s (audio={total_dur:.2f}s)")
    print(f"Visual Mix preview: archive+today={100*t_arch/t_content:.1f}%, house_map={100*t_map/t_content:.1f}%")
    for cl in ch_lines:
        print(" ", cl)


if __name__ == "__main__":
    main()
