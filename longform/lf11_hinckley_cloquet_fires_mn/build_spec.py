"""
Builds `longform_spec.json`, polishes `legendas.srt`, renders 2 Test & Compare thumbnails,
and exports `youtube.txt` for Longform 11 (Fri 15/01/2027 · 09:00 RR YT + FB):
"Minnesota's Forgotten Firestorms: Hinckley 1894 & Cloquet 1918 (870+ Dead)"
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
        ("hinckley", "Hinckley"),
        ("cloquet", "Cloquet"),
        ("moose lake", "Moose Lake"),
        ("moose head lake", "Moose Head Lake"),
        ("skunk lake", "Skunk Lake"),
        ("kettle river", "Kettle River"),
        ("grindstone river", "Grindstone River"),
        ("pine county", "Pine County"),
        ("carlton", "Carlton"),
        ("james root", "James Root"),
        ("william best", "William Best"),
        ("edward powers", "Edward Powers"),
        ("duluth", "Duluth"),
        ("lake superior", "Lake Superior"),
        ("northwoods", "Northwoods"),
        ("dead man's curve", "Dead Man's Curve"),
        ("willard munger", "Willard Munger"),
        ("minnesota forest service", "Minnesota Forest Service"),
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


def build_lf11_thumbnails():
    if (EP / "thumb_a_base.jpg").exists():
        lines_a = [
            ("870+ DEAD", (255, 206, 46)),
            ("44 TOWNS", (255, 252, 242)),
            ("ERASED", (255, 252, 242)),
        ]
        bt.build_thumb(EP / "thumb_a_base.jpg", EP / "thumbnail_a_map.jpg", lines_a, badge="MINNESOTA · 1894 & 1918")

    src_p = EP / "archive" / "arc_06_logging_train_walker.jpg"
    if src_p.exists():
        src = Image.open(src_p).convert("RGB")
        w, h = src.size
        scale = 720.0 / float(h)
        nw = int(round(w * scale))
        resized = src.resize((nw, 720), Image.Resampling.LANCZOS)
        resized = ImageEnhance.Contrast(resized).enhance(1.22)
        canvas = Image.new("RGB", (1280, 720), (18, 14, 12))
        paste_x = max(0, 1280 - nw + 160)
        canvas.paste(resized, (paste_x, 0))
        px = canvas.load()
        fade_start = max(0, paste_x - 20)
        fade_end = min(1280, paste_x + 360)
        for x in range(fade_start, fade_end):
            t = (x - fade_start) / float(max(1, fade_end - fade_start))
            t = t * t * (3.0 - 2.0 * t)
            for y in range(720):
                r, g, b = px[x, y]
                px[x, y] = (int(18 * (1 - t) + r * t), int(14 * (1 - t) + g * t), int(12 * (1 - t) + b * t))
        b_base = EP / "thumb_b_archive_base.jpg"
        canvas.save(b_base, quality=95)
        lines_b = [
            ("OUTRAN", (255, 252, 242)),
            ("2,000°F", (255, 206, 46)),
            ("FLAMES", (255, 252, 242)),
        ]
        bt.build_thumb(b_base, EP / "thumbnail_b_archive.jpg", lines_b, badge="HINCKLEY & CLOQUET")


def main():
    build_lf11_thumbnails()
    if not (EP / "audio_timings.json").exists():
        print("LF11 Thumbnails built! Waiting for Ethan audio + --audio-only.")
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
    chapters.append({"start": 0.0, "title": "Cold Open: Minnesota's Twin Forgotten Firestorms (870+ Dead)"})
    foley_cues.append({"t": 0.5, "type": "whoosh", "gain": 0.45})
    silence_dips.append((round(b1["speech_end"] - 4.5, 2), round(b1["speech_end"] - 3.0, 2)))

    scenes += split_segment(0.0, b1["block_end"], [
        {
            "id": "s01_cold_open_twin_map", "type": "map", "image": "maps/map_01_mn_twin_firestorms_map.jpg",
            "weight": 1.35, "z0": 1.04, "z1": 1.18, "px0": -0.04, "px1": 0.05, "first_cut": 2.3,
            "overlays": [{"type": "stat", "big": "870+ DEAD", "label": "MINNESOTA'S TWIN FIRESTORMS · 1894 & 1918", "pos": "top_left", "start": 0.5, "end": 5.5}],
        },
        {
            "id": "s02_cold_open_logging_slash", "type": "archive", "image": "archive/arc_07_logging_slash_nara.jpg",
            "frame_style": "fullbleed",
            "weight": 1.25, "z0": 1.02, "z1": 1.14,
            "overlays": [{"type": "rodape", "title": "Over 40 Towns Erased in Two Afternoons", "subtitle": "Separated by 24 years — caused by the exact same logging shortcut", "start": 0.6}],
        },
        {
            "id": "s03_cold_open_cloquet_map_1918", "type": "archive", "image": "archive/arc_09_cloquet_fire_map_1918.jpg",
            "frame_style": "photo",
            "weight": 1.20, "z0": 1.00, "z1": 1.12,
            "overlays": [{"type": "destaque", "lines": ["\"Railroad tracks melted\"", "\"into twisted ribbons.\""], "attribution": "Eastern Minnesota Pine Country — 1894 & 1918", "pos": "bottom", "start": 0.7}],
        },
    ], archive_by_path)

    # ---- BLOCK 02: PROMISE MAP ----
    b3 = bmap["03_cap1_hinckley_1894"]
    foley_cues.append({"t": round(b2["speech_start"] + 0.5, 2), "type": "parchment", "gain": 0.52})
    scenes += split_segment(b1["block_end"], b3["chapter_card_start"], [
        {
            "id": "s04_promise_logging_train", "type": "archive", "image": "archive/arc_06_logging_train_walker.jpg",
            "frame_style": "photo",
            "weight": 1.25, "z0": 1.00, "z1": 1.12,
            "overlays": [{"type": "stat", "big": "600 SAVED", "label": "TWO HEROIC TRAINS OUTRAN 2,000°F FLAMES", "pos": "top_left", "start": 0.5}],
        },
        {
            "id": "s05_promise_slash_cutaway", "type": "map", "image": "maps/map_02_logging_slash_cutaway.jpg",
            "weight": 1.25, "z0": 1.00, "z1": 1.12,
            "overlays": [{"type": "rodape", "title": "Heartland Mapped", "subtitle": "Hinckley 1894, Cloquet 1918 & How the Northwoods Was Reborn", "start": 0.6}],
        },
    ], archive_by_path)

    # ---- CHAPTER 1: HINCKLEY 1894 ----
    b4 = bmap["04_cap2_two_heroic_trains"]
    chapters.append({"start": round(b3["chapter_card_start"], 2), "title": "1. Sept 1, 1894: The Great Hinckley Firestorm"})
    foley_cues.append({"t": round(b3["chapter_card_start"] + 0.15, 2), "type": "parchment", "gain": 0.58})

    scenes.append({
        "id": "s06_ch1_card", "type": "chapter_card",
        "duration": round(b3["chapter_card_end"] - b3["chapter_card_start"], 3),
        "card": b3["chapter_card"], "soft_fade": True,
    })
    scenes += split_segment(b3["chapter_card_end"], b4["chapter_card_start"], [
        {
            "id": "s07_ch1_logging_pair", "type": "composite_pair",
            "image": "archive/arc_04_banner_logging_mn.jpg", "image_b": "archive/arc_05_loading_logs_rail.jpg",
            "label_a": "Giant White Pine Harvest", "label_b": "Minnesota Logging Railroad",
            "weight": 1.30, "z0": 1.00, "z1": 1.08,
            "overlays": [{"type": "rodape", "title": "Pine County, Minnesota · A Ticking Time Bomb", "subtitle": "Clear-cutting left mountains of dry resin-soaked 'slash' piled chest-high", "start": 0.6}],
        },
        {
            "id": "s08_ch1_hinckley_map_callback", "type": "map", "image": "maps/map_01_mn_twin_firestorms_map.jpg",
            "intentional_callback": True,
            "weight": 1.30, "z0": 1.04, "z1": 1.16, "px0": -0.04, "px1": 0.02,
            "overlays": [
                {"type": "highlight_ring", "cx": 0.44, "cy": 0.64, "radius": 0.12, "color": "red", "start": 0.8, "end": 5.5},
                {"type": "rodape", "title": "September 1, 1894 · 2,000°F Fire Cyclone", "subtitle": "Two brush fires merged south of Hinckley, erasing 6 towns in 4 hours", "start": 0.6},
            ],
        },
        {
            "id": "s09_ch1_hinckley_monument_pair", "type": "composite_pair",
            "image": "archive/arc_01_hinckley_monument.jpg", "image_b": "archive/arc_02_hinckley_memorial_1920s.jpg",
            "label_a": "Great Hinckley Fire Monument", "label_b": "1920s Memorial Trench",
            "weight": 1.30, "z0": 1.00, "z1": 1.08,
            "overlays": [{"type": "rodape", "title": "At Least 418 Dead by Sunset", "subtitle": "Hinckley, Sandstone, Mission Creek & Brook Park vanished into white ash", "start": 0.6}],
        },
        {
            "id": "s10_ch1_duluth_bluffs_1898", "type": "archive", "image": "archive/arc_12_duluth_bluffs_1898.jpg",
            "frame_style": "photo",
            "weight": 1.15, "z0": 1.00, "z1": 1.12,
            "overlays": [{"type": "rodape", "title": "Three Straight Months Without Measurable Rain", "subtitle": "Rail depot smoke hung so thick residents barely noticed until it exploded", "start": 0.6}],
        },
    ], archive_by_path)

    # ---- CHAPTER 2: TWO HEROIC RESCUE TRAINS ----
    b5 = bmap["05_cap3_cloquet_1918"]
    chapters.append({"start": round(b4["chapter_card_start"], 2), "title": "2. The Two Rescue Trains That Outran Hell"})
    foley_cues.append({"t": round(b4["chapter_card_start"] + 0.15, 2), "type": "parchment", "gain": 0.60})
    foley_cues.append({"t": round(b4["speech_start"] + 30.0, 2), "type": "whoosh", "gain": 0.50})
    silence_dips.append((round(b4["speech_end"] - 5.0, 2), round(b4["speech_end"] - 3.5, 2)))

    scenes.append({
        "id": "s11_ch2_card", "type": "chapter_card",
        "duration": round(b4["chapter_card_end"] - b4["chapter_card_start"], 3),
        "card": b4["chapter_card"], "soft_fade": True,
    })
    scenes += split_segment(b4["chapter_card_end"], b5["chapter_card_start"], [
        {
            "id": "s12_ch2_two_trains_map", "type": "map", "image": "maps/map_03_hinckley_two_trains_map.jpg",
            "weight": 1.45, "z0": 1.00, "z1": 1.14, "px0": -0.04, "px1": 0.04,
            "overlays": [{"type": "rodape", "title": "Engineer James Root Reversed 6 Miles Through Flames", "subtitle": "Shattered cab glass scorched his hands as he guided ~200 to Skunk Lake", "start": 0.6}],
        },
        {
            "id": "s13_ch2_scale_graphic", "type": "graphic", "graphic_type": "scale_compare",
            "weight": 1.15,
            "headline": "MINNESOTA'S TWIN FORGOTTEN FIRESTORMS",
            "left": {"title": "HINCKLEY (SEPT 1, 1894)", "value": "418+", "subtitle": "6 towns lost · ~600 saved by 2 trains"},
            "right": {"title": "CLOQUET (OCT 12, 1918)", "value": "453", "subtitle": "38 towns lost · 1,500 sq miles burned"},
        },
        {
            "id": "s14_ch2_hinckley_exhibits", "type": "today", "image": "today/today_02_hinckley_exhibits.jpg",
            "frame_style": "fullbleed",
            "weight": 1.25, "z0": 1.02, "z1": 1.14,
            "overlays": [{"type": "rodape", "title": "Train #2: Crossing the Blazing Kettle River Trestle", "subtitle": "William Best & Edward Powers saved nearly 500 seconds before collapse", "start": 0.6}],
        },
    ], archive_by_path)

    # ---- CHAPTER 3: CLOQUET & MOOSE LAKE 1918 ----
    b6 = bmap["06_cap4_legacy_and_today"]
    chapters.append({"start": round(b5["chapter_card_start"], 2), "title": "3. Oct 12, 1918: Cloquet, Moose Lake & Duluth on the Brink"})
    foley_cues.append({"t": round(b5["chapter_card_start"] + 0.15, 2), "type": "parchment", "gain": 0.60})
    foley_cues.append({"t": round(b5["speech_start"] + 34.0, 2), "type": "bell", "gain": 0.46})
    silence_dips.append((round(b5["speech_end"] - 5.0, 2), round(b5["speech_end"] - 3.5, 2)))

    scenes.append({
        "id": "s15_ch3_card", "type": "chapter_card",
        "duration": round(b5["chapter_card_end"] - b5["chapter_card_start"], 3),
        "card": b5["chapter_card"], "soft_fade": True,
    })
    scenes += split_segment(b5["chapter_card_end"], b6["chapter_card_start"], [
        {
            "id": "s16_ch3_1918_logging", "type": "archive", "image": "archive/arc_08_decking_logs_1918.jpg",
            "frame_style": "fullbleed",
            "weight": 1.15, "z0": 1.02, "z1": 1.14,
            "overlays": [{"type": "rodape", "title": "24 Years Later · Dry Peat & Fresh Slash Again", "subtitle": "WWI & the 1918 Spanish flu eclipsed Minnesota's deadliest disaster", "start": 0.6}],
        },
        {
            "id": "s17_ch3_cloquet_front_map", "type": "map", "image": "maps/map_04_cloquet_1918_front_map.jpg",
            "weight": 1.35, "z0": 1.00, "z1": 1.14, "px0": -0.04, "px1": 0.04,
            "overlays": [{"type": "rodape", "title": "76 MPH Gales Drove Flames Across 1,500 Sq Miles", "subtitle": "Cloquet burned flat; 200+ died around Moose Lake & Dead Man's Curve", "start": 0.6}],
        },
        {
            "id": "s18_ch3_ruins_marker_pair", "type": "composite_pair",
            "image": "archive/arc_10_cloquet_damaged_dpla.jpg", "image_b": "archive/arc_11_fires_autumn_marker.jpg",
            "label_a": "Burned Minnesota Ruins (1918)", "label_b": "Fires of Autumn 1918 Marker",
            "weight": 1.25, "z0": 1.00, "z1": 1.08,
            "overlays": [{"type": "rodape", "title": "Boxcars Saved Cloquet · Highway 73 Trapped 25", "subtitle": "Families waded neck-deep into freezing Moose Head Lake to survive", "start": 0.6}],
        },
        {
            "id": "s19_ch3_duluth_wind_map", "type": "map", "image": "maps/map_05_duluth_9pm_wind_shift.jpg",
            "weight": 1.30, "z0": 1.00, "z1": 1.12,
            "overlays": [{"type": "rodape", "title": "9:00 PM · Lake Superior Spared Downtown Duluth", "subtitle": "Hurricane-force winds abruptly dropped at the bluff edge; 453 died", "start": 0.6}],
        },
        {
            "id": "s20_ch3_duluth_aerial_1920", "type": "archive", "image": "archive/arc_13_duluth_aerial_1920.jpg",
            "frame_style": "fullbleed",
            "weight": 1.15, "z0": 1.02, "z1": 1.14,
            "overlays": [{"type": "rodape", "title": "Duluth Became a Sanctuary for Thousands of Refugees", "subtitle": "Emergency boxcar trains poured evacuees across the bridge from Superior", "start": 0.6}],
        },
    ], archive_by_path)

    # ---- CHAPTER 4: LEGACY & TODAY ----
    chapters.append({"start": round(b6["chapter_card_start"], 2), "title": "4. How 870 Lives Changed the Northwoods Forever"})
    foley_cues.append({"t": round(b6["chapter_card_start"] + 0.15, 2), "type": "parchment", "gain": 0.55})
    end_screen_start = round(total_dur - 19.5, 3)

    scenes.append({
        "id": "s21_ch4_card", "type": "chapter_card",
        "duration": round(b6["chapter_card_end"] - b6["chapter_card_start"], 3),
        "card": b6["chapter_card"], "soft_fade": True,
    })
    scenes += split_segment(b6["chapter_card_end"], end_screen_start, [
        {
            "id": "s22_ch4_lookout_pair", "type": "composite_pair",
            "image": "archive/arc_14_mn_lookout_nara.jpg", "image_b": "archive/arc_15_skibo_tower_1966.jpg",
            "label_a": "MN Forest Service Lookout Tower", "label_b": "Skibo Fire Tower (Northwoods)",
            "weight": 1.25, "z0": 1.00, "z1": 1.08,
            "overlays": [{"type": "rodape", "title": "Spark Arresters · Slash Laws · Lookout Towers", "subtitle": "52,000 left homeless forced America to pioneer modern northern forestry", "start": 0.6}],
        },
        {
            "id": "s23_ch4_legacy_map", "type": "map", "image": "maps/map_06_mn_forestry_legacy_map.jpg",
            "weight": 1.30, "z0": 1.00, "z1": 1.12,
            "overlays": [{"type": "rodape", "title": "The I-35 Corridor & Willard Munger Trail Today", "subtitle": "Following James Root's exact 1894 railroad grade through regrown pine", "start": 0.6}],
        },
        {
            "id": "s24_ch4_museum_trail_pair", "type": "composite_pair",
            "image": "today/today_01_hinckley_museum.jpg", "image_b": "today/today_04_munger_trail_2.jpg",
            "label_a": "Hinckley Fire Museum (Old Depot)", "label_b": "Willard Munger State Trail",
            "weight": 1.30, "z0": 1.00, "z1": 1.08,
            "overlays": [{"type": "rodape", "title": "TODAY · Hinckley Fire Museum & Pine County Trails", "subtitle": "Peaceful green woods hide two of America's deadliest firestorms", "start": 0.6}],
        },
        {
            "id": "s25_ch4_duluth_cloquet_then_now", "type": "then_now",
            "image": "today/today_05_duluth_today.jpg", "image_b": "today/today_06_cloquet_today.jpg",
            "frame_style_a": "fullbleed", "frame_style_b": "fullbleed",
            "weight": 1.25, "z0": 1.02, "z1": 1.14,
            "overlays": [{"type": "rodape", "title": "TODAY · Duluth Harbor & Rebuilt Cloquet", "subtitle": "Communities reborn from the ashes of 1894 and 1918", "start": 0.6}],
        },
    ], archive_by_path)

    scenes.append({
        "id": "s26_end_screen", "type": "end_screen",
        "duration": round(total_dur - end_screen_start, 3),
        "headline": "HEARTLAND MAPPED",
        "subline": "Does your family have roots in northern Minnesota? Tell us below!",
        "left_label": "WATCH NEXT: CHICAGO & PESHTIGO (1871)",
        "right_label": "PLAYLIST: HEARTLAND DISASTERS",
    })

    spec = {
        "episode": "lf11_hinckley_cloquet_fires_mn",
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
HEARTLAND MAPPED — LONGO #11 (SEXTA-FEIRA 15/01/2027)
MINNESOTA'S FORGOTTEN FIRESTORMS: HINCKLEY 1894 & CLOQUET 1918 (870+ DEAD)
================================================================================

DATA E HORARIO OFICIAIS (GRADE FIXA):
Sexta-feira, 15/01/2027 — 09:00 (Horario de Roraima — YouTube + Facebook simultaneos!)

PASTA NO GOOGLE DRIVE:
[PENDENTE UPLOAD]

ARQUIVOS DESTE KIT:
- video.mp4 (1920x1080 | 24 FPS | {fmt_mmss(total_dur)} | -14 LUFS | Fish Audio Ethan)
- legendas.srt (Ingles revisado — subir em Subtitles -> English (United States) no YT e no FB!)
- thumbnail_a_map.jpg (1280x720 — Variante A ilustracao '870+ DEAD · 44 TOWNS ERASED')
- thumbnail_b_archive.jpg (1280x720 — Variante B foto historica trem MN 'OUTRAN 2,000°F FLAMES')
- fontes_imagens.txt & fontes_musica.txt

--------------------------------------------------------------------------------
1. YOUTUBE — TITULO (COPIAR E COLAR — 74 caracteres)
--------------------------------------------------------------------------------
Minnesota's Forgotten Firestorms: Hinckley 1894 & Cloquet 1918 (870+ Dead)

(Alternativa A/B: How Two Forgotten Minnesota Wildfires Killed 870+ and Erased 44 Towns)

--------------------------------------------------------------------------------
2. YOUTUBE — DESCRICAO (COPIAR E COLAR)
--------------------------------------------------------------------------------
Most Americans think catastrophic wildfires belong to California or the Rockies. Yet twice in just 24 years, the pine woods of northeastern Minnesota exploded into twin firestorms so violent they melted railroad tracks into twisted ribbons, erased more than 40 towns off the map, and killed over 870 people in two single afternoons.

First came the Great Hinckley Fire of September 1, 1894 (418+ dead), where veteran engineer James Root reversed a burning passenger train six miles to Skunk Lake and an Eastern Minnesota crew raced across the blazing Kettle River High Bridge seconds before collapse—saving roughly 600 lives. Then, on October 12, 1918, the Cloquet-Moose Lake Fire roared across 1,500 square miles in 76 mph winds, killing 453 people and sparing downtown Duluth only when the gale died at 9 PM. Discover how both twin tragedies changed American forestry forever.

CHAPTERS:
{chr(10).join(ch_lines)}

HISTORICAL SOURCES & ARCHIVES:
{chr(10).join(src_lines)}

IMAGE CREDITS (CREATIVE COMMONS & PUBLIC DOMAIN):
{chr(10).join(cc_credits)}

Does your family have roots in northern Minnesota—or have you ever visited the Hinckley Fire Museum? Tell us which state you're watching from down in the comments!

#HinckleyFire #CloquetFire #MinnesotaHistory #Northwoods #WildfireHistory #MidwestHistory #ForgottenHistory #HeartlandMapped

--------------------------------------------------------------------------------
3. FACEBOOK NATIVO 16:9 — TITULO E LEGENDA (PUBLICAR JUNTO SEX 15/01 09:00 RR!)
--------------------------------------------------------------------------------
TITULO FACEBOOK:
870+ Dead, 44 Towns Erased — Minnesota's Two Forgotten Firestorms (1894 & 1918)

LEGENDA FACEBOOK:
Twice in just 24 years, the quiet pine woods of northeastern Minnesota exploded into 2,000°F firestorms that melted steel rails, wiped over 40 towns off the map, and killed more than 870 people—yet barely anyone outside Minnesota has ever heard of either disaster! 🔥🚂

In 1894 at Hinckley, heroic railroad crews backed a burning passenger train 6 miles to Skunk Lake and sped across a blazing wooden bridge seconds before collapse, pulling ~600 Minnesotans out of hell. Then in 1918, history repeated itself on an even bigger scale at Cloquet & Moose Lake (453 dead, 38 towns gone), marching right to the doorstep of Duluth!

Watch the full 8-minute documentary right here—and tell us if your family has Minnesota roots! 👇

#MinnesotaHistory #HinckleyFire1894 #CloquetFire1918 #Duluth #MidwestHistory #ForgottenHistory #HeartlandMapped

--------------------------------------------------------------------------------
4. COMENTARIO PREPARADO / FIXADO (YT + FB — 5 MIN APOS PUBLICAR)
--------------------------------------------------------------------------------
Over 870 lives lost in just two Minnesota afternoons—and engineer James Root literally fainted and woke up with his hand still locked on the throttle backing 200 refugees to safety! Have you ever visited the Hinckley Fire Museum or driven I-35 through Pine County? Drop your state below! 👇🔥

--------------------------------------------------------------------------------
5. TAGS DO YOUTUBE STUDIO
--------------------------------------------------------------------------------
great hinckley fire 1894, cloquet fire 1918, moose lake fire 1918, engineer james root skunk lake, kettle river high bridge 1894, minnesota forgotten disasters, deadliest wildfires in us history, duluth 1918 fire, hinckley fire museum, willard munger trail, midwest history documentary, heartland mapped

--------------------------------------------------------------------------------
6. CHECKLIST YOUTUBE STUDIO & FACEBOOK (SEX 15/01 · 09:00 RR)
--------------------------------------------------------------------------------
- Publico: "Nao, nao e conteudo para criancas" (Not made for kids).
- Legendas: subir `legendas.srt` em English (United States) no YouTube E no Facebook!
- Miniaturas YT (Test & Compare): subir `thumbnail_a_map.jpg` vs `thumbnail_b_archive.jpg`! (No Facebook usar `thumbnail_a_map.jpg`.)
- Playlist YT: adicionar na playlist "Heartland Disasters".
- Tela final YT (ultimos 20s): Card esquerdo -> Longo #02 Chicago & Peshtigo 1871 | Card direito -> Playlist "Heartland Disasters".
- Mid-rolls manuais (se monetizado):
{chr(10).join(midroll_lines)}
"""
    (EP / "youtube.txt").write_text(yt_txt, encoding="utf-8")

    t_arch = sum(s["duration"] for s in scenes if s["type"] in ("archive", "today", "then_now", "composite_pair"))
    t_map = sum(s["duration"] for s in scenes if s["type"] == "map")
    t_content = sum(s["duration"] for s in scenes if s["type"] != "end_screen")
    print(f"Built Longo 11 (MN Twin Firestorms) spec: {len(scenes)} scenes, total={sum(s['duration'] for s in scenes):.2f}s (audio={total_dur:.2f}s)")
    print(f"Visual Mix preview: archive+today={100*t_arch/t_content:.1f}%, house_map={100*t_map/t_content:.1f}%")
    for cl in ch_lines:
        print(" ", cl)


if __name__ == "__main__":
    main()
