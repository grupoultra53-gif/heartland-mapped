"""
Builds `longform_spec.json`, polishes `legendas.srt`, renders 2 Test & Compare thumbnails,
and exports `youtube.txt` for Longform 14 (Tue 26/01/2027 · 09:00 RR YT + FB):
"The 1888 Schoolhouse Blizzard: From a Mild Winter Morning to 235+ Dead on the Plains"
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
        ("dakota territory", "Dakota Territory"),
        ("south dakota", "South Dakota"),
        ("north dakota", "North Dakota"),
        ("nebraska", "Nebraska"),
        ("minnesota", "Minnesota"),
        ("iowa", "Iowa"),
        ("ord", "Ord"),
        ("valley county", "Valley County"),
        ("plainview", "Plainview"),
        ("minnie freeman", "Minnie Freeman"),
        ("lois royce", "Lois Royce"),
        ("etta shattuck", "Etta Shattuck"),
        ("alberta clipper", "Alberta Clipper"),
        ("army signal service", "Army Signal Service"),
        ("signal service", "Signal Service"),
        ("u.s. weather bureau", "U.S. Weather Bureau"),
        ("national weather service", "National Weather Service"),
        ("organic act of 1890", "Organic Act of 1890"),
        ("st. paul", "St. Paul"),
        ("great plains", "Great Plains"),
        ("children's blizzard", "Children's Blizzard"),
        ("schoolhouse blizzard", "Schoolhouse Blizzard"),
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


def build_lf14_thumbnails():
    if (EP / "thumb_a_base.jpg").exists():
        lines_a = [
            ("235+ DEAD", (255, 206, 46)),
            ("WALKING", (255, 252, 242)),
            ("HOME", (255, 252, 242)),
        ]
        bt.build_thumb(EP / "thumb_a_base.jpg", EP / "thumbnail_a_map.jpg", lines_a, badge="SCHOOLHOUSE BLIZZARD · 1888")

    src_p = EP / "archive" / "arc_04_cram_sod_house_nebraska.jpg"
    if src_p.exists():
        src = Image.open(src_p).convert("RGB")
        w, h = src.size
        scale = 720.0 / float(h)
        nw = int(round(w * scale))
        resized = src.resize((nw, 720), Image.Resampling.LANCZOS)
        resized = ImageEnhance.Contrast(resized).enhance(1.22)
        canvas = Image.new("RGB", (1280, 720), (16, 20, 26))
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
                px[x, y] = (int(16 * (1 - t) + r * t), int(20 * (1 - t) + g * t), int(26 * (1 - t) + b * t))
        b_base = EP / "thumb_b_archive_base.jpg"
        canvas.save(b_base, quality=95)
        lines_b = [
            ("THE 1888", (255, 252, 242)),
            ("CHILDREN'S", (255, 206, 46)),
            ("BLIZZARD", (255, 252, 242)),
        ]
        bt.build_thumb(b_base, EP / "thumbnail_b_archive.jpg", lines_b, badge="40° DROP IN MINUTES")


def main():
    build_lf14_thumbnails()
    if not (EP / "audio_timings.json").exists():
        print("LF14 Thumbnail B built! Waiting for Ethan audio + maps.")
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
    chapters.append({"start": 0.0, "title": "Cold Open: The Mild Morning That Killed 235+ (Jan 12, 1888)"})
    foley_cues.append({"t": 0.5, "type": "whoosh", "gain": 0.45})
    silence_dips.append((round(b1["speech_end"] - 4.5, 2), round(b1["speech_end"] - 3.0, 2)))

    scenes += split_segment(0.0, b1["block_end"], [
        {
            "id": "s01_cold_open_plains_map", "type": "map", "image": "maps/map_01_1888_plains_arctic_wall.jpg",
            "weight": 1.30, "z0": 1.04, "z1": 1.18, "px0": -0.04, "px1": 0.04, "first_cut": 2.3,
            "overlays": [{"type": "stat", "big": "235+ DEAD", "label": "THE CHILDREN'S BLIZZARD · JAN 12, 1888", "pos": "top_left", "start": 0.5, "end": 5.5}],
        },
        {
            "id": "s02_cold_open_dakota_engraving", "type": "archive", "image": "archive/arc_01_dakota_blizzard_engraving.jpg",
            "frame_style": "photo",
            "weight": 1.25, "z0": 1.00, "z1": 1.14,
            "overlays": [{"type": "rodape", "title": "Sent to Prairie Schoolhouses Without Heavy Coats", "subtitle": "A warm morning thaw turned into a 40-degree Arctic plunge in minutes", "start": 0.6}],
        },
        {
            "id": "s03_cold_open_sod_house", "type": "archive", "image": "archive/arc_04_cram_sod_house_nebraska.jpg",
            "frame_style": "photo",
            "weight": 1.25, "z0": 1.00, "z1": 1.12,
            "overlays": [{"type": "destaque", "lines": ["\"A solid, roaring white cliff\"", "\"racing across the flat horizon.\""], "attribution": "Great Plains Eyewitnesses — January 12, 1888", "pos": "bottom", "start": 0.7}],
        },
    ], archive_by_path)

    # ---- BLOCK 02: PROMISE MAP ----
    b3 = bmap["03_cap1_the_false_thaw"]
    foley_cues.append({"t": round(b2["speech_start"] + 0.5, 2), "type": "parchment", "gain": 0.52})
    scenes += split_segment(b1["block_end"], b3["chapter_card_start"], [
        {
            "id": "s04_promise_nyc_march_pair", "type": "composite_pair",
            "image": "archive/arc_12_march_1888_nyc_blizzard.jpg", "image_b": "archive/arc_13_march_1888_brooklyn.jpg",
            "label_a": "Wall Street · March 1888", "label_b": "East Coast Blizzard (2 Months Later)",
            "weight": 1.30, "z0": 1.00, "z1": 1.08,
            "overlays": [{"type": "stat", "big": "FORGOTTEN", "label": "NEW YORK'S MARCH STORM STOLE THE TEXTBOOKS", "pos": "top_left", "start": 0.5}],
        },
        {
            "id": "s05_promise_false_thaw_map", "type": "map", "image": "maps/map_02_false_thaw_clipper_map.jpg",
            "weight": 1.25, "z0": 1.00, "z1": 1.12,
            "overlays": [{"type": "rodape", "title": "Heartland Mapped", "subtitle": "Zero Warning, Minnie Freeman's Rope Rescue & the Birth of Modern Weather", "start": 0.6}],
        },
    ], archive_by_path)

    # ---- CHAPTER 1: FALSE THAW & BLIND SIGNAL SERVICE ----
    b4 = bmap["04_cap2_the_white_wall"]
    chapters.append({"start": round(b3["chapter_card_start"], 2), "title": "1. A Deceptive Thaw & a Blind Army Signal Service"})
    foley_cues.append({"t": round(b3["chapter_card_start"] + 0.15, 2), "type": "parchment", "gain": 0.58})

    scenes.append({
        "id": "s06_ch1_card", "type": "chapter_card",
        "duration": round(b3["chapter_card_end"] - b3["chapter_card_start"], 3),
        "card": b3["chapter_card"], "soft_fade": True,
    })
    scenes += split_segment(b3["chapter_card_end"], b4["chapter_card_start"], [
        {
            "id": "s07_ch1_butcher_homesteads_pair", "type": "composite_pair",
            "image": "archive/arc_05_reyner_sod_house_butcher.jpg", "image_b": "archive/arc_06_schreyer_house_butcher.jpg",
            "label_a": "1880s Nebraska Sod Homestead", "label_b": "Open Treeless Prairie Farms",
            "weight": 1.30, "z0": 1.00, "z1": 1.08,
            "overlays": [{"type": "rodape", "title": "Families Scattered Miles Apart Across Treeless Plains", "subtitle": "Children walked 2–3 miles to school wearing light sweaters & shawls", "start": 0.6}],
        },
        {
            "id": "s08_ch1_dakota_1886_map", "type": "oldmap_to_map", "image": "archive/arc_09_dakota_territory_1886_map.jpg",
            "image_b": "maps/map_01_1888_plains_arctic_wall.jpg", "intentional_callback": True,
            "weight": 1.15, "z0": 1.00, "z1": 1.12,
            "overlays": [{"type": "rodape", "title": "1886 War Dept Map · Vast Frontier With Sparse Telegraphs", "subtitle": "Rural homesteaders had zero direct connection to distant forecast desks", "start": 0.6}],
        },
        {
            "id": "s09_ch1_signal_service_pair", "type": "composite_pair",
            "image": "archive/arc_10_gen_greely_signal_service.jpg", "image_b": "archive/arc_03_carleton_weather_jan1888.jpg",
            "label_a": "Gen. A.W. Greely (Signal Service)", "label_b": "Jan 1888 Minnesota Weather Log",
            "weight": 1.30, "z0": 1.00, "z1": 1.08,
            "overlays": [{"type": "rodape", "title": "U.S. Army Signal Service Issued Zero Blizzard Warning", "subtitle": "An Arctic front raced southeast out of Canada at 40 mph timed for dismissal", "start": 0.6}],
        },
    ], archive_by_path)

    # ---- CHAPTER 2: THE WHITE WALL AT DISMISSAL ----
    b5 = bmap["05_cap3_minnie_freeman_heroism"]
    chapters.append({"start": round(b4["chapter_card_start"], 2), "title": "2. The White Wall Hits at School Dismissal"})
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
            "id": "s11_ch2_weather_chart_1888", "type": "archive", "image": "archive/arc_02_schoolhouse_blizzard_1888.jpg",
            "frame_style": "photo",
            "weight": 1.15, "z0": 1.00, "z1": 1.12,
            "overlays": [{"type": "rodape", "title": "40-Degree Plunge in Minutes · -20°F to -30°F by Nightfall", "subtitle": "60 mph gales blasted razor-fine ice dust that cut visibility to 3 feet", "start": 0.6}],
        },
        {
            "id": "s12_ch2_whiteout_cutaway", "type": "map", "image": "maps/map_03_schoolhouse_whiteout_dilemma.jpg",
            "weight": 1.40, "z0": 1.00, "z1": 1.14, "px0": -0.04, "px1": 0.04,
            "overlays": [{"type": "rodape", "title": "Teenage Teachers Faced an Impossible Life-or-Death Choice", "subtitle": "Stay in a freezing room out of coal — or send pupils into zero visibility?", "start": 0.6}],
        },
        {
            "id": "s13_ch2_ord_snow_and_train", "type": "composite_pair",
            "image": "archive/arc_08_ord_nebraska_snow_1907.jpg", "image_b": "archive/arc_07_broken_bow_train_butcher.jpg",
            "label_a": "Deep Winter Snow in Ord, Nebraska", "label_b": "Broken Bow, Nebraska Frontier Rail",
            "weight": 1.30, "z0": 1.00, "z1": 1.08,
            "overlays": [{"type": "rodape", "title": "Children Lost Just Yards From Warm Kitchen Windows", "subtitle": "Over 235 people froze across the Plains — up to 100 in Nebraska alone", "start": 0.6}],
        },
    ], archive_by_path)

    # ---- CHAPTER 3: MINNIE FREEMAN HEROISM ----
    b6 = bmap["06_cap4_legacy_and_today"]
    chapters.append({"start": round(b5["chapter_card_start"], 2), "title": "3. Minnie Freeman & the Courage of Prairie Teachers"})
    foley_cues.append({"t": round(b5["chapter_card_start"] + 0.15, 2), "type": "parchment", "gain": 0.58})
    silence_dips.append((round(b5["speech_end"] - 5.0, 2), round(b5["speech_end"] - 3.5, 2)))

    scenes.append({
        "id": "s14_ch3_card", "type": "chapter_card",
        "duration": round(b5["chapter_card_end"] - b5["chapter_card_start"], 3),
        "card": b5["chapter_card"], "soft_fade": True,
    })
    scenes += split_segment(b5["chapter_card_end"], b6["chapter_card_start"], [
        {
            "id": "s15_ch3_minnie_freeman_map", "type": "map", "image": "maps/map_04_minnie_freeman_ord_rescue.jpg",
            "weight": 1.45, "z0": 1.00, "z1": 1.14, "px0": -0.04, "px1": 0.04,
            "overlays": [
                {"type": "highlight_ring", "cx": 0.50, "cy": 0.50, "radius": 0.12, "color": "gold", "start": 0.8, "end": 5.5},
                {"type": "rodape", "title": "Ord, Nebraska · 19-Year-Old Teacher Minnie Freeman", "subtitle": "Tied all 13 students together with twine and led every one half a mile to safety", "start": 0.6},
            ],
        },
        {
            "id": "s16_ch3_scale_graphic", "type": "graphic", "graphic_type": "scale_compare",
            "weight": 1.15,
            "headline": "JANUARY 12, 1888 · PRAIRIE TRAGEDY & HEROISM",
            "left": {"title": "PLAINS DEATH TOLL", "value": "235+", "subtitle": "Dakota, Nebraska, Minnesota & Iowa"},
            "right": {"title": "MINNIE FREEMAN", "value": "13 / 13", "subtitle": "Every pupil saved through the whiteout"},
        },
        {
            "id": "s17_ch3_ord_aerial_and_sod", "type": "composite_pair",
            "image": "today/today_03_ord_valley_county_aerial.jpg", "image_b": "today/today_02_dowse_sod_house_nebraska.jpg",
            "label_a": "Valley County & Ord, Nebraska", "label_b": "Historic Nebraska Sod Building",
            "weight": 1.30, "z0": 1.00, "z1": 1.08,
            "overlays": [{"type": "rodape", "title": "Lois Royce, Etta Shattuck & Teachers Who Burned Desks", "subtitle": "Newspapers nationwide hailed Minnie Freeman as 'Nebraska's Fearless Maid'", "start": 0.6}],
        },
    ], archive_by_path)

    # ---- CHAPTER 4: WEATHER BUREAU & TODAY ----
    chapters.append({"start": round(b6["chapter_card_start"], 2), "title": "4. From Signal Service Failure to the U.S. Weather Bureau"})
    foley_cues.append({"t": round(b6["chapter_card_start"] + 0.15, 2), "type": "parchment", "gain": 0.55})
    end_screen_start = round(total_dur - 19.5, 3)

    scenes.append({
        "id": "s18_ch4_card", "type": "chapter_card",
        "duration": round(b6["chapter_card_end"] - b6["chapter_card_start"], 3),
        "card": b6["chapter_card"], "soft_fade": True,
    })
    scenes += split_segment(b6["chapter_card_end"], end_screen_start, [
        {
            "id": "s19_ch4_weather_bureau_reform", "type": "map", "image": "maps/map_05_1890_weather_bureau_chart.jpg",
            "weight": 1.30, "z0": 1.00, "z1": 1.03,
            "shots": [{"t": 0.0, "zoom": 1.00, "end_zoom": 1.02}, {"t": 5.2, "zoom": 1.02, "end_zoom": 1.04}, {"t": 10.4, "zoom": 1.04, "end_zoom": 1.02}, {"t": 15.6, "zoom": 1.02, "end_zoom": 1.00}],
            "overlays": [{"type": "rodape", "title": "Organic Act of 1890 · Birth of the Civilian Weather Bureau", "subtitle": "Direct ancestor of today's National Weather Service protecting Heartland towns", "start": 0.6}],
        },
        {
            "id": "s20_ch4_willis_moore", "type": "archive", "image": "archive/arc_11_willis_moore_weather_bureau.jpg",
            "frame_style": "photo",
            "weight": 1.10, "z0": 1.00, "z1": 1.12,
            "overlays": [{"type": "rodape", "title": "New Prairie Rules · Coal Stockpiles & Barn Guide Ropes", "subtitle": "Rural school boards ordered teachers never to dismiss into a whiteout", "start": 0.6}],
        },
        {
            "id": "s21_ch4_legacy_map", "type": "map", "image": "maps/map_06_plains_legacy_today_map.jpg",
            "weight": 1.25, "z0": 1.00, "z1": 1.12,
            "overlays": [{"type": "rodape", "title": "Every Modern Snow Day Echoes January 12, 1888", "subtitle": "Markers across Nebraska & South Dakota preserve the memory of 1888", "start": 0.6}],
        },
        {
            "id": "s22_ch4_school_and_ord_pair", "type": "composite_pair",
            "image": "today/today_01_harmony_school_nebraska.jpg", "image_b": "today/today_04_ord_nebraska_street.jpg",
            "label_a": "Preserved Nebraska Schoolhouse", "label_b": "Downtown Ord, Nebraska Today",
            "weight": 1.30, "z0": 1.00, "z1": 1.08,
            "overlays": [{"type": "rodape", "title": "TODAY · Restored One-Room Schoolhouses Across the Plains", "subtitle": "Standing sentinel beside wide Nebraska winter wheat fields", "start": 0.6}],
        },
        {
            "id": "s23_ch4_winter_prairie_today", "type": "today", "image": "today/today_05_bauermeister_prairie_ne.jpg",
            "frame_style": "fullbleed",
            "weight": 1.25, "z0": 1.02, "z1": 1.14,
            "overlays": [{"type": "rodape", "title": "Remembering the Children's Blizzard of January 1888", "subtitle": "A tragedy that forever reshaped how America forecasts winter storms", "start": 0.6}],
        },
    ], archive_by_path)

    scenes.append({
        "id": "s24_end_screen", "type": "end_screen",
        "duration": round(total_dur - end_screen_start, 3),
        "headline": "HEARTLAND MAPPED",
        "subline": "Did your family homestead on the Great Plains in the 1880s? Tell us!",
        "left_label": "WATCH NEXT: 1940 ARMISTICE BLIZZARD",
        "right_label": "PLAYLIST: HEARTLAND DISASTERS",
    })

    spec = {
        "episode": "lf14_schoolhouse_blizzard_1888",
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
HEARTLAND MAPPED — LONGO #14 (TERCA-FEIRA 26/01/2027)
THE 1888 SCHOOLHOUSE BLIZZARD: FROM A MILD MORNING TO 235+ DEAD ON THE PLAINS
================================================================================

DATA E HORARIO OFICIAIS (GRADE FIXA):
Terca-feira, 26/01/2027 — 09:00 (Horario de Roraima — YouTube + Facebook simultaneos!)

PASTA NO GOOGLE DRIVE:
[PENDENTE UPLOAD]

ARQUIVOS DESTE KIT:
- video.mp4 (1920x1080 | 24 FPS | {fmt_mmss(total_dur)} | -14 LUFS | Fish Audio Ethan)
- legendas.srt (Ingles revisado — subir em Subtitles -> English (United States) no YT e no FB!)
- thumbnail_a_map.jpg (1280x720 — Variante A ilustracao '235+ DEAD WALKING HOME')
- thumbnail_b_archive.jpg (1280x720 — Variante B foto historica Nebraska 'THE 1888 CHILDREN'S BLIZZARD')
- fontes_imagens.txt & fontes_musica.txt

--------------------------------------------------------------------------------
1. YOUTUBE — TITULO (COPIAR E COLAR — 85 caracteres)
--------------------------------------------------------------------------------
The 1888 Schoolhouse Blizzard: From a Mild Winter Morning to 235+ Dead on the Plains

(Alternativa A/B: The Forgotten 1888 Children's Blizzard: How a 40°F Drop Stranded Prairie Schools)

--------------------------------------------------------------------------------
2. YOUTUBE — DESCRICAO (COPIAR E COLAR)
--------------------------------------------------------------------------------
On the morning of Thursday, January 12, 1888, pioneer parents across Dakota Territory, Nebraska, Minnesota, and Iowa felt a gentle warm thaw melting winter snow and sent thousands of children off to tiny prairie schoolhouses without heavy coats.

By afternoon dismissal, an unforecasted wall of Arctic ice dust plunged temperatures 40 degrees in minutes, killing more than 235 people—so many of them boys and girls lost yards from their own front doors that history remembers it as the Children's Blizzard. Discover why the U.S. Army Signal Service left the Plains blind, relive 19-year-old teacher Minnie Freeman's heroic twine-chain rescue of 13 students near Ord, Nebraska, and see how 1888 birthed the civilian U.S. Weather Bureau.

CHAPTERS:
{chr(10).join(ch_lines)}

HISTORICAL SOURCES & ARCHIVES:
{chr(10).join(src_lines)}

IMAGE CREDITS (CREATIVE COMMONS & PUBLIC DOMAIN):
{chr(10).join(cc_credits)}

Did your family have homesteading ancestors on the Great Plains in the 1880s—or had you ever heard Minnie Freeman's story? Tell us which state you're watching from down in the comments!

#SchoolhouseBlizzard #ChildrensBlizzard1888 #NebraskaHistory #DakotaTerritory #MinnieFreeman #WeatherHistory #GreatPlains #HeartlandMapped

--------------------------------------------------------------------------------
3. FACEBOOK NATIVO 16:9 — TITULO E LEGENDA (PUBLICAR JUNTO TER 26/01 09:00 RR!)
--------------------------------------------------------------------------------
TITULO FACEBOOK:
They Left for School Without Coats — The Forgotten 1888 Children's Blizzard (235+ Dead)

LEGENDA FACEBOOK:
On January 12, 1888, a mild morning thaw fooled pioneer parents across Nebraska, Dakota Territory, Minnesota & Iowa into sending children to one-room prairie schoolhouses without heavy coats. ❄️🗺️

With ZERO advance warning from the Army Signal Service, an Arctic white wall slammed the Plains right at dismissal time—dropping temperatures 40 degrees in minutes and cutting visibility to 3 feet! Over 235 people froze, yet 19-year-old Nebraska teacher Minnie Freeman tied all 13 of her students together with twine and marched them half a mile through the howling whiteout—saving EVERY SINGLE CHILD!

Watch the full 8-minute documentary right here and tell us if your family has Great Plains roots! 👇

#ChildrensBlizzard #SchoolhouseBlizzard #1888Blizzard #Nebraska #SouthDakota #MidwestHistory #WeatherHistory #HeartlandMapped

--------------------------------------------------------------------------------
4. COMENTARIO PREPARADO / FIXADO (YT + FB — 5 MIN APOS PUBLICAR)
--------------------------------------------------------------------------------
Nineteen-year-old Minnie Freeman tied all 13 of her students together with twine when the roof ripped off her Nebraska sod schoolhouse—and marched every single one half a mile through a 60 mph whiteout to safety! Had you ever heard her story before today? Drop your state below! 👇❄️

--------------------------------------------------------------------------------
5. TAGS DO YOUTUBE STUDIO
--------------------------------------------------------------------------------
schoolhouse blizzard 1888, childrens blizzard january 12 1888, minnie freeman ord nebraska, thirteen were saved 1888, nebraska dakota blizzard 1888, army signal service weather bureau 1890, solomon butcher sod house, forgotten american disasters, great plains history, heartland mapped

--------------------------------------------------------------------------------
6. CHECKLIST YOUTUBE STUDIO & FACEBOOK (TER 26/01 · 09:00 RR)
--------------------------------------------------------------------------------
- Publico: "Nao, nao e conteudo para criancas" (Not made for kids).
- Legendas: subir `legendas.srt` em English (United States) no YouTube E no Facebook!
- Miniaturas YT (Test & Compare): subir `thumbnail_a_map.jpg` vs `thumbnail_b_archive.jpg`! (No Facebook usar `thumbnail_a_map.jpg`.)
- Playlist YT: adicionar na playlist "Heartland Disasters".
- Tela final YT (ultimos 20s): Card esquerdo -> Longo #08 1940 Armistice Day Blizzard | Card direito -> Playlist "Heartland Disasters".
- Mid-rolls manuais (se monetizado):
{chr(10).join(midroll_lines)}
"""
    (EP / "youtube.txt").write_text(yt_txt, encoding="utf-8")

    t_arch = sum(s["duration"] for s in scenes if s["type"] in ("archive", "today", "then_now", "composite_pair"))
    t_map = sum(s["duration"] for s in scenes if s["type"] == "map")
    t_content = sum(s["duration"] for s in scenes if s["type"] != "end_screen")
    print(f"Built Longo 14 (Schoolhouse Blizzard 1888) spec: {len(scenes)} scenes, total={sum(s['duration'] for s in scenes):.2f}s (audio={total_dur:.2f}s)")
    print(f"Visual Mix preview: archive+today={100*t_arch/t_content:.1f}%, house_map={100*t_map/t_content:.1f}%")
    for cl in ch_lines:
        print(" ", cl)


if __name__ == "__main__":
    main()
