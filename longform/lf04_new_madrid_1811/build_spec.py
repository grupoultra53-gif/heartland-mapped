"""
Builds `longform_spec.json`, polishes `legendas.srt`, renders 2 Test & Compare thumbnails,
and exports `youtube.txt` + `facebook.txt` for Longform 04:
"The 1811 New Madrid Earthquakes: When the Mississippi Ran Backwards"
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

    # Fix Whisper's slight glitch on cues 24-26 ("without a second of warning...")
    txt = re.sub(
        r"24\r?\n00:01:33,080 --> 00:01:33,880\r?\nwithout\r?\n\r?\n25\r?\n00:01:33,280 --> 00:01:39,280\r?\na\r?\n\r?\n26\r?\n00:01:40,640 --> 00:01:43,520\r?\nsecond beneath northeast Arkansas\r?\nand the Missouri Boot Hill\.",
        "24\n00:01:32,900 --> 00:01:36,300\nwithout a second of warning,\na violent earthquake—\n\n25\n00:01:36,350 --> 00:01:40,550\nestimated around magnitude 7.5—\nripped open\n\n26\n00:01:40,600 --> 00:01:43,520\nbeneath northeast Arkansas\nand the Missouri Bootheel.",
        txt,
    )

    fixes = [
        ("new mad -rid", "New Madrid"),
        ("New Mad -rid", "New Madrid"),
        ("new mad-rid", "New Madrid"),
        ("New MAD-rid", "New Madrid"),
        ("real -foot lake", "Reelfoot Lake"),
        ("real foot fault", "Reelfoot Fault"),
        ("real foot rift", "Reelfoot Rift"),
        ("real foot\nrift", "Reelfoot\nRift"),
        ("real -foot", "Reelfoot"),
        ("real foot", "Reelfoot"),
        ("Boot Hill", "Bootheel"),
        ("boot heel", "Bootheel"),
        ("2.15 in the morning", "2:15 in the morning"),
        ("2.15 am", "2:15 AM"),
        ("3.45 in the", "3:45 in the"),
        ("sulphurous", "sulfurous"),
        ("pitch -black", "pitch-black"),
        ("15,000 -acre", "15,000-acre"),
        ("magnitude 7\n\n12", "magnitude 7\n\n12"),
        ("-plus earthquakes", "7-plus earthquakes"),
        ("magnitude 7 \n7-plus", "magnitude 7-plus"),
        ("25 -40 %", "25 to 40%"),
        ("7 -10 %", "7 to 10%"),
        ("50 -year", "50-year"),
        ("1811 -scale", "1811-scale"),
        ("California -style", "California-style"),
        ("first -hand", "firsthand"),
        ("Flat boat crews", "Flatboat crews"),
        ("main shock", "mainshock"),
        ("building strains silently", "building strain silently"),
        ("heartland", "Heartland"),
    ]
    for a, b in fixes:
        txt = re.sub(re.escape(a), b, txt, flags=re.IGNORECASE)

    # Fix split "magnitude 7" / "7-plus" across cue 11-12 if created
    txt = txt.replace("three magnitude 7\n", "three magnitude\n")
    txt = txt.replace("Real foot", "Reelfoot").replace("Reelfoot\nrift", "Reelfoot\nRift")
    txt = txt.replace("new Madrid", "New Madrid").replace("New Madrid, Missouri", "New Madrid, Missouri")
    txt = txt.replace("New Madrid Missouri", "New Madrid, Missouri")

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


def build_lf04_thumbnails():
    # Variant A: Cracking Midwest fault map + shocking 10X San Francisco comparison
    lines_a = [
        ("10X BIGGER", (255, 206, 46)),
        ("THAN SAN", (255, 252, 242)),
        ("FRANCISCO", (255, 252, 242)),
    ]
    bt.build_thumb(EP / "thumb_a_base.jpg", EP / "thumbnail_a_map.jpg", lines_a, badge="1811 · MISSOURI")

    # Variant B: Real historical Alfred Waud Mississippi flatboat engraving graded moody dark left
    src = Image.open(EP / "archive" / "arc_14_flatboat_waud.jpg").convert("RGB")
    w, h = src.size
    scale = 720.0 / float(h)
    nw = int(round(w * scale))
    resized = src.resize((nw, 720), Image.Resampling.LANCZOS)
    resized = ImageEnhance.Contrast(resized).enhance(1.26)
    resized = ImageEnhance.Color(resized).enhance(1.12)
    canvas = Image.new("RGB", (1280, 720), (16, 14, 12))
    paste_x = max(0, 1280 - nw + 120)
    canvas.paste(resized, (paste_x, 0))
    px = canvas.load()
    fade_start = max(0, paste_x - 20)
    fade_end = min(1280, paste_x + 320)
    for x in range(fade_start, fade_end):
        t = (x - fade_start) / float(max(1, fade_end - fade_start))
        t = t * t * (3.0 - 2.0 * t)
        for y in range(720):
            r, g, b = px[x, y]
            px[x, y] = (
                int(16 * (1 - t) + r * t),
                int(14 * (1 - t) + g * t),
                int(12 * (1 - t) + b * t),
            )
    b_base = EP / "thumb_b_archive_base.jpg"
    canvas.save(b_base, quality=95)
    lines_b = [
        ("FORGOTTEN", (255, 252, 242)),
        ("1811", (255, 206, 46)),
        ("MEGAQUAKE", (255, 252, 242)),
    ]
    bt.build_thumb(b_base, EP / "thumbnail_b_archive.jpg", lines_b, badge="10X SAN FRANCISCO")


def main():
    build_lf04_thumbnails()
    if not (EP / "audio_timings.json").exists():
        print("Thumbnails built! Waiting for Ethan audio + --audio-only to build longform_spec.json.")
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
    chapters.append({"start": 0.0, "title": "Cold Open: 10X Larger Than 1906 San Francisco"})
    foley_cues.append({"t": 0.6, "type": "fire_crackle", "gain": 0.24})
    foley_cues.append({"t": round(b1["speech_start"] + 16.5, 2), "type": "bell", "gain": 0.48})
    silence_dips.append((round(b1["speech_end"] - 4.5, 2), round(b1["speech_end"] - 3.0, 2)))

    scenes += split_segment(0.0, b1["block_end"], [
        {
            "id": "s01_cold_open_10x_map", "type": "map", "image": "maps/map_01_10x_san_francisco_compare.jpg",
            "weight": 1.40, "z0": 1.04, "z1": 1.18, "px0": -0.05, "px1": 0.05, "first_cut": 2.3,
            "overlays": [{"type": "stat", "big": "10X LARGER", "label": "STRONG SHAKING AREA VS. 1906 SAN FRANCISCO", "pos": "top_left", "start": 0.5, "end": 5.5}],
        },
        {
            "id": "s02_cold_open_sf_1906", "type": "archive", "image": "archive/arc_03_sf_1906_sacramento_st.jpg",
            "frame_style": "fullbleed",
            "weight": 1.15, "z0": 1.02, "z1": 1.14, "px0": 0.02, "px1": -0.02,
            "overlays": [{"type": "rodape", "title": "Everyone Remembers 1906 San Francisco", "subtitle": "Yet 95 years earlier, three Missouri quakes shook half the nation", "start": 0.6}],
        },
        {
            "id": "s03_cold_open_flatboat_waud", "type": "archive", "image": "archive/arc_14_flatboat_waud.jpg",
            "frame_style": "fullbleed",
            "weight": 1.25, "z0": 1.02, "z1": 1.15,
            "overlays": [{"type": "destaque", "lines": ["\"At 2:15 AM, the earth roared like cannon fire.\""], "attribution": "New Madrid, Missouri — December 16, 1811", "pos": "bottom", "start": 0.7}],
        },
    ], archive_by_path)

    # ---- BLOCK 02: PROMISE MAP ----
    b3 = bmap["03_cap1_midnight_dec16"]
    foley_cues.append({"t": round(b2["speech_start"] + 0.5, 2), "type": "parchment", "gain": 0.52})
    scenes += split_segment(b1["block_end"], b3["chapter_card_start"], [
        {
            "id": "s04_promise_reelfoot_historic", "type": "archive", "image": "archive/arc_16_reelfoot_nara_historic.jpg",
            "frame_style": "photo",
            "weight": 1.15, "z0": 1.00, "z1": 1.12,
            "overlays": [{"type": "stat", "big": "3 QUAKES M7+", "label": "DECEMBER 1811 – FEBRUARY 1812", "pos": "top_left", "start": 0.5}],
        },
        {
            "id": "s05_promise_three_mainshocks", "type": "map", "image": "maps/map_02_three_mainshocks_valley.jpg",
            "weight": 1.15, "z0": 1.02, "z1": 1.16, "px0": -0.03, "px1": 0.04,
            "overlays": [{"type": "rodape", "title": "Heartland Mapped", "subtitle": "The Forgotten Winter That Rewrote the Mississippi Valley", "start": 0.6}],
        },
    ], archive_by_path)

    # ---- CHAPTER 1: DEC 16, 1811 ----
    b4 = bmap["04_cap2_river_backwards"]
    chapters.append({"start": round(b3["chapter_card_start"], 2), "title": "1. December 16, 1811: The Night the Earth Roared"})
    foley_cues.append({"t": round(b3["chapter_card_start"] + 0.15, 2), "type": "parchment", "gain": 0.58})
    foley_cues.append({"t": round(b3["speech_start"] + 73.0, 2), "type": "bell", "gain": 0.50})

    scenes.append({
        "id": "s06_ch1_card", "type": "chapter_card",
        "duration": round(b3["chapter_card_end"] - b3["chapter_card_start"], 3),
        "card": b3["chapter_card"], "soft_fade": True,
    })
    scenes += split_segment(b3["chapter_card_end"], b4["chapter_card_start"], [
        {
            "id": "s07_ch1_new_madrid_1854", "type": "archive", "image": "archive/arc_05_new_madrid_1854_litho.jpg",
            "frame_style": "photo",
            "weight": 1.10, "z0": 1.00, "z1": 1.12,
            "overlays": [{"type": "rodape", "title": "New Madrid, Missouri (1811)", "subtitle": "A quiet Mississippi River trading post of roughly 1,000 settlers", "start": 0.6}],
        },
        {
            "id": "s08_ch1_dec16_epicenter_map", "type": "map", "image": "maps/map_02_three_mainshocks_valley.jpg",
            "intentional_callback": True,
            "weight": 1.25, "z0": 1.04, "z1": 1.20, "px0": -0.04, "py0": 0.04, "px1": -0.02, "py1": 0.06,
            "overlays": [
                {"type": "highlight_ring", "cx": 0.40, "cy": 0.69, "radius": 0.11, "color": "red", "start": 1.0, "end": 5.8},
                {"type": "stat", "big": "2:15 AM · M~7.5", "label": "DECEMBER 16, 1811 · FIRST MAINSHOCK", "pos": "top_left", "start": 0.6},
            ],
        },
        {
            "id": "s09_ch1_eliza_bryan_lewis", "type": "archive", "image": "archive/arc_07_mississippi_valley_lewis.jpg",
            "frame_style": "photo",
            "weight": 1.35, "z0": 1.00, "z1": 1.12,
            "overlays": [{"type": "destaque", "lines": ["\"Solid forest ground rolled\"", "\"in waves like a stormy sea.\""], "attribution": "Eliza Bryan — New Madrid Eyewitness (1816)", "pos": "bottom", "start": 0.8}],
        },
        {
            "id": "s10_ch1_fissures_tilted_pair", "type": "composite_pair",
            "image": "archive/arc_08_usgs_earthquake_crack.jpg", "image_b": "archive/arc_09_usgs_tilted_trees.jpg",
            "label_a": "USGS: New Madrid Ground Crack", "label_b": "USGS: Trees Tilted by Quake",
            "weight": 1.55, "z0": 1.00, "z1": 1.08,
            "overlays": [{"type": "rodape", "title": "Deep Fissures & 10-Foot Sand Blows", "subtitle": "Pressurized wet sand erupted straight upward across frozen farmland", "start": 0.6}],
        },
        {
            "id": "s11_ch1_charleston_sc", "type": "archive", "image": "archive/arc_13_charleston_historic.jpg",
            "frame_style": "fullbleed",
            "weight": 1.15, "z0": 1.02, "z1": 1.14,
            "overlays": [{"type": "rodape", "title": "Charleston, South Carolina", "subtitle": "Pendulum clocks stopped and church bells rang hundreds of miles east", "start": 0.6}],
        },
        {
            "id": "s12_ch1_madison_whitehouse_pair", "type": "composite_pair",
            "image": "archive/arc_11_james_madison_1811.jpg", "image_b": "archive/arc_12_white_house_early_1800s.jpg",
            "label_a": "President James Madison (1811)", "label_b": "The White House, Early 1800s",
            "weight": 1.35, "z0": 1.00, "z1": 1.08,
            "overlays": [{"type": "rodape", "title": "Rattling the White House in Washington", "subtitle": "President Madison felt the trembling walls — and two more shocks waited", "start": 0.6}],
        },
    ], archive_by_path)

    # ---- CHAPTER 2: THE RIVER RAN BACKWARDS ----
    b5 = bmap["05_cap3_ten_times_san_francisco"]
    chapters.append({"start": round(b4["chapter_card_start"], 2), "title": "2. Feb 7, 1812: The River Ran Backwards & Reelfoot Lake"})
    foley_cues.append({"t": round(b4["chapter_card_start"] + 0.15, 2), "type": "parchment", "gain": 0.60})
    foley_cues.append({"t": round(b4["speech_start"] + 34.0, 2), "type": "whoosh", "gain": 0.48})
    silence_dips.append((round(b4["speech_end"] - 5.2, 2), round(b4["speech_end"] - 3.6, 2)))

    scenes.append({
        "id": "s13_ch2_card", "type": "chapter_card",
        "duration": round(b4["chapter_card_end"] - b4["chapter_card_start"], 3),
        "card": b4["chapter_card"], "soft_fade": True,
    })
    scenes += split_segment(b4["chapter_card_end"], b5["chapter_card_start"], [
        {
            "id": "s14_ch2_aftershocks_flatboat", "type": "archive", "image": "archive/arc_01_mississippi_frontier_1826.jpg",
            "frame_style": "photo",
            "weight": 1.25, "z0": 1.00, "z1": 1.12,
            "overlays": [{"type": "rodape", "title": "Thousands of Relentless Aftershocks", "subtitle": "Settlers hung small weights from cabin beams just to measure tremors", "start": 0.6}],
        },
        {
            "id": "s15_ch2_jan23_feb7_map", "type": "map", "image": "maps/map_02_three_mainshocks_valley.jpg",
            "intentional_callback": True,
            "weight": 1.35, "z0": 1.06, "z1": 1.22, "px0": 0.02, "py0": 0.02, "px1": 0.05, "py1": 0.08,
            "overlays": [
                {"type": "highlight_ring", "cx": 0.56, "cy": 0.64, "radius": 0.10, "color": "red", "start": 1.2, "end": 6.2},
                {"type": "stat", "big": "FEB 7 · M~7.5", "label": "3:45 AM · REELFOOT FAULT RUPTURE", "pos": "top_left", "start": 0.6},
            ],
        },
        {
            "id": "s16_ch2_river_backwards_cutaway", "type": "map", "image": "maps/map_03_river_backwards_reelfoot.jpg",
            "weight": 1.65, "z0": 1.00, "z1": 1.14, "px0": -0.02, "px1": 0.04,
            "overlays": [{"type": "rodape", "title": "The Mississippi Surged Upstream", "subtitle": "Fault uplift formed temporary waterfalls and sent seismic waves backwards", "start": 0.6}],
        },
        {
            "id": "s17_ch2_bingham_river_crews", "type": "archive", "image": "archive/arc_15_bingham_flatboatmen.jpg",
            "frame_style": "fullbleed",
            "weight": 1.25, "z0": 1.02, "z1": 1.15, "px0": 0.03, "px1": -0.03,
            "overlays": [{"type": "rodape", "title": "Flatboat Crews Caught in the Chaos", "subtitle": "Waves snapped anchor lines, tossed boats into trees & drowned dozens", "start": 0.6}],
        },
        {
            "id": "s18_ch2_reelfoot_born_then_now", "type": "then_now",
            "image": "archive/arc_10_usgs_reelfoot_cypress_1906.jpg", "image_b": "today/today_03_reelfoot_lake_modern.jpg",
            "frame_style_a": "photo", "frame_style_b": "fullbleed",
            "weight": 1.55, "z0": 1.02, "z1": 1.14,
            "overlays": [{"type": "stat", "big": "15,000 ACRES", "label": "REELFOOT LAKE, TENNESSEE — BORN OVERNIGHT", "pos": "top_left", "start": 0.6}],
        },
        {
            "id": "s19_ch2_relief_act_1815", "type": "archive", "image": "archive/arc_17_st_louis_riverfront_1874.jpg",
            "frame_style": "photo",
            "weight": 1.40, "z0": 1.00, "z1": 1.12,
            "overlays": [{"type": "rodape", "title": "New Madrid Relief Act of 1815", "subtitle": "Congress issued land certificates — an early federal disaster relief law", "start": 0.6}],
        },
    ], archive_by_path)

    # ---- CHAPTER 3: WHY 10X LARGER THAN SAN FRANCISCO ----
    b6 = bmap["06_cap4_sleeping_giant_today"]
    chapters.append({"start": round(b5["chapter_card_start"], 2), "title": "3. The Science: Why 10X Wider Than 1906 San Francisco"})
    foley_cues.append({"t": round(b5["chapter_card_start"] + 0.15, 2), "type": "parchment", "gain": 0.60})
    silence_dips.append((round(b5["speech_end"] - 5.2, 2), round(b5["speech_end"] - 3.6, 2)))

    scenes.append({
        "id": "s20_ch3_card", "type": "chapter_card",
        "duration": round(b5["chapter_card_end"] - b5["chapter_card_start"], 3),
        "card": b5["chapter_card"], "soft_fade": True,
    })
    scenes += split_segment(b5["chapter_card_end"], b6["chapter_card_start"], [
        {
            "id": "s21_ch3_10x_map_callback", "type": "map", "image": "maps/map_01_10x_san_francisco_compare.jpg",
            "intentional_callback": True,
            "weight": 1.05, "z0": 1.04, "z1": 1.20, "px0": 0.04, "px1": -0.02,
            "overlays": [
                {"type": "highlight_ring", "cx": 0.62, "cy": 0.56, "radius": 0.18, "color": "red", "start": 1.0, "end": 5.8},
                {"type": "rodape", "title": "1,000 Miles From Any Plate Boundary", "subtitle": "USGS: New Madrid shook 10X the area of 1906 San Francisco", "start": 0.6},
            ],
        },
        {
            "id": "s22_ch3_sf_compare_pair", "type": "composite_pair",
            "image": "archive/arc_02_sf_1906_genthe_ruins.jpg", "image_b": "archive/arc_04_sf_1906_union_st.jpg",
            "label_a": "1906 San Francisco Ruins", "label_b": "Union Street Damage, 1906",
            "weight": 1.50, "z0": 1.00, "z1": 1.08,
            "overlays": [{"type": "rodape", "title": "California's Young, Fractured Crust", "subtitle": "Cracked coastal strata dampen and absorb seismic shockwaves quickly", "start": 0.6}],
        },
        {
            "id": "s23_ch3_bedrock_cutaway", "type": "map", "image": "maps/map_04_bedrock_bell_cross_section.jpg",
            "weight": 1.45, "z0": 1.00, "z1": 1.14, "px0": -0.04, "px1": 0.05,
            "overlays": [{"type": "stat", "big": "500M+ YRS", "label": "SOLID MIDWEST BEDROCK RINGS LIKE A STEEL BELL", "pos": "top_left", "start": 0.6}],
        },
        {
            "id": "s24_ch3_scale_compare_graphic", "type": "graphic", "graphic_type": "scale_compare",
            "weight": 1.10,
            "headline": "WHY MIDWEST QUAKES TRAVEL 10X FARTHER",
            "left": {"title": "CALIFORNIA CRUST (1906)", "value": "FRACTURED", "subtitle": "Young rock absorbs waves fast"},
            "right": {"title": "MIDWEST BEDROCK (1811)", "value": "10X AREA", "subtitle": "Ancient rock carries waves far"},
        },
        {
            "id": "s25_ch3_reelfoot_rift_hazard", "type": "oldmap_to_map",
            "image": "archive/arc_06_new_madrid_point_pleasant.jpg", "image_b": "maps/map_05_modern_corridor_hazard.jpg",
            "frame_style_a": "photo",
            "weight": 1.45, "z0": 1.02, "z1": 1.16, "px0": -0.03, "px1": 0.04,
            "overlays": [{"type": "rodape", "title": "The Buried Reelfoot Rift (600M Years Old)", "subtitle": "An ancient failed continental split still squeezed beneath five states", "start": 0.6}],
        },
    ], archive_by_path)

    # ---- CHAPTER 4: WHAT'S LEFT TODAY ----
    chapters.append({"start": round(b6["chapter_card_start"], 2), "title": "4. What's Left Today: The Sleeping Fault Beneath Millions"})
    foley_cues.append({"t": round(b6["chapter_card_start"] + 0.15, 2), "type": "parchment", "gain": 0.55})
    end_screen_start = round(total_dur - 19.5, 3)

    scenes.append({
        "id": "s26_ch4_card", "type": "chapter_card",
        "duration": round(b6["chapter_card_end"] - b6["chapter_card_start"], 3),
        "card": b6["chapter_card"], "soft_fade": True,
    })
    scenes += split_segment(b6["chapter_card_end"], end_screen_start, [
        {
            "id": "s27_ch4_memphis_1870_to_today", "type": "then_now",
            "image": "archive/arc_18_memphis_airview_1870.jpg", "image_b": "today/today_02_memphis_skyline.jpg",
            "frame_style_a": "photo", "frame_style_b": "fullbleed",
            "weight": 1.45, "z0": 1.02, "z1": 1.14,
            "overlays": [{"type": "rodape", "title": "From Frontier Cabins to Modern Cities", "subtitle": "In 1811 few cities stood here — today millions live along the corridor", "start": 0.6}],
        },
        {
            "id": "s28_ch4_memphis_bridge", "type": "today", "image": "today/today_01_memphis_bridge.jpg",
            "frame_style": "fullbleed",
            "weight": 1.25, "z0": 1.02, "z1": 1.15, "px0": -0.03, "px1": 0.03,
            "overlays": [{"type": "rodape", "title": "Memphis & St. Louis Shipping Corridor", "subtitle": "Bridges, rail lines, pipelines & older brick downtowns cross the zone", "start": 0.6}],
        },
        {
            "id": "s29_ch4_usgs_hazard_callback", "type": "map", "image": "maps/map_05_modern_corridor_hazard.jpg",
            "intentional_callback": True,
            "weight": 1.10, "z0": 1.04, "z1": 1.18, "px0": 0.02, "py0": 0.04, "px1": -0.02, "py1": -0.02,
            "overlays": [{"type": "stat", "big": "25–40%", "label": "USGS 50-YR CHANCE OF M6+ · 7–10% M7.5+", "pos": "top_left", "start": 0.5}],
        },
        {
            "id": "s30_ch4_scars_trail_map", "type": "map", "image": "maps/map_06_visit_scars_today.jpg",
            "weight": 1.15, "z0": 1.00, "z1": 1.12,
            "overlays": [{"type": "rodape", "title": "Stand Directly Inside the 1811 Story", "subtitle": "Missouri Bootheel Sand Blows · Reelfoot Lake · New Madrid Museum", "start": 0.6}],
        },
        {
            "id": "s31_ch4_reelfoot_modern_samburg", "type": "today", "image": "today/today_04_reelfoot_cypress_samburg.jpg",
            "frame_style": "fullbleed",
            "weight": 1.15, "z0": 1.02, "z1": 1.14,
            "overlays": [{"type": "rodape", "title": "TODAY · Reelfoot Lake, Tennessee", "subtitle": "Ancient submerged cypress stumps still rise through tranquil water", "start": 0.6}],
        },
        {
            "id": "s32_ch4_new_madrid_today_pair", "type": "composite_pair",
            "image": "today/today_05_new_madrid_fault_sign.jpg", "image_b": "today/today_07_new_madrid_downtown.jpg",
            "label_a": "New Madrid Fault Line Sign", "label_b": "Downtown New Madrid, MO",
            "weight": 1.35, "z0": 1.00, "z1": 1.08,
            "overlays": [{"type": "rodape", "title": "TODAY · New Madrid, Missouri", "subtitle": "Preserving firsthand letters and artifacts from the winter of 1811", "start": 0.6}],
        },
        {
            "id": "s33_ch4_mississippi_clouds", "type": "today", "image": "today/today_06_new_madrid_mississippi_bend.jpg",
            "frame_style": "fullbleed",
            "weight": 1.15, "z0": 1.02, "z1": 1.15,
            "overlays": [{"type": "rodape", "title": "The Sleeping Giant of the Heartland", "subtitle": "Monitored around the clock by USGS & University of Memphis CERI", "start": 0.6}],
        },
    ], archive_by_path)

    scenes.append({
        "id": "s34_end_screen", "type": "end_screen",
        "duration": round(total_dur - end_screen_start, 3),
        "headline": "HEARTLAND MAPPED",
        "subline": "Did you ever learn about the 1811 New Madrid quakes? Tell us your state below!",
        "left_label": "WATCH NEXT: EDMUND FITZGERALD (1975)",
        "right_label": "PLAYLIST: HEARTLAND DISASTERS",
    })

    spec = {
        "episode": "lf04_new_madrid_1811",
        "title": script["title"],
        "output_mp4": "video.mp4",
        "remaster_audio": False,
        "chapters": chapters,
        "foley_cues": foley_cues,
        "silence_dips": silence_dips,
        "scenes": scenes,
    }
    (EP / "longform_spec.json").write_text(json.dumps(spec, indent=2, ensure_ascii=False), encoding="utf-8")

    # Export complete youtube.txt + facebook.txt deliverables (2 manual mid-rolls at Ch 3 & Ch 4!)
    ch_lines = [f"{fmt_mmss(c['start'])} {c['title']}" for c in chapters]
    midroll_lines = [f"  - {fmt_mmss(c['start'])} ({c['title']})" for c in chapters[3:5]]
    src_lines = [f"- {s['label']}: {s['url']}" for s in script["research_sources"]]
    cc_credits = [f"- {info['caption']} — {info['artist']} ({info['license']}): {info['page_url']}" for info in archive_by_path.values() if "cc by" in info["license"].lower()]

    yt_txt = f"""================================================================================
HEARTLAND MAPPED — LONGFORM EPISODE 04 (16:9 WEBDOC)
KIT COMPLETO DE PUBLICACAO NO YOUTUBE STUDIO (SEXTA 25/12/2026)
================================================================================

DATA E HORARIO SUGERIDOS PARA PROGRAMAR:
Sexta-feira, 25/12/2026 — 12:00 (Horario de Roraima / 11:00 ET / 10:00 CT)

PASTA COMPLETA NO GOOGLE DRIVE:
https://drive.google.com/drive/folders/1-1rdWw3RHdGqIswmREzstDg1Gix2JfA7

ARQUIVOS ENTREGUES:
- video.mp4 (1920x1080 | 24 FPS | {fmt_mmss(total_dur)} | -14 LUFS | Fish Audio Ethan)
- legendas.srt (Legenda revisada em Ingles — subir em Subtitles -> English (United States))
- thumbnail_a_map.jpg (1280x720 — Variante A mapa ilustrado rachando + "10X BIGGER THAN SAN FRANCISCO")
- thumbnail_b_archive.jpg (1280x720 — Variante B gravura historica real do Rio Mississippi + "FORGOTTEN 1811 MEGAQUAKE")
- fontes_imagens.txt & fontes_musica.txt (Registro completo de licencas)

--------------------------------------------------------------------------------
1. TITULO (COPIAR E COLAR — 67 caracteres)
--------------------------------------------------------------------------------
The 1811 New Madrid Earthquakes: When the Mississippi Ran Backwards

(Alternativa A/B: The Forgotten 1811 Midwest Earthquakes 10X Larger Than San Francisco)

--------------------------------------------------------------------------------
2. DESCRICAO DO YOUTUBE (COPIAR E COLAR)
--------------------------------------------------------------------------------
Everyone knows the 1906 San Francisco earthquake—yet almost nobody remembers that nearly a century earlier, three monster earthquakes in the American Midwest shook an area ten times larger, rattling President James Madison inside the White House, ringing church bells in South Carolina, and forcing the mighty Mississippi River to surge backwards.

Between December 16, 1811 and February 7, 1812, three magnitude 7+ mainshocks along the New Madrid Seismic Zone tore through the Mississippi Valley, carving out Tennessee's 15,000-acre Reelfoot Lake overnight and sparking one of the earliest federal disaster relief laws in U.S. history. In this documentary, we investigate eyewitness letters from the frontier, the geological reason cold 500-million-year-old Midwest bedrock rings like a steel bell, and why USGS geologists warn that this sleeping fault beneath Memphis and St. Louis is still active today.

CHAPTERS:
{chr(10).join(ch_lines)}

HISTORICAL SOURCES & SCIENTIFIC ARCHIVES:
{chr(10).join(src_lines)}

IMAGE CREDITS (CREATIVE COMMONS & PUBLIC DOMAIN):
All historical engravings, USGS geological photographs, and modern Heartland photography are Public Domain (USGS, Library of Congress, National Archives) or Creative Commons licensed:
{chr(10).join(cc_credits)}

Did you ever learn about the 1811 New Madrid earthquakes in school—or have you ever felt a tremor in the Midwest or visited Reelfoot Lake? Tell us which state you're watching from down in the comments!

#NewMadridEarthquake #MidwestHistory #MississippiRiver #ReelfootLake #USHistory #MissouriHistory #TennesseeHistory #AmericanHistory #HeartlandMapped #Geology

--------------------------------------------------------------------------------
3. COMENTARIO FIXADO (POSTAR E FIXAR 5 MIN APOS PUBLICAR)
--------------------------------------------------------------------------------
Did you ever learn about the 1811–1812 New Madrid earthquakes in school—or have you ever felt a Midwest tremor yourself? Tell us which state you're watching from (and whether you've ever visited Reelfoot Lake or New Madrid, MO)! 👇🗺️

--------------------------------------------------------------------------------
4. TAGS DO YOUTUBE STUDIO
--------------------------------------------------------------------------------
new madrid earthquake 1811, mississippi river ran backwards, new madrid seismic zone, reelfoot lake formation, 1811 earthquake missouri, midwest earthquake history, 1906 san francisco vs new madrid, eliza bryan 1811, reelfoot rift geology, usgs new madrid fault, midwest history documentary, heartland mapped, missouri bootheel sand blows, memphis earthquake risk, forgotten american disasters

--------------------------------------------------------------------------------
5. CONFIGURACOES DE MONETIZACAO, FUNIL & CHECKLIST (YOUTUBE STUDIO)
--------------------------------------------------------------------------------
- Publico: MARCAR SEMPRE "Nao, nao e conteudo para criancas" (Not made for kids).
- Conteudo alterado/sintetico: NAO precisa marcar (arquivo historico real + mapas ilustrados).
- Categoria: Education | Idioma do video e legendas: English (United States).
- Legenda .srt: subir `legendas.srt` manualmente.
- Thumbnails (Test & Compare): subir `thumbnail_a_map.jpg` vs `thumbnail_b_archive.jpg`!
- Mid-rolls manuais (se monetizado — 2 pontos exatos nos cartoes de capitulo >= 4 min):
{chr(10).join(midroll_lines)}
- Playlist: adicionar na playlist de longos "Heartland Disasters".
- Tela final (ultimos 20s): card esquerdo -> Longo #03 ("Edmund Fitzgerald 1975" https://youtu.be/OAJTLhXhajY) | card direito -> playlist "Heartland Disasters".
- Funil Shorts -> Longo (definir como "Video relacionado" no YouTube Studio):
  * Short #10 (New Madrid Short, ja publicado) -> apontar direto para este Longo #04!
  * Short #15 (100th Meridian) ou #17 (Oklahoma Panhandle) -> tambem podem apontar para este Longo #04 apos ele ficar publico em 25/12!
"""
    (EP / "youtube.txt").write_text(yt_txt, encoding="utf-8")

    fb_txt = f"""================================================================================
HEARTLAND MAPPED — FACEBOOK VIDEO NATIVO 16:9 (SABADO 26/12/2026)
THE 1811 NEW MADRID EARTHQUAKES: WHEN THE MISSISSIPPI RAN BACKWARDS
================================================================================

DATA E HORARIO SUGERIDOS PARA PROGRAMAR (FACEBOOK META BUSINESS SUITE):
Sabado, 26/12/2026 — 12:00 (Horario de Roraima / 11:00 ET / 10:00 CT)
(Subir como VIDEO NATIVO 16:9 + miniatura `thumbnail_a_map.jpg` + legenda `legendas.srt`!)

PASTA COMPLETA NO GOOGLE DRIVE:
https://drive.google.com/drive/folders/1-1rdWw3RHdGqIswmREzstDg1Gix2JfA7

--------------------------------------------------------------------------------
1. TITULO DO VIDEO NO FACEBOOK
--------------------------------------------------------------------------------
10X Larger Than 1906 San Francisco — The Forgotten 1811 Midwest Earthquakes

--------------------------------------------------------------------------------
2. LEGENDA DO FACEBOOK (Formula Peshtigo: comparacao chocante + injustica historica)
--------------------------------------------------------------------------------
Everyone knows the 1906 San Francisco earthquake. Almost nobody remembers that nearly a century earlier, three monster earthquakes in the American Midwest shook an area TEN TIMES LARGER—rattling President James Madison inside the White House, ringing church bells in South Carolina, and forcing the mighty Mississippi River to run backwards. 🌊🗺️

Between December 1811 and February 1812, three magnitude 7+ quakes tore through Missouri, Arkansas, and Tennessee—carving out 15,000-acre Reelfoot Lake overnight and leaving 10-foot sand-blow craters you can STILL see from the air today.

Why did history textbooks barely give this disaster a single paragraph—and why do USGS geologists warn that the buried fault beneath Memphis and St. Louis is still awake today? Watch the full 8-minute documentary right here!

Did your school EVER teach you about the 1811 New Madrid earthquakes? Tell us which state you're watching from below! 👇

#NewMadridEarthquake #MidwestHistory #MississippiRiver #Missouri #Tennessee #Arkansas #Kentucky #Illinois #USHistory #HeartlandMapped

--------------------------------------------------------------------------------
3. COMENTARIO PREPARADO (POSTAR 5 MIN APOS PUBLICAR NO FACEBOOK)
--------------------------------------------------------------------------------
Honest question: did your school EVER teach you about the 1811–1812 New Madrid earthquakes, or is this one of the biggest forgotten disasters in American history? Drop your state below—especially if you've ever felt a Midwest tremor or visited Reelfoot Lake! 👇🗺️
"""
    (EP / "facebook.txt").write_text(fb_txt, encoding="utf-8")

    t_arch = sum(s["duration"] for s in scenes if s["type"] in ("archive", "today", "then_now", "composite_pair")) + sum(s["duration"] * 0.45 for s in scenes if s["type"] == "oldmap_to_map")
    t_map = sum(s["duration"] for s in scenes if s["type"] == "map") + sum(s["duration"] * 0.55 for s in scenes if s["type"] == "oldmap_to_map")
    t_content = sum(s["duration"] for s in scenes if s["type"] != "end_screen")
    print(f"Built Longo 4 spec: {len(scenes)} scenes, total={sum(s['duration'] for s in scenes):.2f}s (audio={total_dur:.2f}s)")
    print(f"Visual Mix preview: archive+today={100*t_arch/t_content:.1f}%, house_map={100*t_map/t_content:.1f}%")
    print(f"Chapters ({len(chapters)}):")
    for cl in ch_lines:
        print(" ", cl)


if __name__ == "__main__":
    main()
