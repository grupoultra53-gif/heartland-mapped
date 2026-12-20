"""
Builds `longform_spec.json`, polishes `legendas.srt`, renders 2 Test & Compare thumbnails,
and exports `youtube.txt` for Longform 07 (Fri 01/01/2027 · 09:00 RR YT + FB):
"The 1925 Tri-State Tornado: 695 Dead and the Banned Warning"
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
    txt = srt_p.read_text(encoding="utf-8")

    # Fix split "and 15 / ,000 homes" across cues 72-73
    txt = re.sub(
        r"(\d+)\r?\n(\d{2}:\d{2}:\d{2},\d{3}) --> (\d{2}:\d{2}:\d{2},\d{3})\r?\n695 dead, more than 2,000 injured, and 15\r?\n\r?\n(\d+)\r?\n(\d{2}:\d{2}:\d{2},\d{3}) --> (\d{2}:\d{2}:\d{2},\d{3})\r?\n,000 homes erased across three states\.",
        r"\1\n\2 --> \3\n695 dead, more than 2,000 injured,\n\n\4\n\5 --> \6\nand 15,000 homes erased\nacross three states.",
        txt,
    )

    fixes = [
        ("219 -mile", "219-mile"),
        ("three -and -a -half", "three-and-a-half"),
        ("three -and\n-a -half", "three-and-a-half"),
        ("mile -wide", "mile-wide"),
        ("mild -wide", "mile-wide"),
        ("mild\n-wide", "mile-wide"),
        ("it speeds up to 73", "at speeds up to 73"),
        ("it speeds\nup to 73", "at speeds up to 73"),
        ("final counts", "final count"),
        ("tri -state", "Tri-State"),
        ("mile -by -mile", "mile-by-mile"),
        ("mid -westerners", "Midwesterners"),
        ("mid\n-westerners", "Midwesterners"),
        ("19th -century", "19th-century"),
        ("weather bureau", "Weather Bureau"),
        ("spring -low pressure", "spring low-pressure"),
        ("spring -low\npressure", "spring low-pressure"),
        ("humid gulf", "humid Gulf"),
        ("strong -shifting", "strong shifting"),
        ("1.01 PM", "1:01 PM"),
        ("2.26 PM", "2:26 PM"),
        ("2.34 PM", "2:34 PM"),
        ("4.30 PM", "4:30 PM"),
        ("Unapolis", "Annapolis"),
        ("Beeley", "Biehle"),
        ("Gorum", "Gorham"),
        ("Murphy's borough", "Murphysboro"),
        ("Murphy's\nborough", "Murphysboro"),
        ("Ditch Soto", "De Soto"),
        ("West Frankfurt", "West Frankfort"),
        ("one -fourth", "one-fourth"),
        ("one\n-fourth", "one-fourth"),
        ("parent's storm", "parent storm"),
        ("air force", "Air Force"),
        ("storm prediction center", "Storm Prediction Center"),
        ("passed down stories", "pass down stories"),
        ("heartland", "Heartland"),
    ]
    for a, b in fixes:
        txt = re.sub(re.escape(a), b, txt, flags=re.IGNORECASE)

    out_blocks = []
    for blk in txt.strip().split("\n\n"):
        lns = blk.splitlines()
        if len(lns) < 3:
            continue
        hdr, ts = lns[0], lns[1]
        body = re.sub(r"\s+", " ", " ".join(lns[2:]).strip())
        if len(body) <= 42:
            wrapped = [body]
        else:
            mid = len(body) // 2
            best = None
            for i, ch in enumerate(body):
                if ch == " " and i <= 42 and (len(body) - i - 1) <= 42:
                    if best is None or abs(i - mid) < abs(best - mid):
                        best = i
            if best is None:
                best = body.rfind(" ", 0, 42)
                if best <= 0:
                    best = 42
            wrapped = [body[:best].strip(), body[best:].strip()[:42]]
        out_blocks.append(f"{hdr}\n{ts}\n" + "\n".join(wrapped) + "\n")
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


def build_lf07_thumbnails():
    # Variant A: Dramatic 3-state scar artwork + shocking zero-warning hook
    lines_a = [
        ("695 DEAD", (255, 206, 46)),
        ("NO", (255, 252, 242)),
        ("WARNING", (255, 252, 242)),
    ]
    bt.build_thumb(EP / "thumb_a_base.jpg", EP / "thumbnail_a_map.jpg", lines_a, badge="1925 · 3 STATES")

    # Variant B: Real 1925 Murphysboro NARA wreckage photo blended dark left (crop archival paper borders)
    src = Image.open(EP / "archive" / "arc_02_murphysboro_nara.jpg").convert("RGB")
    sw, sh = src.size
    src = src.crop((int(sw * 0.05), int(sh * 0.14), int(sw * 0.96), int(sh * 0.93)))
    w, h = src.size
    scale = 720.0 / float(h)
    nw = int(round(w * scale))
    resized = src.resize((nw, 720), Image.Resampling.LANCZOS)
    resized = ImageEnhance.Contrast(resized).enhance(1.24)
    resized = ImageEnhance.Brightness(resized).enhance(0.92)
    canvas = Image.new("RGB", (1280, 720), (14, 16, 20))
    paste_x = max(0, 1280 - nw + 120)
    canvas.paste(resized, (paste_x, 0))
    px = canvas.load()
    fade_start = max(0, paste_x - 20)
    fade_end = min(1280, paste_x + 360)
    for x in range(fade_start, fade_end):
        t = (x - fade_start) / float(max(1, fade_end - fade_start))
        t = t * t * (3.0 - 2.0 * t)
        for y in range(720):
            r, g, b = px[x, y]
            px[x, y] = (
                int(14 * (1 - t) + r * t),
                int(16 * (1 - t) + g * t),
                int(20 * (1 - t) + b * t),
            )
    b_base = EP / "thumb_b_archive_base.jpg"
    canvas.save(b_base, quality=95)
    lines_b = [
        ("THE BANNED", (255, 252, 242)),
        ("TORNADO", (255, 206, 46)),
        ("WARNING", (255, 252, 242)),
    ]
    bt.build_thumb(b_base, EP / "thumbnail_b_archive.jpg", lines_b, badge="MARCH 18, 1925")


def main():
    build_lf07_thumbnails()
    if not (EP / "audio_timings.json").exists():
        print("Thumbnails built! Waiting for --audio-only.")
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
    chapters.append({"start": 0.0, "title": "Cold Open: 695 Dead and the Banned Word (March 18, 1925)"})
    foley_cues.append({"t": 0.5, "type": "whoosh", "gain": 0.45})
    silence_dips.append((round(b1["speech_end"] - 4.5, 2), round(b1["speech_end"] - 3.0, 2)))

    scenes += split_segment(0.0, b1["block_end"], [
        {
            "id": "s01_cold_open_track_map", "type": "map", "image": "maps/map_01_tristate_track_1925.jpg",
            "weight": 1.35, "z0": 1.04, "z1": 1.18, "px0": -0.04, "px1": 0.05, "first_cut": 2.3,
            "overlays": [{"type": "stat", "big": "695 DEAD", "label": "219 MILES · 3 STATES · ZERO WARNING", "pos": "top_left", "start": 0.5, "end": 5.5}],
        },
        {
            "id": "s02_cold_open_murphysboro", "type": "archive", "image": "archive/arc_01_murphysboro_1925_43.jpg",
            "frame_style": "fullbleed",
            "weight": 1.15, "z0": 1.02, "z1": 1.14,
            "overlays": [{"type": "rodape", "title": "Deadliest Tornado in U.S. History", "subtitle": "More than double any other twister in the past century", "start": 0.6}],
        },
        {
            "id": "s03_cold_open_weather_map", "type": "archive", "image": "archive/arc_05_weather_map_1925.jpg",
            "frame_style": "photo",
            "weight": 1.35, "z0": 1.00, "z1": 1.12,
            "overlays": [{"type": "destaque", "lines": ["\"Rains and strong shifting winds.\""], "attribution": "Official U.S. Weather Bureau Forecast — March 18, 1925", "pos": "bottom", "start": 0.7}],
        },
    ], archive_by_path)

    # ---- BLOCK 02: PROMISE MAP ----
    b3 = bmap["03_cap1_banned_word"]
    foley_cues.append({"t": round(b2["speech_start"] + 0.5, 2), "type": "parchment", "gain": 0.52})
    scenes += split_segment(b1["block_end"], b3["chapter_card_start"], [
        {
            "id": "s04_promise_wedge_funnel", "type": "archive", "image": "archive/arc_13_noaa_wedge_funnel.jpg",
            "frame_style": "photo",
            "weight": 1.25, "z0": 1.00, "z1": 1.08, "py0": 0.04, "py1": 0.08,
            "overlays": [{"type": "stat", "big": "73 MPH", "label": "DISGUISED AS A BOILING WALL OF BLACK FOG", "pos": "top_left", "start": 0.5}],
        },
        {
            "id": "s05_promise_black_fog_map", "type": "map", "image": "maps/map_04_wall_of_black_fog.jpg",
            "weight": 1.20, "z0": 1.00, "z1": 1.12,
            "overlays": [{"type": "rodape", "title": "Heartland Mapped", "subtitle": "Why the Federal Government Banned the Word 'Tornado' Until 1950", "start": 0.6}],
        },
    ], archive_by_path)

    # ---- CHAPTER 1: THE BANNED WORD (1887-1925) ----
    b4 = bmap["04_cap2_three_states_erased"]
    chapters.append({"start": round(b3["chapter_card_start"], 2), "title": "1. Why the Word 'Tornado' Was Banned (1887–1925)"})
    foley_cues.append({"t": round(b3["chapter_card_start"] + 0.15, 2), "type": "parchment", "gain": 0.58})

    scenes.append({
        "id": "s06_ch1_card", "type": "chapter_card",
        "duration": round(b3["chapter_card_end"] - b3["chapter_card_start"], 3),
        "card": b3["chapter_card"], "soft_fade": True,
    })
    scenes += split_segment(b3["chapter_card_end"], b4["chapter_card_start"], [
        {
            "id": "s07_ch1_curry_painting", "type": "archive", "image": "archive/arc_09_tornado_over_kansas.jpg",
            "frame_style": "photo",
            "weight": 1.25, "z0": 1.00, "z1": 1.12,
            "overlays": [{"type": "rodape", "title": "John Park Finley's 1880s Warning Tests", "subtitle": "Washington feared statewide forecasts would trigger panic & halt trade", "start": 0.6}],
        },
        {
            "id": "s08_ch1_bulletin_1925", "type": "archive", "image": "archive/arc_10_anderson_bulletin_1925.jpg",
            "frame_style": "photo",
            "weight": 1.25, "z0": 1.00, "z1": 1.10,
            "overlays": [{"type": "rodape", "title": "1887 Federal Prohibition", "subtitle": "Forecasters were forbidden to print 'tornado' in public reports", "start": 0.6}],
        },
        {
            "id": "s09_ch1_synoptic_map", "type": "map", "image": "maps/map_02_synoptic_warm_front.jpg",
            "weight": 1.35, "z0": 1.00, "z1": 1.14, "px0": -0.04, "px1": 0.04,
            "overlays": [{"type": "rodape", "title": "Morning of March 18, 1925", "subtitle": "Intense spring low-pressure system collided with humid Gulf air", "start": 0.6}],
        },
        {
            "id": "s10_ch1_noaa_supercell", "type": "archive", "image": "archive/arc_12_noaa_supercell_1.jpg",
            "frame_style": "fullbleed",
            "weight": 1.25, "z0": 1.02, "z1": 1.14,
            "overlays": [{"type": "rodape", "title": "No Radar · No Sirens · No Spotters", "subtitle": "Rural southern Missouri and Illinois stood completely blind", "start": 0.6}],
        },
        {
            "id": "s11_ch1_annapolis_street", "type": "archive", "image": "archive/arc_08_annapolis_business.jpg",
            "frame_style": "photo",
            "weight": 1.25, "z0": 1.00, "z1": 1.12,
            "overlays": [{"type": "rodape", "title": "Midday Across Three States", "subtitle": "Schools in session, coal miners underground, shops open", "start": 0.6}],
        },
    ], archive_by_path)

    # ---- CHAPTER 2: 219 MILES OF FURY (1:01 PM - 4:30 PM) ----
    b5 = bmap["05_cap3_unbroken_records"]
    chapters.append({"start": round(b4["chapter_card_start"], 2), "title": "2. 219 Miles of Destruction (1:01 PM – 4:30 PM)"})
    foley_cues.append({"t": round(b4["chapter_card_start"] + 0.15, 2), "type": "parchment", "gain": 0.60})
    foley_cues.append({"t": round(b4["speech_start"] + 46.0, 2), "type": "whoosh", "gain": 0.50})
    silence_dips.append((round(b4["speech_end"] - 5.0, 2), round(b4["speech_end"] - 3.5, 2)))

    scenes.append({
        "id": "s12_ch2_card", "type": "chapter_card",
        "duration": round(b4["chapter_card_end"] - b4["chapter_card_start"], 3),
        "card": b4["chapter_card"], "soft_fade": True,
    })
    scenes += split_segment(b4["chapter_card_end"], b5["chapter_card_start"], [
        {
            "id": "s13_ch2_missouri_pair", "type": "composite_pair",
            "image": "archive/arc_11_annapolis_damage_4.jpg", "image_b": "archive/arc_06_biehle_remains.jpg",
            "label_a": "Annapolis, Missouri (1:15 PM)", "label_b": "Biehle Farmstead Wreckage",
            "weight": 1.30, "z0": 1.00, "z1": 1.08,
            "overlays": [{"type": "rodape", "title": "1:01 PM · Ellington to the Mississippi River", "subtitle": "Sprinting northeast at 62 to 73 mph — faster than an express train", "start": 0.6}],
        },
        {
            "id": "s14_ch2_four_towns_map", "type": "map", "image": "maps/map_05_four_towns_ninety_minutes.jpg",
            "weight": 1.40, "z0": 1.00, "z1": 1.12, "px0": -0.04, "px1": 0.05,
            "overlays": [{"type": "rodape", "title": "Four Heartland Towns in Ninety Minutes", "subtitle": "Gorham (2:26 PM) · Murphysboro (2:34 PM) · De Soto · Griffin", "start": 0.6}],
        },
        {
            "id": "s15_ch2_gorham_leveled", "type": "archive", "image": "archive/arc_04_gorham_1925_damage.jpg",
            "frame_style": "fullbleed",
            "weight": 1.25, "z0": 1.02, "z1": 1.14,
            "overlays": [{"type": "rodape", "title": "2:26 PM · Gorham, Illinois", "subtitle": "100% of buildings obliterated — over half the town killed or injured", "start": 0.6}],
        },
        {
            "id": "s16_ch2_murphysboro_nara", "type": "archive", "image": "archive/arc_02_murphysboro_nara.jpg",
            "frame_style": "fullbleed",
            "weight": 1.40, "z0": 1.02, "z1": 1.15,
            "overlays": [{"type": "rodape", "title": "2:34 PM · Murphysboro: 234 Dead in 3 Minutes", "subtitle": "Still the deadliest tornado toll for any single U.S. city", "start": 0.6}],
        },
        {
            "id": "s17_ch2_desoto_nara", "type": "archive", "image": "archive/arc_03_desoto_nara.jpg",
            "frame_style": "fullbleed",
            "weight": 1.20, "z0": 1.02, "z1": 1.14,
            "overlays": [{"type": "rodape", "title": "De Soto Schoolhouse & West Frankfort Mines", "subtitle": "Trapped coal miners felt air pressure drop hundreds of feet below", "start": 0.6}],
        },
        {
            "id": "s18_ch2_griffin_indiana", "type": "archive", "image": "archive/arc_07_griffin_1925_damage.jpg",
            "frame_style": "fullbleed",
            "weight": 1.25, "z0": 1.02, "z1": 1.14,
            "overlays": [{"type": "rodape", "title": "Crossed the Wabash Into Indiana (4:30 PM)", "subtitle": "Wiped Griffin off the map and battered Princeton before lifting", "start": 0.6}],
        },
    ], archive_by_path)

    # ---- CHAPTER 3: RECORDS NEVER BROKEN ----
    b6 = bmap["06_cap4_legacy_and_today"]
    chapters.append({"start": round(b5["chapter_card_start"], 2), "title": "3. The Records That Still Stand Today"})
    foley_cues.append({"t": round(b5["chapter_card_start"] + 0.15, 2), "type": "parchment", "gain": 0.60})
    foley_cues.append({"t": round(b5["speech_start"] + 15.0, 2), "type": "bell", "gain": 0.46})
    silence_dips.append((round(b5["speech_end"] - 5.0, 2), round(b5["speech_end"] - 3.5, 2)))

    scenes.append({
        "id": "s19_ch3_card", "type": "chapter_card",
        "duration": round(b5["chapter_card_end"] - b5["chapter_card_start"], 3),
        "card": b5["chapter_card"], "soft_fade": True,
    })
    scenes += split_segment(b5["chapter_card_end"], b6["chapter_card_start"], [
        {
            "id": "s20_ch3_deadliest_map", "type": "map", "image": "maps/map_03_deadliest_comparison.jpg",
            "weight": 1.35, "z0": 1.00, "z1": 1.12,
            "overlays": [{"type": "rodape", "title": "695 Dead · 2,000+ Injured · 15,000 Homes Gone", "subtitle": "Unmatched in more than a century of American weather records", "start": 0.6}],
        },
        {
            "id": "s21_ch3_scale_compare", "type": "graphic", "graphic_type": "scale_compare",
            "weight": 1.10,
            "headline": "DEADLIEST U.S. TORNADOES COMPARED",
            "left": {"title": "2011 JOPLIN, MO (EF5)", "value": "158", "subtitle": "22-mile path · 20-min warning"},
            "right": {"title": "1925 TRI-STATE (F5)", "value": "695", "subtitle": "219-mile path · Zero warning"},
        },
        {
            "id": "s22_ch3_joplin_pair", "type": "composite_pair",
            "image": "archive/arc_14_joplin_2011_damage.jpg", "image_b": "archive/arc_15_joplin_2011_map.jpg",
            "label_a": "Joplin, MO (May 22, 2011)", "label_b": "2011 EF5 Path Comparison",
            "weight": 1.35, "z0": 1.00, "z1": 1.08,
            "overlays": [{"type": "rodape", "title": "Less Than One-Fourth of the 1925 Toll", "subtitle": "Why a single supercell stayed locked on the ground for 219 miles", "start": 0.6}],
        },
        {
            "id": "s23_ch3_track_callback", "type": "map", "image": "maps/map_01_tristate_track_1925.jpg",
            "intentional_callback": True,
            "weight": 1.25, "z0": 1.04, "z1": 1.18, "px0": 0.00, "px1": 0.04,
            "overlays": [
                {"type": "highlight_ring", "cx": 0.56, "cy": 0.52, "radius": 0.13, "color": "red", "start": 1.0, "end": 5.5},
                {"type": "rodape", "title": "Sharp Warm Front Like a Railway Track", "subtitle": "Estimated F5 winds over 260 mph drove pine boards through solid oak", "start": 0.6},
            ],
        },
        {
            "id": "s24_ch3_supercell_callback", "type": "archive", "image": "archive/arc_12_noaa_supercell_1.jpg",
            "intentional_callback": True,
            "frame_style": "fullbleed",
            "weight": 1.30, "z0": 1.04, "z1": 1.16,
            "overlays": [{"type": "rodape", "title": "Midday Timing + Federal Silence", "subtitle": "Full schools & factories met a mile-wide storm with zero public alert", "start": 0.6}],
        },
    ], archive_by_path)

    # ---- CHAPTER 4: WHAT CHANGED FOREVER & TODAY ----
    chapters.append({"start": round(b6["chapter_card_start"], 2), "title": "4. How It Built Modern Warnings & What's Left Today"})
    foley_cues.append({"t": round(b6["chapter_card_start"] + 0.15, 2), "type": "parchment", "gain": 0.55})
    end_screen_start = round(total_dur - 19.5, 3)

    scenes.append({
        "id": "s25_ch4_card", "type": "chapter_card",
        "duration": round(b6["chapter_card_end"] - b6["chapter_card_start"], 3),
        "card": b6["chapter_card"], "soft_fade": True,
    })
    scenes += split_segment(b6["chapter_card_end"], end_screen_start, [
        {
            "id": "s26_ch4_wsr57_radar", "type": "archive", "image": "archive/arc_16_wsr57_console.jpg",
            "frame_style": "fullbleed",
            "weight": 1.30, "z0": 1.02, "z1": 1.14,
            "overlays": [{"type": "rodape", "title": "1948 Forecast & 1950 Ban Lifted", "subtitle": "After 63 years of silence, 'tornado' finally entered public alerts", "start": 0.6}],
        },
        {
            "id": "s27_ch4_doppler_pair", "type": "composite_pair",
            "image": "today/today_01_norman_doppler_noaa.jpg", "image_b": "today/today_02_nexrad_coverage_map.jpg",
            "label_a": "NOAA Doppler Radar Dome", "label_b": "Nationwide NEXRAD Network",
            "weight": 1.35, "z0": 1.00, "z1": 1.08,
            "overlays": [{"type": "rodape", "title": "Doppler Radar, Sirens & Instant Alerts", "subtitle": "Saving thousands of Heartland lives every spring", "start": 0.6}],
        },
        {
            "id": "s28_ch4_memorials_map", "type": "map", "image": "maps/map_06_memorials_and_radar_today.jpg",
            "weight": 1.25, "z0": 1.00, "z1": 1.12,
            "overlays": [{"type": "rodape", "title": "Along the 219-Mile Track Today", "subtitle": "Murphysboro Memorial · De Soto Stone Marker · Rebuilt Griffin", "start": 0.6}],
        },
        {
            "id": "s29_ch4_murphysboro_today", "type": "today", "image": "today/today_03_murphysboro_courthouse.jpg",
            "frame_style": "fullbleed",
            "weight": 1.20, "z0": 1.02, "z1": 1.14,
            "overlays": [{"type": "rodape", "title": "TODAY · Murphysboro, Illinois", "subtitle": "Honoring the 234 neighbors lost in three minutes on March 18, 1925", "start": 0.6}],
        },
        {
            "id": "s30_ch4_gorham_frankfort_pair", "type": "composite_pair",
            "image": "today/today_04_gorham_post_office.jpg", "image_b": "today/today_06_west_frankfort_hall.jpg",
            "label_a": "Gorham, Illinois Today", "label_b": "West Frankfort, Illinois Today",
            "weight": 1.30, "z0": 1.00, "z1": 1.08,
            "overlays": [{"type": "rodape", "title": "Quiet Rural Towns That Rebuilt", "subtitle": "From leveled brick schoolhouses to living Heartland memorials", "start": 0.6}],
        },
        {
            "id": "s31_ch4_griffin_today", "type": "today", "image": "today/today_05_griffin_indiana.jpg",
            "frame_style": "fullbleed",
            "weight": 1.25, "z0": 1.02, "z1": 1.14,
            "overlays": [{"type": "rodape", "title": "TODAY · Griffin, Indiana", "subtitle": "Rebuilt from bare mud after vanishing beneath the black wall of fog", "start": 0.6}],
        },
    ], archive_by_path)

    scenes.append({
        "id": "s32_end_screen", "type": "end_screen",
        "duration": round(total_dur - end_screen_start, 3),
        "headline": "HEARTLAND MAPPED",
        "subline": "Did you know the word 'tornado' was banned in 1925? Tell us your state below!",
        "left_label": "WATCH NEXT: SS EASTLAND (1915)",
        "right_label": "PLAYLIST: HEARTLAND DISASTERS",
    })

    spec = {
        "episode": "lf07_tri_state_tornado_1925",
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
HEARTLAND MAPPED — LONGO #07 (SEXTA-FEIRA 01/01/2027)
THE 1925 TRI-STATE TORNADO: 695 DEAD AND THE BANNED WARNING
================================================================================

DATA E HORARIO OFICIAIS (GRADE FIXA):
Sexta-feira, 01/01/2027 — 09:00 (Horario de Roraima — YouTube + Facebook simultaneos!)

PASTA NO GOOGLE DRIVE:
[PENDENTE UPLOAD]

ARQUIVOS DESTE KIT:
- video.mp4 (1920x1080 | 24 FPS | {fmt_mmss(total_dur)} | -14 LUFS | Fish Audio Ethan)
- legendas.srt (Ingles revisado — subir em Subtitles -> English (United States) no YT e no FB!)
- thumbnail_a_map.jpg (1280x720 — Variante A ilustracao 3 estados "695 DEAD / NO WARNING")
- thumbnail_b_archive.jpg (1280x720 — Variante B foto historica 1925 "THE BANNED TORNADO WARNING")
- fontes_imagens.txt & fontes_musica.txt

--------------------------------------------------------------------------------
1. YOUTUBE — TITULO (COPIAR E COLAR — 59 caracteres)
--------------------------------------------------------------------------------
The 1925 Tri-State Tornado: 695 Dead and the Banned Warning

(Alternativa A/B: Why America Banned the Word 'Tornado' Before the Deadliest Twister in History)

--------------------------------------------------------------------------------
2. YOUTUBE — DESCRICAO (COPIAR E COLAR)
--------------------------------------------------------------------------------
On the afternoon of March 18, 1925, a single F5 tornado carved a 219-mile scar across Missouri, Illinois, and Indiana—killing 695 Americans in three and a half hours, more than double any other tornado in the past century.

Yet the most chilling part of the deadliest tornado in U.S. history wasn't its 260+ mph winds or its mile-wide path disguised as boiling black fog. It was silence. Because the U.S. Weather Bureau had officially banned the word "tornado" from public weather reports since 1887, towns like Gorham, Murphysboro, De Soto, West Frankfort, and Griffin received zero warning before the sky fell—until this catastrophe finally forced America to dismantle the taboo and build modern tornado warnings and Doppler radar.

CHAPTERS:
{chr(10).join(ch_lines)}

HISTORICAL SOURCES & ARCHIVES:
{chr(10).join(src_lines)}

IMAGE CREDITS (CREATIVE COMMONS & PUBLIC DOMAIN):
All historical photographs, NOAA weather archives, and modern town photography are Public Domain (National Archives, NOAA Photo Library, U.S. Army Corps of Engineers) or Creative Commons licensed:
{chr(10).join(cc_credits)}

Did you ever learn about the 1925 Tri-State Tornado—or the federal ban on the word "tornado"—in school? Tell us which state you're watching from down in the comments!

#TriStateTornado #1925Tornado #MidwestHistory #TornadoHistory #WeatherHistory #IllinoisHistory #MissouriHistory #IndianaHistory #ForgottenHistory #HeartlandMapped

--------------------------------------------------------------------------------
3. FACEBOOK NATIVO 16:9 — TITULO E LEGENDA (PUBLICAR JUNTO SEX 01/01 09:00 RR!)
--------------------------------------------------------------------------------
TITULO FACEBOOK:
The 1925 Tornado That Killed 695 People — While the Word "Tornado" Was Banned

LEGENDA FACEBOOK:
On March 18, 1925, a single tornado carved a 219-mile scar across Missouri, Illinois, and Indiana—killing 695 Americans in 3.5 hours, more than 4X the toll of the 2011 Joplin EF5. 🌪️🗺️

The most shocking part? That very morning, the U.S. Weather Bureau's forecast promised only "rains and strong shifting winds"—because since 1887, federal forecasters had officially BANNED the word "tornado" from public weather reports out of fear of causing panic. Racing up to 73 mph inside a mile-wide wall of black fog, the monster flattened Gorham, killed 234 people in Murphysboro in three minutes, crushed the De Soto schoolhouse, and wiped Griffin, Indiana off the map.

How did a federal ban stay in place until 1950—and how did 1925 give birth to today's Doppler radar and tornado sirens? Watch the full 8-minute documentary right here and tell us which state you're watching from! 👇

#TriStateTornado #1925Tornado #MidwestHistory #WeatherHistory #Illinois #Missouri #Indiana #USHistory #HeartlandMapped

--------------------------------------------------------------------------------
4. COMENTARIO PREPARADO / FIXADO (YT + FB — 5 MIN APOS PUBLICAR)
--------------------------------------------------------------------------------
Honest question: did you know the U.S. Weather Bureau officially BANNED the word "tornado" from public forecasts from 1887 to 1950—even on the day 695 Midwesterners died? Drop your state below! 👇🌪️

--------------------------------------------------------------------------------
5. TAGS DO YOUTUBE STUDIO
--------------------------------------------------------------------------------
1925 tri state tornado, tri-state tornado documentary, deadliest tornado in us history, weather bureau banned word tornado, murphysboro 1925 tornado, gorham illinois 1925, griffin indiana 1925, de soto schoolhouse 1925, f5 tornado history, joplin vs tri state tornado, doppler radar history, midwest disasters, forgotten american history, heartland mapped, march 18 1925 tornado

--------------------------------------------------------------------------------
6. CHECKLIST YOUTUBE STUDIO & FACEBOOK (SEX 01/01 · 09:00 RR)
--------------------------------------------------------------------------------
- Publico: "Nao, nao e conteudo para criancas" (Not made for kids).
- Legendas: subir `legendas.srt` em English (United States) no YouTube E no Facebook!
- Miniaturas YT (Test & Compare): subir `thumbnail_a_map.jpg` vs `thumbnail_b_archive.jpg`! (No Facebook usar `thumbnail_a_map.jpg`.)
- Playlist YT: adicionar na playlist "Heartland Disasters".
- Tela final YT (ultimos 20s): Card esquerdo -> Longo #05 SS Eastland (1915) | Card direito -> Playlist "Heartland Disasters".
- Mid-rolls manuais (se monetizado):
{chr(10).join(midroll_lines)}
"""
    (EP / "youtube.txt").write_text(yt_txt, encoding="utf-8")

    t_arch = sum(s["duration"] for s in scenes if s["type"] in ("archive", "today", "then_now", "composite_pair")) + sum(s["duration"] * 0.45 for s in scenes if s["type"] == "oldmap_to_map")
    t_map = sum(s["duration"] for s in scenes if s["type"] == "map") + sum(s["duration"] * 0.55 for s in scenes if s["type"] == "oldmap_to_map")
    t_content = sum(s["duration"] for s in scenes if s["type"] != "end_screen")
    print(f"Built Longo 7 (Tri-State Tornado) spec: {len(scenes)} scenes, total={sum(s['duration'] for s in scenes):.2f}s (audio={total_dur:.2f}s)")
    print(f"Visual Mix preview: archive+today={100*t_arch/t_content:.1f}%, house_map={100*t_map/t_content:.1f}%")
    print(f"Chapters ({len(chapters)}):")
    for cl in ch_lines:
        print(" ", cl)


if __name__ == "__main__":
    main()
