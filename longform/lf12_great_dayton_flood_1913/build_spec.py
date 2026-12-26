"""
Builds `longform_spec.json`, polishes `legendas.srt`, renders 2 Test & Compare thumbnails,
and exports `youtube.txt` for Longform 12 (Tue 19/01/2027 · 09:00 RR YT + FB):
"The 1913 Great Dayton Flood: 20 Feet of Water, Burning Roofs & the Dry Dams That Saved Ohio"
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
        ("dayton", "Dayton"),
        ("miami valley", "Miami Valley"),
        ("great miami river", "Great Miami River"),
        ("stillwater river", "Stillwater River"),
        ("mad river", "Mad River"),
        ("wolf creek", "Wolf Creek"),
        ("piqua", "Piqua"),
        ("troy", "Troy"),
        ("hamilton", "Hamilton"),
        ("john h. patterson", "John H. Patterson"),
        ("james cox", "James Cox"),
        ("national cash register", "National Cash Register"),
        ("ncr", "NCR"),
        ("wright brothers", "Wright brothers"),
        ("arthur morgan", "Arthur Morgan"),
        ("conservancy act", "Conservancy Act"),
        ("miami conservancy district", "Miami Conservancy District"),
        ("germantown", "Germantown"),
        ("englewood", "Englewood"),
        ("lockington", "Lockington"),
        ("taylorsville", "Taylorsville"),
        ("huffman", "Huffman"),
        ("tennessee valley authority", "Tennessee Valley Authority"),
        ("carillon historical park", "Carillon Historical Park"),
        ("metroparks", "MetroParks"),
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


def build_lf12_thumbnails():
    if (EP / "thumb_a_base.jpg").exists():
        lines_a = [
            ("20 FT UNDER", (255, 206, 46)),
            ("DAYTON'S", (255, 252, 242)),
            ("DRY DAMS", (255, 252, 242)),
        ]
        bt.build_thumb(EP / "thumb_a_base.jpg", EP / "thumbnail_a_map.jpg", lines_a, badge="OHIO FLOOD · 1913")

    src_p = EP / "archive" / "arc_02_ludlow_st_1913.jpg"
    if src_p.exists():
        src = Image.open(src_p).convert("RGB")
        w, h = src.size
        scale = 720.0 / float(h)
        nw = int(round(w * scale))
        resized = src.resize((nw, 720), Image.Resampling.LANCZOS)
        resized = ImageEnhance.Contrast(resized).enhance(1.22)
        canvas = Image.new("RGB", (1280, 720), (18, 16, 14))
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
                px[x, y] = (int(18 * (1 - t) + r * t), int(16 * (1 - t) + g * t), int(14 * (1 - t) + b * t))
        b_base = EP / "thumb_b_archive_base.jpg"
        canvas.save(b_base, quality=95)
        lines_b = [
            ("OHIO'S", (255, 252, 242)),
            ("DEADLIEST", (255, 206, 46)),
            ("FLOOD", (255, 252, 242)),
        ]
        bt.build_thumb(b_base, EP / "thumbnail_b_archive.jpg", lines_b, badge="MARCH 1913 · 360+ DEAD")


def main():
    build_lf12_thumbnails()
    if not (EP / "audio_timings.json").exists():
        print("LF12 Thumbnail B built! Waiting for Ethan audio + maps.")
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
    chapters.append({"start": 0.0, "title": "Cold Open: 20 Feet of Water & Burning Roofs (Dayton, 1913)"})
    foley_cues.append({"t": 0.5, "type": "whoosh", "gain": 0.45})
    silence_dips.append((round(b1["speech_end"] - 4.5, 2), round(b1["speech_end"] - 3.0, 2)))

    scenes += split_segment(0.0, b1["block_end"], [
        {
            "id": "s01_cold_open_funnel_map", "type": "map", "image": "maps/map_01_dayton_four_rivers_funnel.jpg",
            "weight": 1.30, "z0": 1.04, "z1": 1.18, "px0": -0.04, "px1": 0.04, "first_cut": 2.3,
            "overlays": [{"type": "stat", "big": "20 FEET DEEP", "label": "GREAT DAYTON FLOOD · MARCH 1913", "pos": "top_left", "start": 0.5, "end": 5.5}],
        },
        {
            "id": "s02_cold_open_fifth_st", "type": "archive", "image": "archive/arc_01_fifth_st_crest.jpg",
            "frame_style": "fullbleed",
            "weight": 1.30, "z0": 1.02, "z1": 1.14,
            "overlays": [{"type": "rodape", "title": "Main Street Submerged Under Rushing Rapids", "subtitle": "360+ dead across the Miami Valley — Ohio's greatest natural disaster", "start": 0.6}],
        },
        {
            "id": "s03_cold_open_ludlow_st", "type": "archive", "image": "archive/arc_02_ludlow_st_1913.jpg",
            "frame_style": "fullbleed",
            "weight": 1.20, "z0": 1.02, "z1": 1.14,
            "overlays": [{"type": "destaque", "lines": ["\"Remember the promises\"", "\"you made in the attic.\""], "attribution": "Dayton Citizens' Flood Prevention Rally — 1913", "pos": "bottom", "start": 0.7}],
        },
    ], archive_by_path)

    # ---- BLOCK 02: PROMISE MAP ----
    b3 = bmap["03_cap1_four_rivers_converge"]
    foley_cues.append({"t": round(b2["speech_start"] + 0.5, 2), "type": "parchment", "gain": 0.52})
    scenes += split_segment(b1["block_end"], b3["chapter_card_start"], [
        {
            "id": "s04_promise_streetcar", "type": "archive", "image": "archive/arc_03_streetcar_capsized.jpg",
            "frame_style": "photo",
            "weight": 1.25, "z0": 1.00, "z1": 1.12,
            "overlays": [{"type": "stat", "big": "4 RIVERS", "label": "CONVERGING DIRECTLY INSIDE DOWNTOWN DAYTON", "pos": "top_left", "start": 0.5}],
        },
        {
            "id": "s05_promise_easter_storm", "type": "map", "image": "maps/map_02_easter_1913_storm_map.jpg",
            "weight": 1.25, "z0": 1.00, "z1": 1.12,
            "overlays": [{"type": "rodape", "title": "Heartland Mapped", "subtitle": "Four Rivers, 250 Rescue Boats & the Five Dry Dams That Saved Ohio", "start": 0.6}],
        },
    ], archive_by_path)

    # ---- CHAPTER 1: FOUR RIVERS & EASTER WEEKEND ----
    b4 = bmap["04_cap2_water_and_fire"]
    chapters.append({"start": round(b3["chapter_card_start"], 2), "title": "1. Four Rivers, Frozen Ground & Easter Weekend 1913"})
    foley_cues.append({"t": round(b3["chapter_card_start"] + 0.15, 2), "type": "parchment", "gain": 0.58})

    scenes.append({
        "id": "s06_ch1_card", "type": "chapter_card",
        "duration": round(b3["chapter_card_end"] - b3["chapter_card_start"], 3),
        "card": b3["chapter_card"], "soft_fade": True,
    })
    scenes += split_segment(b3["chapter_card_end"], b4["chapter_card_start"], [
        {
            "id": "s07_ch1_funnel_callback", "type": "map", "image": "maps/map_01_dayton_four_rivers_funnel.jpg",
            "intentional_callback": True,
            "weight": 1.05, "z0": 1.04, "z1": 1.16, "px0": -0.03, "px1": 0.03,
            "overlays": [
                {"type": "highlight_ring", "cx": 0.50, "cy": 0.52, "radius": 0.12, "color": "red", "start": 0.8, "end": 5.5},
                {"type": "rodape", "title": "Stillwater, Mad River & Wolf Creek Meet the Great Miami", "subtitle": "Runoff from 2,000+ square miles of farmland funnelled straight into town", "start": 0.6},
            ],
        },
        {
            "id": "s08_ch1_flood_scenes_loc", "type": "archive", "image": "archive/arc_07_flood_scenes_loc.jpg",
            "frame_style": "photo",
            "weight": 1.20, "z0": 1.00, "z1": 1.12,
            "overlays": [{"type": "rodape", "title": "Easter Weekend 1913 · 9 to 11 Inches on Frozen Soil", "subtitle": "Four solid days of torrential rain poured off the valley like a tin roof", "start": 0.6}],
        },
        {
            "id": "s09_ch1_emmanuel_church", "type": "archive", "image": "archive/arc_06_emmanuel_church_damage.jpg",
            "frame_style": "fullbleed",
            "weight": 1.30, "z0": 1.02, "z1": 1.14,
            "overlays": [{"type": "rodape", "title": "Tuesday Dawn, March 25 · Levees Snapped in Two Hours", "subtitle": "A 20-foot wall of icy river water slammed into a city of 120,000 people", "start": 0.6}],
        },
    ], archive_by_path)

    # ---- CHAPTER 2: WATER, FIRE & PATTERSON'S SHIPYARD ----
    b5 = bmap["05_cap3_dry_dams_invention"]
    chapters.append({"start": round(b4["chapter_card_start"], 2), "title": "2. Water, Fire & John Patterson's Overnight Rescue Shipyard"})
    foley_cues.append({"t": round(b4["chapter_card_start"] + 0.15, 2), "type": "parchment", "gain": 0.60})
    foley_cues.append({"t": round(b4["speech_start"] + 30.0, 2), "type": "bell", "gain": 0.45})
    silence_dips.append((round(b4["speech_end"] - 5.0, 2), round(b4["speech_end"] - 3.5, 2)))

    scenes.append({
        "id": "s10_ch2_card", "type": "chapter_card",
        "duration": round(b4["chapter_card_end"] - b4["chapter_card_start"], 3),
        "card": b4["chapter_card"], "soft_fade": True,
    })
    scenes += split_segment(b4["chapter_card_end"], b5["chapter_card_start"], [
        {
            "id": "s11_ch2_inundation_map", "type": "map", "image": "maps/map_03_dayton_20ft_inundation_cutaway.jpg",
            "weight": 1.55, "z0": 1.00, "z1": 1.14, "px0": -0.04, "px1": 0.04,
            "overlays": [{"type": "rodape", "title": "70,000 Stranded in Attics · Burning Gas Mains Overhead", "subtitle": "Fire engines stood trapped behind roaring rapids as snow began falling", "start": 0.6}],
        },
        {
            "id": "s12_ch2_patterson_ncr_pair", "type": "composite_pair",
            "image": "archive/arc_08_jh_patterson_portrait.jpg", "image_b": "archive/arc_04_flood_rescue_boat.jpg",
            "label_a": "John H. Patterson (NCR)", "label_b": "NCR Flat-Bottom Rescue Skiff",
            "weight": 1.25, "z0": 1.00, "z1": 1.08,
            "overlays": [{"type": "rodape", "title": "One Wooden Rescue Boat Every 7 Minutes", "subtitle": "NCR factory workers built 250+ skiffs overnight and saved thousands", "start": 0.6}],
        },
        {
            "id": "s13_ch2_motor_boat", "type": "archive", "image": "archive/arc_05_motor_boat_rescue.jpg",
            "frame_style": "fullbleed",
            "weight": 1.15, "z0": 1.02, "z1": 1.14,
            "overlays": [{"type": "rodape", "title": "The NCR Hills Became Dayton's Sanctuary", "subtitle": "Factory halls turned overnight into hospital, soup kitchen & city hall", "start": 0.6}],
        },
    ], archive_by_path)

    # ---- CHAPTER 3: REMEMBER THE PROMISES & ARTHUR MORGAN ----
    b6 = bmap["06_cap4_legacy_and_today"]
    chapters.append({"start": round(b5["chapter_card_start"], 2), "title": "3. $2 Million in 10 Days & Arthur Morgan's Five Dry Dams"})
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
            "weight": 0.95,
            "headline": "DAYTON'S 1913 FLOOD & CITIZEN RESPONSE",
            "left": {"title": "1913 CATASTROPHE", "value": "20 FT", "subtitle": "360+ dead · 20,000 homes ruined"},
            "right": {"title": "10-DAY PLEDGE DRIVE", "value": "$2M", "subtitle": "23,000 citizens funded their own plan"},
        },
        {
            "id": "s17_ch3_five_dams_map", "type": "map", "image": "maps/map_04_five_dry_dams_basin_map.jpg",
            "weight": 1.20, "z0": 1.00, "z1": 1.14, "px0": -0.04, "px1": 0.04,
            "overlays": [{"type": "rodape", "title": "1918–1922 · Five Giant Upstream Earthen Dry Dams", "subtitle": "Germantown, Englewood, Lockington, Taylorsville & Huffman (+40% margin)", "start": 0.6}],
        },
        {
            "id": "s16_ch3_morgan_pair", "type": "composite_pair",
            "image": "archive/arc_10_arthur_morgan_1921.jpg", "image_b": "archive/arc_12_ohio_fairfield_dam_nara.jpg",
            "label_a": "Arthur E. Morgan (Chief Engineer)", "label_b": "Retarding Basin Construction (NARA)",
            "weight": 1.35, "z0": 1.00, "z1": 1.08,
            "overlays": [{"type": "rodape", "title": "Don't Fight Four Rivers Downtown — Slow Them Upstream", "subtitle": "Arthur Morgan pioneered Ohio's landmark 1914 Conservancy Act", "start": 0.6}],
        },
        {
            "id": "s18_ch3_mcd_hq", "type": "today", "image": "today/today_02_mcd_building.jpg",
            "frame_style": "fullbleed",
            "weight": 1.25, "z0": 1.02, "z1": 1.12,
            "overlays": [{"type": "rodape", "title": "The Miami Conservancy District (Est. 1915)", "subtitle": "Upstream bottomland stays farmable nearly every month of the year", "start": 0.6}],
        },
    ], archive_by_path)

    # ---- CHAPTER 4: ONE CENTURY DRY & TODAY ----
    chapters.append({"start": round(b6["chapter_card_start"], 2), "title": "4. A Century Dry — How the Five Dams Still Guard Ohio"})
    foley_cues.append({"t": round(b6["chapter_card_start"] + 0.15, 2), "type": "parchment", "gain": 0.55})
    end_screen_start = round(total_dur - 19.5, 3)

    scenes.append({
        "id": "s19_ch4_card", "type": "chapter_card",
        "duration": round(b6["chapter_card_end"] - b6["chapter_card_start"], 3),
        "card": b6["chapter_card"], "soft_fade": True,
    })
    scenes += split_segment(b6["chapter_card_end"], end_screen_start, [
        {
            "id": "s20_ch4_dry_dam_cutaway", "type": "map", "image": "maps/map_05_dry_dam_cross_section.jpg",
            "weight": 1.35, "z0": 1.00, "z1": 1.03,
            "shots": [{"t": 0.0, "zoom": 1.00, "end_zoom": 1.02}, {"t": 5.2, "zoom": 1.02, "end_zoom": 1.04}, {"t": 10.4, "zoom": 1.04, "end_zoom": 1.02}, {"t": 15.6, "zoom": 1.02, "end_zoom": 1.00}],
            "overlays": [{"type": "rodape", "title": "Zero Movable Gates · Zero Valves · Zero Blackout Risk", "subtitle": "Fixed concrete conduits meter storm surges automatically by gravity alone", "start": 0.6}],
        },
        {
            "id": "s21_ch4_huffman_and_trail", "type": "composite_pair",
            "image": "today/today_01_huffman_dam.jpg", "image_b": "today/today_06_miami_river_trail.jpg",
            "label_a": "Huffman Dam Concrete Conduit", "label_b": "Dry Basin MetroParks Today",
            "weight": 1.30, "z0": 1.00, "z1": 1.08,
            "overlays": [{"type": "rodape", "title": "2,000+ Flood Storage Events Since 1922 — Zero Failures", "subtitle": "Dry grassy basins double as beloved hiking parks and farmland", "start": 0.6}],
        },
        {
            "id": "s22_ch4_morgan_tva", "type": "archive", "image": "archive/arc_11_arthur_morgan_tva.jpg",
            "frame_style": "photo",
            "weight": 1.10, "z0": 1.00, "z1": 1.12,
            "overlays": [{"type": "rodape", "title": "Arthur Morgan Later Became First Chairman of the TVA", "subtitle": "Dayton's engineering triumph reshaped river control across America", "start": 0.6}],
        },
        {
            "id": "s23_ch4_century_map", "type": "map", "image": "maps/map_06_dayton_century_dry_map.jpg",
            "weight": 1.05, "z0": 1.00, "z1": 1.12,
            "overlays": [{"type": "rodape", "title": "2005 & 2011 Extreme Storms Stopped Cold Upstream", "subtitle": "Billions of gallons pooled harmlessly behind the grassy embankments", "start": 0.6}],
        },
        {
            "id": "s24_ch4_dayton_today_pair", "type": "then_now",
            "image": "today/today_03_great_miami_river_02.jpg", "image_b": "today/today_05_carillon_wright_hall.jpg",
            "frame_style_a": "fullbleed", "frame_style_b": "fullbleed",
            "weight": 1.35, "z0": 1.02, "z1": 1.14,
            "overlays": [{"type": "rodape", "title": "TODAY · Dayton Riverwalk & Carillon Historical Park", "subtitle": "One of the proudest civic engineering triumphs in American history", "start": 0.6}],
        },
    ], archive_by_path)

    scenes.append({
        "id": "s25_end_screen", "type": "end_screen",
        "duration": round(total_dur - end_screen_start, 3),
        "headline": "HEARTLAND MAPPED",
        "subline": "Have you ever visited Dayton or driven across one of Ohio's dry dams?",
        "left_label": "WATCH NEXT: CHICAGO LIFTED & REVERSED",
        "right_label": "PLAYLIST: HEARTLAND DISASTERS",
    })

    spec = {
        "episode": "lf12_great_dayton_flood_1913",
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
HEARTLAND MAPPED — LONGO #12 (TERCA-FEIRA 19/01/2027)
THE 1913 GREAT DAYTON FLOOD: 20 FEET OF WATER & THE FIVE DRY DAMS THAT SAVED OHIO
================================================================================

DATA E HORARIO OFICIAIS (GRADE FIXA):
Terca-feira, 19/01/2027 — 09:00 (Horario de Roraima — YouTube + Facebook simultaneos!)

PASTA NO GOOGLE DRIVE:
[PENDENTE UPLOAD]

ARQUIVOS DESTE KIT:
- video.mp4 (1920x1080 | 24 FPS | {fmt_mmss(total_dur)} | -14 LUFS | Fish Audio Ethan)
- legendas.srt (Ingles revisado — subir em Subtitles -> English (United States) no YT e no FB!)
- thumbnail_a_map.jpg (1280x720 — Variante A ilustracao '20 FT UNDER · DAYTON'S DRY DAMS')
- thumbnail_b_archive.jpg (1280x720 — Variante B foto historica 1913 'OHIO'S DEADLIEST FLOOD')
- fontes_imagens.txt & fontes_musica.txt

--------------------------------------------------------------------------------
1. YOUTUBE — TITULO (COPIAR E COLAR — 92 caracteres)
--------------------------------------------------------------------------------
The 1913 Great Dayton Flood: 20 Feet of Water, Burning Roofs & the Dry Dams That Saved Ohio

(Alternativa A/B: How Dayton Built Five "Dry Dams" After Ohio's Deadliest 1913 Flood — and Never Flooded Again)

--------------------------------------------------------------------------------
2. YOUTUBE — DESCRICAO (COPIAR E COLAR)
--------------------------------------------------------------------------------
In March 1913, four days of freezing Easter weekend rain dumped up to 11 inches onto frozen Ohio soil, smashing Dayton's levees and sending a 20-foot wall of river water straight down Main Street—while ruptured gas mains set downtown rooftops blazing above the waterline.

Over 360 people died across the Miami Valley in Ohio's greatest natural disaster. Yet what happened next is one of the most astonishing civic comebacks in American history: NCR founder John H. Patterson converted his factory into an overnight rescue boatyard turning out one skiff every 7 minutes, 23,000 Dayton citizens pledged $2 million in 10 days, and self-taught engineer Arthur Morgan built five revolutionary "dry dams" with ZERO movable floodgates—keeping downtown Dayton completely dry for more than a century!

CHAPTERS:
{chr(10).join(ch_lines)}

HISTORICAL SOURCES & ARCHIVES:
{chr(10).join(src_lines)}

IMAGE CREDITS (CREATIVE COMMONS & PUBLIC DOMAIN):
{chr(10).join(cc_credits)}

Have you ever visited Dayton, toured Carillon Historical Park, or driven across one of Ohio's five dry dams? Tell us which state you're watching from down in the comments!

#GreatDaytonFlood #1913Flood #DaytonOhio #DryDams #MiamiConservancyDistrict #OhioHistory #EngineeringHistory #MidwestHistory #HeartlandMapped

--------------------------------------------------------------------------------
3. FACEBOOK NATIVO 16:9 — TITULO E LEGENDA (PUBLICAR JUNTO TER 19/01 09:00 RR!)
--------------------------------------------------------------------------------
TITULO FACEBOOK:
20 Feet Under Water, Burning Roofs & the Five "Dry Dams" That Saved Dayton Forever

LEGENDA FACEBOOK:
Imagine waking up to 20 FEET of freezing river water racing down Main Street—while whole downtown blocks catch fire right above the waterline so fire engines can't even reach them! 🌊🔥

In March 1913, Ohio suffered its deadliest natural disaster ever (360+ dead, 70,000 trapped in attics). Yet instead of waiting on Washington, Dayton's citizens raised $2 MILLION in 10 days—and engineer Arthur Morgan invented five giant "dry dams" with ZERO floodgates, valves, or switches! They've stopped over 2,000 floods since 1922, and downtown Dayton has NEVER flooded again!

Watch the full 8-minute documentary right here—and tell us if you've ever driven across Englewood or Huffman Dam! 👇

#DaytonOhio #1913Flood #OhioHistory #EngineeringHistory #MidwestHistory #DryDams #HeartlandMapped

--------------------------------------------------------------------------------
4. COMENTARIO PREPARADO / FIXADO (YT + FB — 5 MIN APOS PUBLICAR)
--------------------------------------------------------------------------------
250 rescue boats built overnight at an assembly line, $2 million pledged by ordinary citizens in 10 days, and FIVE dry dams with zero moving parts that haven't failed once in over a century! Have you ever visited Dayton or driven across one of Ohio's dry dams? Drop your state below! 👇🌊

--------------------------------------------------------------------------------
5. TAGS DO YOUTUBE STUDIO
--------------------------------------------------------------------------------
great dayton flood 1913, 1913 ohio flood documentary, dayton dry dams, miami conservancy district, arthur morgan engineer, john h patterson ncr boats, huffman dam ohio, englewood dam dayton, ohio deadliest natural disaster, carillon historical park, midwest engineering history, heartland mapped

--------------------------------------------------------------------------------
6. CHECKLIST YOUTUBE STUDIO & FACEBOOK (TER 19/01 · 09:00 RR)
--------------------------------------------------------------------------------
- Publico: "Nao, nao e conteudo para criancas" (Not made for kids).
- Legendas: subir `legendas.srt` em English (United States) no YouTube E no Facebook!
- Miniaturas YT (Test & Compare): subir `thumbnail_a_map.jpg` vs `thumbnail_b_archive.jpg`! (No Facebook usar `thumbnail_a_map.jpg`.)
- Playlist YT: adicionar na playlist "Heartland Disasters".
- Tela final YT (ultimos 20s): Card esquerdo -> Longo #06 Chicago Lifted & Reversed | Card direito -> Playlist "Heartland Disasters".
- Mid-rolls manuais (se monetizado):
{chr(10).join(midroll_lines)}
"""
    (EP / "youtube.txt").write_text(yt_txt, encoding="utf-8")

    t_arch = sum(s["duration"] for s in scenes if s["type"] in ("archive", "today", "then_now", "composite_pair"))
    t_map = sum(s["duration"] for s in scenes if s["type"] == "map")
    t_content = sum(s["duration"] for s in scenes if s["type"] != "end_screen")
    print(f"Built Longo 12 (Dayton Flood 1913) spec: {len(scenes)} scenes, total={sum(s['duration'] for s in scenes):.2f}s (audio={total_dur:.2f}s)")
    print(f"Visual Mix preview: archive+today={100*t_arch/t_content:.1f}%, house_map={100*t_map/t_content:.1f}%")
    for cl in ch_lines:
        print(" ", cl)


if __name__ == "__main__":
    main()
