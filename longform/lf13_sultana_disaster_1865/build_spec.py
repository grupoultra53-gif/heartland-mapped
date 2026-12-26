"""
Builds `longform_spec.json`, polishes `legendas.srt`, renders 2 Test & Compare thumbnails,
and exports `youtube.txt` for Longform 13 (Fri 22/01/2027 · 09:00 RR YT + FB):
"The 1865 SS Sultana Disaster: Deadlier Than the Titanic — Right on the Mississippi River"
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
        ("sultana", "Sultana"),
        ("ss sultana", "SS Sultana"),
        ("rms titanic", "RMS Titanic"),
        ("titanic", "Titanic"),
        ("mississippi river", "Mississippi River"),
        ("vicksburg", "Vicksburg"),
        ("cairo", "Cairo"),
        ("helena", "Helena"),
        ("memphis", "Memphis"),
        ("marion", "Marion"),
        ("arkansas", "Arkansas"),
        ("andersonville", "Andersonville"),
        ("cahaba", "Cahaba"),
        ("james cass mason", "James Cass Mason"),
        ("reuben hatch", "Reuben Hatch"),
        ("frederic speed", "Frederic Speed"),
        ("thomas bankes", "Thomas Bankes"),
        ("bostona", "Bostona"),
        ("paddy's hen and chickens", "Paddy's Hen and Chickens"),
        ("abraham lincoln", "Abraham Lincoln"),
        ("john wilkes booth", "John Wilkes Booth"),
        ("joseph johnston", "Joseph Johnston"),
        ("mansfield", "Mansfield"),
        ("knoxville", "Knoxville"),
        ("jerry potter", "Jerry Potter"),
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


def build_lf13_thumbnails():
    if (EP / "thumb_a_base.jpg").exists():
        lines_a = [
            ("DEADLIER", (255, 206, 46)),
            ("THAN THE", (255, 252, 242)),
            ("TITANIC", (255, 252, 242)),
        ]
        bt.build_thumb(EP / "thumb_a_base.jpg", EP / "thumbnail_a_map.jpg", lines_a, badge="MISSISSIPPI RIVER · 1865")

    src_p = EP / "archive" / "arc_01_sultana_helena_1865.jpg"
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
            ("2,100 ON A", (255, 252, 242)),
            ("376-SEAT", (255, 206, 46)),
            ("STEAMBOAT", (255, 252, 242)),
        ]
        bt.build_thumb(b_base, EP / "thumbnail_b_archive.jpg", lines_b, badge="SS SULTANA · APRIL 27, 1865")


def main():
    build_lf13_thumbnails()
    if not (EP / "audio_timings.json").exists():
        print("LF13 Thumbnail B built! Waiting for Ethan audio + maps.")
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
    chapters.append({"start": 0.0, "title": "Cold Open: Deadlier Than the Titanic on the Mississippi (1865)"})
    foley_cues.append({"t": 0.5, "type": "whoosh", "gain": 0.45})
    silence_dips.append((round(b1["speech_end"] - 4.5, 2), round(b1["speech_end"] - 3.0, 2)))

    scenes += split_segment(0.0, b1["block_end"], [
        {
            "id": "s01_cold_open_sultana_route", "type": "map", "image": "maps/map_01_sultana_mississippi_route.jpg",
            "weight": 1.30, "z0": 1.04, "z1": 1.18, "px0": -0.04, "px1": 0.04, "first_cut": 2.3,
            "overlays": [{"type": "stat", "big": "1,547–1,800 DEAD", "label": "WORST MARITIME DISASTER IN U.S. HISTORY", "pos": "top_left", "start": 0.5, "end": 5.5}],
        },
        {
            "id": "s02_cold_open_helena_photo", "type": "archive", "image": "archive/arc_01_sultana_helena_1865.jpg",
            "frame_style": "fullbleed",
            "weight": 1.30, "z0": 1.02, "z1": 1.14,
            "overlays": [{"type": "rodape", "title": "Licensed for 376 · Crammed With Over 2,100 Soldiers", "subtitle": "Final photograph of the SS Sultana at Helena, Arkansas — hours before the blast", "start": 0.6}],
        },
        {
            "id": "s03_cold_open_explosion", "type": "archive", "image": "archive/arc_04_sultana_disaster_harpers.jpg",
            "frame_style": "photo",
            "weight": 1.20, "z0": 1.00, "z1": 1.12,
            "overlays": [{"type": "destaque", "lines": ["\"Deadlier than the Titanic —\"", "\"47 years before the iceberg.\""], "attribution": "April 27, 1865 · 7 Miles North of Memphis", "pos": "bottom", "start": 0.7}],
        },
    ], archive_by_path)

    # ---- BLOCK 02: PROMISE MAP ----
    b3 = bmap["03_cap1_vicksburg_bribery"]
    foley_cues.append({"t": round(b2["speech_start"] + 0.5, 2), "type": "parchment", "gain": 0.52})
    scenes += split_segment(b1["block_end"], b3["chapter_card_start"], [
        {
            "id": "s04_promise_tintype", "type": "archive", "image": "archive/arc_02_sultana_tintype.jpg",
            "frame_style": "photo",
            "weight": 1.25, "z0": 1.00, "z1": 1.12,
            "overlays": [{"type": "stat", "big": "6X LEGAL LIMIT", "label": "ENGINEERED BY BRIBERY & ONE RUSHED BOILER PATCH", "pos": "top_left", "start": 0.5}],
        },
        {
            "id": "s05_promise_overcrowded_cutaway", "type": "map", "image": "maps/map_02_sultana_overcrowded_cutaway.jpg",
            "weight": 1.25, "z0": 1.00, "z1": 1.12,
            "overlays": [{"type": "rodape", "title": "Heartland Mapped", "subtitle": "How Greed Doomed 2,100 Midwestern Boys — & Where the Wreck Lies Today", "start": 0.6}],
        },
    ], archive_by_path)

    # ---- CHAPTER 1: VICKSBURG BRIBERY & BOILER PATCH ----
    b4 = bmap["04_cap2_2am_explosion"]
    chapters.append({"start": round(b3["chapter_card_start"], 2), "title": "1. Vicksburg — Greed, Bribery & a Rushed Boiler Patch"})
    foley_cues.append({"t": round(b3["chapter_card_start"] + 0.15, 2), "type": "parchment", "gain": 0.58})

    scenes.append({
        "id": "s06_ch1_card", "type": "chapter_card",
        "duration": round(b3["chapter_card_end"] - b3["chapter_card_start"], 3),
        "card": b3["chapter_card"], "soft_fade": True,
    })
    scenes += split_segment(b3["chapter_card_end"], b4["chapter_card_start"], [
        {
            "id": "s07_ch1_andersonville_pair", "type": "composite_pair",
            "image": "archive/arc_06_andersonville_birdseye.jpg", "image_b": "archive/arc_07_andersonville_south.jpg",
            "label_a": "Andersonville Prison (Aug 1864)", "label_b": "Confederate POW Stockade",
            "weight": 1.25, "z0": 1.00, "z1": 1.08,
            "overlays": [{"type": "rodape", "title": "Survivors of Andersonville & Cahaba Heading Home", "subtitle": "Mostly young Midwestern farm boys from Ohio, Indiana, Michigan & Kentucky", "start": 0.6}],
        },
        {
            "id": "s08_ch1_camp_fisk", "type": "archive", "image": "archive/arc_05_camp_fisk_vicksburg_1865.jpg",
            "frame_style": "photo",
            "weight": 1.25, "z0": 1.00, "z1": 1.12,
            "overlays": [{"type": "rodape", "title": "Camp Fisk Outside Vicksburg · $5 Per Enlisted Soldier", "subtitle": "Capt. Mason & Quartermaster Hatch cut a quiet deal bypassing rival boats", "start": 0.6}],
        },
        {
            "id": "s09_ch1_boiler_cutaway", "type": "map", "image": "maps/map_03_sultana_boiler_patch_cutaway.jpg",
            "weight": 1.15, "z0": 1.00, "z1": 1.14, "px0": -0.04, "px1": 0.04,
            "overlays": [{"type": "rodape", "title": "A 24-Hour Thin Metal Patch Instead of a 3-Day Repair", "subtitle": "Overloaded decks groaned visibly as Mason rushed north before losing fares", "start": 0.6}],
        },
    ], archive_by_path)

    # ---- CHAPTER 2: APRIL 27, 2:00 AM EXPLOSION ----
    b5 = bmap["05_cap3_buried_in_history"]
    chapters.append({"start": round(b4["chapter_card_start"], 2), "title": "2. April 27, 1865 · 2:00 AM — Inferno on the Mississippi"})
    foley_cues.append({"t": round(b4["chapter_card_start"] + 0.15, 2), "type": "parchment", "gain": 0.60})
    foley_cues.append({"t": round(b4["speech_start"] + 30.0, 2), "type": "whoosh", "gain": 0.50})
    silence_dips.append((round(b4["speech_end"] - 5.0, 2), round(b4["speech_end"] - 3.5, 2)))

    scenes.append({
        "id": "s10_ch2_card", "type": "chapter_card",
        "duration": round(b4["chapter_card_end"] - b4["chapter_card_start"], 3),
        "card": b4["chapter_card"], "soft_fade": True,
    })
    scenes += split_segment(b4["chapter_card_end"], b5["chapter_card_start"], [
        {
            "id": "s11_ch2_flooded_mississippi", "type": "archive", "image": "archive/arc_08_mississippi_crevasse_1872.jpg",
            "frame_style": "photo",
            "weight": 1.15, "z0": 1.00, "z1": 1.12,
            "overlays": [{"type": "rodape", "title": "Pushing Upriver Against a Three-Mile-Wide Spring Flood", "subtitle": "Top-heavy swaying sloshed water off red-hot interconnected boiler plates", "start": 0.6}],
        },
        {
            "id": "s12_ch2_explosion_map", "type": "map", "image": "maps/map_04_memphis_2am_explosion_map.jpg",
            "weight": 1.15, "z0": 1.00, "z1": 1.14, "px0": -0.04, "px1": 0.04,
            "overlays": [
                {"type": "highlight_ring", "cx": 0.50, "cy": 0.45, "radius": 0.12, "color": "red", "start": 0.8, "end": 5.5},
                {"type": "rodape", "title": "2:00 AM · Paddy's Hen & Chickens Islands", "subtitle": "Three of four boilers blew sky-high, heard seven miles away in Memphis", "start": 0.6},
            ],
        },
        {
            "id": "s13_ch2_memphis_river_today", "type": "today", "image": "today/today_04_memphis_bridge.jpg",
            "frame_style": "fullbleed",
            "weight": 1.20, "z0": 1.02, "z1": 1.14,
            "overlays": [{"type": "rodape", "title": "Freezing Floodwaters Three Miles Wide in Pitch Darkness", "subtitle": "Starved survivors clung to wooden shutters & hay bales drifting past Memphis", "start": 0.6}],
        },
    ], archive_by_path)

    # ---- CHAPTER 3: BURIED ON PAGE SIX ----
    b6 = bmap["06_cap4_soybean_field_and_today"]
    chapters.append({"start": round(b5["chapter_card_start"], 2), "title": "3. Deadlier Than Titanic — Why America Forgot"})
    foley_cues.append({"t": round(b5["chapter_card_start"] + 0.15, 2), "type": "parchment", "gain": 0.60})
    foley_cues.append({"t": round(b5["speech_start"] + 34.0, 2), "type": "bell", "gain": 0.45})
    silence_dips.append((round(b5["speech_end"] - 5.0, 2), round(b5["speech_end"] - 3.5, 2)))

    scenes.append({
        "id": "s14_ch3_card", "type": "chapter_card",
        "duration": round(b5["chapter_card_end"] - b5["chapter_card_start"], 3),
        "card": b5["chapter_card"], "soft_fade": True,
    })
    scenes += split_segment(b5["chapter_card_end"], b6["chapter_card_start"], [
        {
            "id": "s15_ch3_scale_graphic", "type": "graphic", "graphic_type": "scale_compare",
            "weight": 1.20,
            "headline": "DEADLIEST MARITIME TRAGEDIES IN U.S. MEMORY",
            "left": {"title": "RMS TITANIC (1912)", "value": "1,517", "subtitle": "World-famous North Atlantic ocean liner"},
            "right": {"title": "SS SULTANA (1865)", "value": "1,547–1,800", "subtitle": "Mississippi riverboat · Virtually forgotten"},
        },
        {
            "id": "s16_ch3_lincoln_train_pair", "type": "composite_pair",
            "image": "archive/arc_09_lincoln_funeral_engine.jpg", "image_b": "archive/arc_11_lincoln_funeral_harrisburg.jpg",
            "label_a": "Lincoln Funeral Engine 'Nashville'", "label_b": "April 1865 National Mourning",
            "weight": 1.35, "z0": 1.00, "z1": 1.08,
            "overlays": [{"type": "rodape", "title": "Overshadowed by Lincoln's Funeral & Booth's Capture", "subtitle": "War-weary Northern newspapers buried the tragedy on the back pages", "start": 0.6}],
        },
        {
            "id": "s17_ch3_midwest_loss_chart", "type": "map", "image": "maps/map_05_sultana_midwest_states_chart.jpg",
            "weight": 1.10, "z0": 1.00, "z1": 1.03,
            "shots": [{"t": 0.0, "zoom": 1.00, "end_zoom": 1.02}, {"t": 5.2, "zoom": 1.02, "end_zoom": 1.04}, {"t": 10.4, "zoom": 1.04, "end_zoom": 1.02}, {"t": 15.6, "zoom": 1.02, "end_zoom": 1.00}],
            "overlays": [{"type": "rodape", "title": "Zero Living Persons Ever Punished for the Disaster", "subtitle": "Small Ohio, Indiana & Michigan farm towns waited in vain at train depots", "start": 0.6}],
        },
    ], archive_by_path)

    # ---- CHAPTER 4: BENEATH AN ARKANSAS SOYBEAN FIELD ----
    chapters.append({"start": round(b6["chapter_card_start"], 2), "title": "4. Buried Under an Arkansas Soybean Field Today"})
    foley_cues.append({"t": round(b6["chapter_card_start"] + 0.15, 2), "type": "parchment", "gain": 0.55})
    end_screen_start = round(total_dur - 19.5, 3)

    scenes.append({
        "id": "s18_ch4_card", "type": "chapter_card",
        "duration": round(b6["chapter_card_end"] - b6["chapter_card_start"], 3),
        "card": b6["chapter_card"], "soft_fade": True,
    })
    scenes += split_segment(b6["chapter_card_end"], end_screen_start, [
        {
            "id": "s19_ch4_meander_chart", "type": "archive", "image": "archive/arc_12_mississippi_meander_map.jpg",
            "frame_style": "photo",
            "weight": 1.15, "z0": 1.00, "z1": 1.14,
            "overlays": [{"type": "rodape", "title": "The Restless Mississippi Shifted Nearly 2 Miles East", "subtitle": "Decades of sediment buried the charred wooden hull deep inland", "start": 0.6}],
        },
        {
            "id": "s20_ch4_soybean_burial_map", "type": "map", "image": "maps/map_06_soybean_field_river_shift.jpg",
            "weight": 1.35, "z0": 1.00, "z1": 1.12,
            "overlays": [{"type": "rodape", "title": "1982 · Core Drills Struck Charred Planks 32 Feet Down", "subtitle": "Jerry Potter located the SS Sultana beneath a peaceful Arkansas farm", "start": 0.6}],
        },
        {
            "id": "s21_ch4_soybean_and_marker", "type": "composite_pair",
            "image": "today/today_02_arkansas_soybean_field.jpg", "image_b": "today/today_03_sultana_historic_marker.jpg",
            "label_a": "Arkansas Delta Soybean Farmland", "label_b": "SS Sultana Historic Marker",
            "weight": 1.35, "z0": 1.00, "z1": 1.08,
            "overlays": [{"type": "rodape", "title": "TODAY · Marion, Arkansas & the Sultana Disaster Museum", "subtitle": "Keeping the memory of 2,100 Midwestern soldiers alive forever", "start": 0.6}],
        },
        {
            "id": "s22_ch4_mississippi_today", "type": "today", "image": "today/today_05_mississippi_eunice_ar.jpg",
            "frame_style": "fullbleed",
            "weight": 1.25, "z0": 1.02, "z1": 1.14,
            "overlays": [{"type": "rodape", "title": "April 27, 1865 · America's Forgotten Maritime Grave", "subtitle": "They survived Andersonville & Cahaba — only to vanish miles from home", "start": 0.6}],
        },
    ], archive_by_path)

    scenes.append({
        "id": "s23_end_screen", "type": "end_screen",
        "duration": round(total_dur - end_screen_start, 3),
        "headline": "HEARTLAND MAPPED",
        "subline": "Had you ever heard of the SS Sultana before today? Tell us below!",
        "left_label": "WATCH NEXT: SS EASTLAND (1915)",
        "right_label": "PLAYLIST: HEARTLAND DISASTERS",
    })

    spec = {
        "episode": "lf13_sultana_disaster_1865",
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
HEARTLAND MAPPED — LONGO #13 (SEXTA-FEIRA 22/01/2027)
THE 1865 SS SULTANA DISASTER: DEADLIER THAN THE TITANIC ON THE MISSISSIPPI
================================================================================

DATA E HORARIO OFICIAIS (GRADE FIXA):
Sexta-feira, 22/01/2027 — 09:00 (Horario de Roraima — YouTube + Facebook simultaneos!)

PASTA NO GOOGLE DRIVE:
[PENDENTE UPLOAD]

ARQUIVOS DESTE KIT:
- video.mp4 (1920x1080 | 24 FPS | {fmt_mmss(total_dur)} | -14 LUFS | Fish Audio Ethan)
- legendas.srt (Ingles revisado — subir em Subtitles -> English (United States) no YT e no FB!)
- thumbnail_a_map.jpg (1280x720 — Variante A ilustracao 'DEADLIER THAN THE TITANIC')
- thumbnail_b_archive.jpg (1280x720 — Variante B foto historica 1865 '2,100 ON A 376-SEAT STEAMBOAT')
- fontes_imagens.txt & fontes_musica.txt

--------------------------------------------------------------------------------
1. YOUTUBE — TITULO (COPIAR E COLAR — 88 caracteres)
--------------------------------------------------------------------------------
The 1865 SS Sultana Disaster: Deadlier Than the Titanic — Right on the Mississippi River

(Alternativa A/B: Why Almost Nobody Knows America's Worst Maritime Disaster (Deadlier Than Titanic))

--------------------------------------------------------------------------------
2. YOUTUBE — DESCRICAO (COPIAR E COLAR)
--------------------------------------------------------------------------------
Ask almost anyone to name America's worst maritime disaster and they think of the Titanic. Yet 47 years before that iceberg, an even deadlier catastrophe unfolded right in the heart of America on the swollen Mississippi River.

In the early hours of April 27, 1865, the wooden side-wheel steamboat SS Sultana—legally licensed for just 376 people but illegally crammed with over 2,100 newly freed Union POWs from Ohio, Indiana, Michigan, Kentucky, and Tennessee—blew sky-high seven miles north of Memphis. Between 1,547 and 1,800 souls died in a single night, yet Lincoln's funeral train and John Wilkes Booth's capture buried the story on the back pages—and today the charred hull rests 32 feet underground beneath an Arkansas soybean field.

CHAPTERS:
{chr(10).join(ch_lines)}

HISTORICAL SOURCES & ARCHIVES:
{chr(10).join(src_lines)}

IMAGE CREDITS (CREATIVE COMMONS & PUBLIC DOMAIN):
{chr(10).join(cc_credits)}

Did one of your ancestors serve in a Midwest Civil War regiment—or had you ever heard of the SS Sultana before today? Tell us which state you're watching from down in the comments!

#SSSultana #SultanaDisaster #MississippiRiver #CivilWarHistory #MidwestHistory #ForgottenHistory #TitanicComparison #HeartlandMapped

--------------------------------------------------------------------------------
3. FACEBOOK NATIVO 16:9 — TITULO E LEGENDA (PUBLICAR JUNTO SEX 22/01 09:00 RR!)
--------------------------------------------------------------------------------
TITULO FACEBOOK:
Deadlier Than the Titanic — The Forgotten 1865 Mississippi River Disaster (SS Sultana)

LEGENDA FACEBOOK:
47 years BEFORE the Titanic, an even DEADLIER maritime disaster unfolded right on the Mississippi River—and almost nobody learned about it in school! 🚢🔥

Legally built for 376 passengers, the SS Sultana was packed via bribery with over 2,100 exhausted Union soldiers heading home to Ohio, Indiana, Michigan, Kentucky & Tennessee from Confederate prison camps. At 2 AM on April 27, 1865, three of her four boilers exploded north of Memphis—killing 1,547 to 1,800 people (MORE than the Titanic's 1,517!). Why did history bury it? Lincoln's funeral train was rolling across the Midwest that very week—and today the wreck rests 32 feet beneath an Arkansas soybean field!

Watch the full 8-minute documentary right here and tell us if you ever heard of the SS Sultana! 👇

#SSSultana #ForgottenHistory #CivilWarHistory #MississippiRiver #MidwestHistory #USHistory #HeartlandMapped

--------------------------------------------------------------------------------
4. COMENTARIO PREPARADO / FIXADO (YT + FB — 5 MIN APOS PUBLICAR)
--------------------------------------------------------------------------------
2,100 Union soldiers crammed onto a 376-capacity steamboat, 1,547–1,800 lives lost (deadlier than the Titanic), ZERO people ever punished—and today the wreck lies 32 feet under an Arkansas soybean field! Had you ever heard of the SS Sultana before today? Drop your state below! 👇🚢

--------------------------------------------------------------------------------
5. TAGS DO YOUTUBE STUDIO
--------------------------------------------------------------------------------
ss sultana disaster 1865, deadlier than titanic, worst maritime disaster in us history, mississippi river steamboat explosion, sultana soybean field arkansas, marion arkansas sultana museum, andersonville pows sultana, vicksburg bribery sultana, civil war forgotten history, midwest history documentary, heartland mapped

--------------------------------------------------------------------------------
6. CHECKLIST YOUTUBE STUDIO & FACEBOOK (SEX 22/01 · 09:00 RR)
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

    t_arch = sum(s["duration"] for s in scenes if s["type"] in ("archive", "today", "then_now", "composite_pair"))
    t_map = sum(s["duration"] for s in scenes if s["type"] == "map")
    t_content = sum(s["duration"] for s in scenes if s["type"] != "end_screen")
    print(f"Built Longo 13 (SS Sultana 1865) spec: {len(scenes)} scenes, total={sum(s['duration'] for s in scenes):.2f}s (audio={total_dur:.2f}s)")
    print(f"Visual Mix preview: archive+today={100*t_arch/t_content:.1f}%, house_map={100*t_map/t_content:.1f}%")
    for cl in ch_lines:
        print(" ", cl)


if __name__ == "__main__":
    main()
