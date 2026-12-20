"""
Builds `longform_spec.json`, polishes `legendas.srt`, renders 2 Test & Compare thumbnails,
and exports `youtube.txt` for Longform 06 (Tue 29/12/2026 · 09:00 RR YT + FB):
"How Chicago Lifted an Entire City & Reversed a River"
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

    # Fix Whisper gap around "even more audacious than lifting its buildings: reverse the river itself..."
    txt = re.sub(
        r"(\d+)\r?\n(\d{2}:\d{2}:\d{2},\d{3}) --> (\d{2}:\d{2}:\d{2},\d{3})\r?\nthan\r?\n\r?\n(\d+)\r?\n(\d{2}:\d{2}:\d{2},\d{3}) --> (\d{2}:\d{2}:\d{2},\d{3})\r?\nlifting at a massive 28 -mile canal,",
        r"\1\n\2 --> \3\nthan lifting its buildings:\nreverse the river itself. In 1892,\n\n\4\n\5 --> \6\nengineers blasted a massive 28-mile canal,",
        txt,
    )

    fixes = [
        ("5 %", "5%"),
        ("28 -mile", "28-mile"),
        ("28\n-mile", "28-mile"),
        ("mid -1850s", "mid-1850s"),
        ("fastest -growing", "fastest-growing"),
        ("knee -deep", "knee-deep"),
        ("Ellis Chesbro", "Ellis Chesbrough"),
        ("Ellis Chezbro", "Ellis Chesbrough"),
        ("Ellis\nChasbro", "Ellis Chesbrough"),
        ("Chasbro", "Chesbrough"),
        ("Chesbro", "Chesbrough"),
        ("Chezbro", "Chesbrough"),
        ("HEGZ Bro", "Chesbrough"),
        ("great Chicago fire", "Great Chicago Fire"),
        ("Crewman dynamited", "Crewmen dynamited"),
        ("Deep Tunnel and reservoir plan", "Deep Tunnel and Reservoir Plan"),
        ("gleaming riverwalk million", "gleaming Riverwalk millions"),
        ("gleaming riverwalk\nmillion", "gleaming Riverwalk millions"),
        ("the U.S., Army Corps", "the U.S. Army Corps"),
        ("Witch of Chicago's", "Which of Chicago's"),
        ("civil engineering monument of the\nmillennium", "Civil Engineering Monument of the Millennium"),
        ("four -story brick -briggs house hotel", "four-story brick Briggs House hotel"),
        ("four -story brick\n-briggs house hotel", "four-story brick Briggs House hotel"),
        ("four -story", "four-story"),
        ("half -block", "half-block"),
        ("four - and five -story", "four- and five-story"),
        ("jack screws", "jackscrews"),
        ("jack\nscrews", "jackscrews"),
        ("tree -mont house hotel", "Tremont House hotel"),
        ("tree -mont", "Tremont"),
        ("two -mile", "two-mile"),
        ("Chicago sanitary and ship canal", "Chicago Sanitary and Ship Canal"),
        ("Des Plains", "Des Plaines"),
        ("pre -dawn", "predawn"),
        ("Kedsie Avenue", "Kedzie Avenue"),
        ("civil engineering monument of the millennium", "Civil Engineering Monument of the Millennium"),
        ("million stroll", "millions stroll"),
        ("outside the loop", "outside the Loop"),
        ("Chicago's two feet amazes", "Chicago's two feats amazes"),
        ("Chicago's two\nfeet amazes", "Chicago's two feats amazes"),
        ("brand -new", "brand-new"),
        ("deep tunnel", "Deep Tunnel"),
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


def build_lf06_thumbnails():
    # Variant A: Dramatic 1860 jackscrew lift & reversed river artwork
    lines_a = [
        ("LIFTED A", (255, 252, 242)),
        ("WHOLE CITY", (255, 206, 46)),
        ("10 FEET", (255, 252, 242)),
    ]
    bt.build_thumb(EP / "thumb_a_base.jpg", EP / "thumbnail_a_map.jpg", lines_a, badge="CHICAGO · 1856–1900")

    # Variant B: Authentic 1860 Edward Mendel Lake Street raising lithograph blended dark left
    src = Image.open(EP / "archive" / "arc_06_lake_street_raising.jpg").convert("RGB")
    w, h = src.size
    scale = 720.0 / float(h)
    nw = int(round(w * scale))
    resized = src.resize((nw, 720), Image.Resampling.LANCZOS)
    resized = ImageEnhance.Contrast(resized).enhance(1.18)
    canvas = Image.new("RGB", (1280, 720), (16, 18, 22))
    paste_x = max(0, 1280 - nw + 200)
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
                int(16 * (1 - t) + r * t),
                int(18 * (1 - t) + g * t),
                int(22 * (1 - t) + b * t),
            )
    b_base = EP / "thumb_b_archive_base.jpg"
    canvas.save(b_base, quality=95)
    lines_b = [
        ("REVERSED", (255, 206, 46)),
        ("AN ENTIRE", (255, 252, 242)),
        ("RIVER", (255, 252, 242)),
    ]
    bt.build_thumb(b_base, EP / "thumbnail_b_archive.jpg", lines_b, badge="1900 · CHICAGO")


def main():
    build_lf06_thumbnails()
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
    chapters.append({"start": 0.0, "title": "Cold Open: 1854 Cholera & Two Impossible Stunts"})
    foley_cues.append({"t": 0.5, "type": "bell", "gain": 0.42})
    silence_dips.append((round(b1["speech_end"] - 4.5, 2), round(b1["speech_end"] - 3.0, 2)))

    scenes += split_segment(0.0, b1["block_end"], [
        {
            "id": "s01_cold_open_swamp_map", "type": "map", "image": "maps/map_01_chicago_swamp_1855.jpg",
            "weight": 1.35, "z0": 1.04, "z1": 1.18, "px0": -0.04, "px1": 0.05, "first_cut": 2.3,
            "overlays": [{"type": "stat", "big": "5% DEAD", "label": "1854 CHOLERA OUTBREAK · CHICAGO SWAMP", "pos": "top_left", "start": 0.5, "end": 5.5}],
        },
        {
            "id": "s02_cold_open_lake_street", "type": "archive", "image": "archive/arc_06_lake_street_raising.jpg",
            "frame_style": "fullbleed",
            "weight": 1.25, "z0": 1.02, "z1": 1.14,
            "overlays": [{"type": "rodape", "title": "Whole Downtown Blocks Jacked Up 10 Feet", "subtitle": "Hotels, stone storefronts, and shoppers stayed open throughout the lift", "start": 0.6}],
        },
        {
            "id": "s03_cold_open_canal_locks", "type": "archive", "image": "archive/arc_12_canal_lock2_1895.jpg",
            "frame_style": "photo",
            "weight": 1.25, "z0": 1.00, "z1": 1.12,
            "overlays": [{"type": "destaque", "lines": ["\"A 28-mile trench that forced\"", "\"an entire river to flow backwards.\""], "attribution": "Chicago Sanitary and Ship Canal — Opened January 2, 1900", "pos": "bottom", "start": 0.7}],
        },
    ], archive_by_path)

    # ---- BLOCK 02: PROMISE MAP ----
    b3 = bmap["03_cap1_mud_and_cholera"]
    foley_cues.append({"t": round(b2["speech_start"] + 0.5, 2), "type": "parchment", "gain": 0.52})
    scenes += split_segment(b1["block_end"], b3["chapter_card_start"], [
        {
            "id": "s04_promise_early_chicago", "type": "archive", "image": "archive/arc_01_chicago_1820.jpg",
            "frame_style": "fullbleed",
            "weight": 1.20, "z0": 1.02, "z1": 1.14,
            "overlays": [{"type": "stat", "big": "6,000 JACKS", "label": "600 MEN TURNING IN UNISON BY WHISTLE", "pos": "top_left", "start": 0.5}],
        },
        {
            "id": "s05_promise_reversal_map", "type": "map", "image": "maps/map_03_river_reversal_1900.jpg",
            "weight": 1.25, "z0": 1.00, "z1": 1.14, "px0": -0.03, "px1": 0.04,
            "overlays": [{"type": "rodape", "title": "Heartland Mapped", "subtitle": "How Victorian Engineers Reshaped Chicago and the Great Lakes Forever", "start": 0.6}],
        },
    ], archive_by_path)

    # ---- CHAPTER 1: A CITY BUILT ON MUD (1850s) ----
    b4 = bmap["04_cap2_raising_chicago"]
    chapters.append({"start": round(b3["chapter_card_start"], 2), "title": "1. A City Built on Mud & Ellis Chesbrough's Plan (1850s)"})
    foley_cues.append({"t": round(b3["chapter_card_start"] + 0.15, 2), "type": "parchment", "gain": 0.58})

    scenes.append({
        "id": "s06_ch1_card", "type": "chapter_card",
        "duration": round(b3["chapter_card_end"] - b3["chapter_card_start"], 3),
        "card": b3["chapter_card"], "soft_fade": True,
    })
    scenes += split_segment(b3["chapter_card_end"], b4["chapter_card_start"], [
        {
            "id": "s07_ch1_chicago_1833", "type": "archive", "image": "archive/arc_02_chicago_1833.jpg",
            "frame_style": "fullbleed",
            "weight": 1.25, "z0": 1.02, "z1": 1.14,
            "overlays": [{"type": "rodape", "title": "Knee-Deep Rivers of Black Mud", "subtitle": "Residents nailed joke signs reading 'No Bottom Here' by intersections", "start": 0.6}],
        },
        {
            "id": "s08_ch1_dearborn_1853", "type": "archive", "image": "archive/arc_03_dearborn_lake_1853.jpg",
            "frame_style": "photo",
            "weight": 1.25, "z0": 1.00, "z1": 1.10,
            "overlays": [{"type": "rodape", "title": "1854: 5% of Chicago Lost to Cholera", "subtitle": "Flat marsh barely sat above Lake Michigan — zero slope for sewers", "start": 0.6}],
        },
        {
            "id": "s09_ch1_jackscrew_diagram", "type": "map", "image": "maps/map_02_jackscrew_lift_cutaway.jpg",
            "weight": 1.45, "z0": 1.00, "z1": 1.14, "px0": -0.04, "px1": 0.04,
            "overlays": [{"type": "rodape", "title": "Ellis Chesbrough's Radical Verdict (1855)", "subtitle": "Lay brick sewers on top of streets, bury them, and lift the entire city", "start": 0.6}],
        },
        {
            "id": "s10_ch1_river_carbutt", "type": "archive", "image": "archive/arc_10_chicago_river_carbutt.jpg",
            "frame_style": "photo",
            "weight": 1.25, "z0": 1.00, "z1": 1.12,
            "overlays": [{"type": "rodape", "title": "Rebuilding Elevation Across Downtown", "subtitle": "Streets rose 4 to 14 feet above the original muddy prairie floor", "start": 0.6}],
        },
    ], archive_by_path)

    # ---- CHAPTER 2: JACKING UP DOWNTOWN (1857-1861) ----
    b5 = bmap["05_cap3_reversing_the_river"]
    chapters.append({"start": round(b4["chapter_card_start"], 2), "title": "2. Jacking Up Downtown: 6,000 Jackscrews & Open Hotels (1857–1861)"})
    foley_cues.append({"t": round(b4["chapter_card_start"] + 0.15, 2), "type": "parchment", "gain": 0.60})
    foley_cues.append({"t": round(b4["speech_start"] + 38.0, 2), "type": "whoosh", "gain": 0.45})

    scenes.append({
        "id": "s11_ch2_card", "type": "chapter_card",
        "duration": round(b4["chapter_card_end"] - b4["chapter_card_start"], 3),
        "card": b4["chapter_card"], "soft_fade": True,
    })
    scenes += split_segment(b4["chapter_card_end"], b5["chapter_card_start"], [
        {
            "id": "s12_ch2_briggs_house", "type": "archive", "image": "archive/arc_04_briggs_house_lift.jpg",
            "frame_style": "fullbleed",
            "weight": 1.30, "z0": 1.02, "z1": 1.14,
            "overlays": [{"type": "rodape", "title": "1857 · The Four-Story Briggs House Hotel", "subtitle": "Contractor James Brown lifted it without cracking a single pane of glass", "start": 0.6}],
        },
        {
            "id": "s13_ch2_robbins_pullman_pair", "type": "composite_pair",
            "image": "archive/arc_05_robbins_building_lift.jpg", "image_b": "archive/arc_08_pullman_palace_1892.jpg",
            "label_a": "Robbins Iron Building Lift", "label_b": "George Pullman's Later Empire",
            "weight": 1.35, "z0": 1.00, "z1": 1.08,
            "overlays": [{"type": "rodape", "title": "1860 · George Pullman & Lake Street", "subtitle": "Before his famous railcars, Pullman helped raise whole stone blocks", "start": 0.6}],
        },
        {
            "id": "s14_ch2_jackscrew_callback", "type": "map", "image": "maps/map_02_jackscrew_lift_cutaway.jpg",
            "intentional_callback": True,
            "weight": 1.20, "z0": 1.06, "z1": 1.18, "px0": 0.02, "px1": -0.02,
            "overlays": [{"type": "rodape", "title": "One Quarter-Turn on Every Whistle", "subtitle": "Shoppers and hotel dinner guests barely felt the floor rising", "start": 0.6}],
        },
        {
            "id": "s15_ch2_scale_graphic", "type": "graphic", "graphic_type": "scale_compare",
            "weight": 1.15,
            "headline": "TWO FAMOUS CHICAGO LIFTS (1860–1861)",
            "left": {"title": "LAKE STREET HALF-BLOCK", "value": "6,000", "subtitle": "Iron jackscrews · 600 men · 4 ft 8 in"},
            "right": {"title": "TREMONT HOUSE HOTEL", "value": "5,000", "subtitle": "Iron jackscrews · 500 men · 6 ft"},
        },
    ], archive_by_path)

    # ---- CHAPTER 3: REVERSING THE RIVER (1900) ----
    b6 = bmap["06_cap4_legacy_today"]
    chapters.append({"start": round(b5["chapter_card_start"], 2), "title": "3. Reversing the Chicago River & Missouri v. Illinois (1900)"})
    foley_cues.append({"t": round(b5["chapter_card_start"] + 0.15, 2), "type": "parchment", "gain": 0.60})
    foley_cues.append({"t": round(b5["speech_start"] + 54.0, 2), "type": "bell", "gain": 0.48})
    silence_dips.append((round(b5["speech_end"] - 5.0, 2), round(b5["speech_end"] - 3.5, 2)))

    scenes.append({
        "id": "s16_ch3_card", "type": "chapter_card",
        "duration": round(b5["chapter_card_end"] - b5["chapter_card_start"], 3),
        "card": b5["chapter_card"], "soft_fade": True,
    })
    scenes += split_segment(b5["chapter_card_end"], b6["chapter_card_start"], [
        {
            "id": "s17_ch3_polluted_river_1893", "type": "archive", "image": "archive/arc_11_chicago_river_1893.jpg",
            "frame_style": "photo",
            "weight": 1.20, "z0": 1.00, "z1": 1.12,
            "overlays": [{"type": "rodape", "title": "The Lethal Drinking-Water Boomerang", "subtitle": "New sewers dumped straight into Lake Michigan — fueling typhoid", "start": 0.6}],
        },
        {
            "id": "s18_ch3_canal_excavation_pair", "type": "composite_pair",
            "image": "archive/arc_13_canal_lock2_fill_1895.jpg", "image_b": "archive/arc_14_canal_lock5_1895.jpg",
            "label_a": "Canal Excavation (Aug 1895)", "label_b": "Masonry Lock 5 (Oct 1895)",
            "weight": 1.35, "z0": 1.00, "z1": 1.08,
            "overlays": [{"type": "rodape", "title": "1892 to 1900 · Blasting 28 Miles of Rock", "subtitle": "Cutting across the continental divide to the Des Plaines & Mississippi", "start": 0.6}],
        },
        {
            "id": "s19_ch3_supreme_court_map", "type": "map", "image": "maps/map_04_missouri_v_illinois.jpg",
            "weight": 1.35, "z0": 1.00, "z1": 1.14, "px0": -0.04, "px1": 0.04,
            "overlays": [{"type": "rodape", "title": "Dawn Race Against St. Louis (Jan 2, 1900)", "subtitle": "Chicago dynamited the Kedzie dam before Missouri filed its injunction", "start": 0.6}],
        },
        {
            "id": "s20_ch3_lockport_works", "type": "archive", "image": "archive/arc_15_lockport_controlling_works.jpg",
            "frame_style": "photo",
            "weight": 1.25, "z0": 1.00, "z1": 1.10,
            "overlays": [{"type": "rodape", "title": "Missouri v. Illinois (1906)", "subtitle": "The U.S. Supreme Court allowed the reversed flow to stand", "start": 0.6}],
        },
    ], archive_by_path)

    # ---- CHAPTER 4: CHICAGO'S ENGINEERING LEGACY TODAY ----
    chapters.append({"start": round(b6["chapter_card_start"], 2), "title": "4. Deep Tunnel, Electric Carp Barriers & Sunken Doors Today"})
    foley_cues.append({"t": round(b6["chapter_card_start"] + 0.15, 2), "type": "parchment", "gain": 0.55})
    end_screen_start = round(total_dur - 19.5, 3)

    scenes.append({
        "id": "s21_ch4_card", "type": "chapter_card",
        "duration": round(b6["chapter_card_end"] - b6["chapter_card_start"], 3),
        "card": b6["chapter_card"], "soft_fade": True,
    })
    scenes += split_segment(b6["chapter_card_end"], end_screen_start, [
        {
            "id": "s22_ch4_1871_fire_tremont", "type": "archive", "image": "archive/arc_09_tremont_1871_fire.jpg",
            "frame_style": "photo",
            "weight": 1.15, "z0": 1.00, "z1": 1.12,
            "overlays": [{"type": "rodape", "title": "Even the 1871 Fire Couldn't Undo the Lift", "subtitle": "Raised brick streets and underground sewer vaults survived intact", "start": 0.6}],
        },
        {
            "id": "s23_ch4_mccook_canal_pair", "type": "composite_pair",
            "image": "today/today_05_mccook_reservoir.jpg", "image_b": "today/today_03_sanitary_canal_today.jpg",
            "label_a": "McCook Reservoir (Deep Tunnel)", "label_b": "Sanitary & Ship Canal Today",
            "weight": 1.30, "z0": 1.00, "z1": 1.08,
            "overlays": [{"type": "rodape", "title": "Deep Tunnel & Monument of the Millennium", "subtitle": "100+ miles of underground caverns keep storm runoff out of the lake", "start": 0.6}],
        },
        {
            "id": "s24_ch4_riverwalk_then_now", "type": "then_now",
            "image": "today/today_01_riverwalk_wide.jpg", "image_b": "today/today_02_riverwalk_night.jpg",
            "frame_style_a": "fullbleed", "frame_style_b": "fullbleed",
            "weight": 1.35, "z0": 1.02, "z1": 1.14,
            "overlays": [{"type": "rodape", "title": "TODAY · The Gleaming Chicago Riverwalk", "subtitle": "From open industrial trench to a landmark strolled by millions", "start": 0.6}],
        },
        {
            "id": "s25_ch4_electric_barrier_map", "type": "map", "image": "maps/map_05_electric_barrier_today.jpg",
            "weight": 1.25, "z0": 1.00, "z1": 1.12,
            "overlays": [{"type": "rodape", "title": "An Unintended Ecological Doorway", "subtitle": "Underwater electric barriers near Romeoville block invasive carp", "start": 0.6}],
        },
        {
            "id": "s26_ch4_silver_carp_canal", "type": "composite_pair",
            "image": "archive/arc_16_jumping_silver_carp.jpg", "image_b": "today/today_04_canal_willow_springs.jpg",
            "label_a": "Invasive Silver Carp (USGS)", "label_b": "Willow Springs Rock-Cut Canal",
            "weight": 1.25, "z0": 1.00, "z1": 1.08,
            "overlays": [{"type": "rodape", "title": "Defending Lake Michigan Every Hour", "subtitle": "U.S. Army Corps of Engineers guards the link between two watersheds", "start": 0.6}],
        },
        {
            "id": "s27_ch4_sunken_doors_map", "type": "map", "image": "maps/map_06_engineering_scars_today.jpg",
            "weight": 1.25, "z0": 1.00, "z1": 1.12,
            "overlays": [{"type": "rodape", "title": "Sunken Front Doors Still Visible Today", "subtitle": "Quiet clues of the decade Chicago picked itself up off the mud", "start": 0.6}],
        },
        {
            "id": "s28_ch4_canal_aerial_today", "type": "today", "image": "today/today_06_industrial_canal_aerial.jpg",
            "frame_style": "fullbleed",
            "weight": 1.15, "z0": 1.02, "z1": 1.14,
            "overlays": [{"type": "rodape", "title": "TODAY · Two Watersheds Permanently Linked", "subtitle": "Which feat amazes you more — lifting downtown or reversing the river?", "start": 0.6}],
        },
    ], archive_by_path)

    scenes.append({
        "id": "s29_end_screen", "type": "end_screen",
        "duration": round(total_dur - end_screen_start, 3),
        "headline": "HEARTLAND MAPPED",
        "subline": "Which amazes you more: jacking up downtown Chicago or reversing its river? Comment below!",
        "left_label": "WATCH NEXT: SS EASTLAND (1915)",
        "right_label": "PLAYLIST: HEARTLAND DISASTERS",
    })

    spec = {
        "episode": "lf05_chicago_lifted_reversed",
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
HEARTLAND MAPPED — LONGO #06 (TERCA-FEIRA 29/12/2026)
HOW CHICAGO LIFTED AN ENTIRE CITY & REVERSED A RIVER
================================================================================

DATA E HORARIO OFICIAIS (GRADE FIXA):
Terca-feira, 29/12/2026 — 09:00 (Horario de Roraima — YouTube + Facebook simultaneos!)

PASTA NO GOOGLE DRIVE:
[PENDENTE UPLOAD]

ARQUIVOS DESTE KIT:
- video.mp4 (1920x1080 | 24 FPS | {fmt_mmss(total_dur)} | -14 LUFS | Fish Audio Ethan)
- legendas.srt (Ingles revisado — subir em Subtitles -> English (United States) no YT e no FB!)
- thumbnail_a_map.jpg (1280x720 — Variante A ilustracao "LIFTED A WHOLE CITY 10 FEET")
- thumbnail_b_archive.jpg (1280x720 — Variante B gravura historica 1860 "REVERSED AN ENTIRE RIVER")
- fontes_imagens.txt & fontes_musica.txt

--------------------------------------------------------------------------------
1. YOUTUBE — TITULO (COPIAR E COLAR — 52 caracteres)
--------------------------------------------------------------------------------
How Chicago Lifted an Entire City & Reversed a River

(Alternativa A/B: Why Chicago Jacked Up Downtown 10 Feet—and Made Its River Flow Backwards)

--------------------------------------------------------------------------------
2. YOUTUBE — DESCRICAO (COPIAR E COLAR)
--------------------------------------------------------------------------------
In 1854, deadly cholera wiped out 5% of Chicago's entire population in a single summer—forcing Victorian engineers to pull off two stunts so outrageous that no American city has ever dared repeat them.

First, led by engineer Ellis Chesbrough and a young contractor named George Pullman, crews wedged 6,000 iron jackscrews beneath whole downtown city blocks—hotels, stone storefronts, and diners inside—and physically jacked Chicago up to 10 feet out of the mud without closing businesses for a single day. Then, when new sewers still poisoned Lake Michigan, Chicago blasted a 28-mile rock canal and secretly dynamited the final dam at dawn on January 2, 1900—reversing the Chicago River before St. Louis could stop them in the U.S. Supreme Court.

CHAPTERS:
{chr(10).join(ch_lines)}

HISTORICAL SOURCES & ARCHIVES:
{chr(10).join(src_lines)}

IMAGE CREDITS (CREATIVE COMMONS & PUBLIC DOMAIN):
All historical engravings, National Archives canal photographs, and modern Chicago photography are Public Domain (National Archives, USGS, Newberry Library) or Creative Commons licensed:
{chr(10).join(cc_credits)}

Which of Chicago's two engineering stunts amazes you more: jacking up entire downtown blocks or reversing an entire river? Tell us which Midwest city you're watching from down in the comments!

#ChicagoHistory #ChicagoRiver #MidwestHistory #EngineeringHistory #GreatLakes #IllinoisHistory #AmericanHistory #ForgottenHistory #HeartlandMapped

--------------------------------------------------------------------------------
3. FACEBOOK NATIVO 16:9 — TITULO E LEGENDA (PUBLICAR JUNTO TER 29/12 09:00 RR!)
--------------------------------------------------------------------------------
TITULO FACEBOOK:
How Chicago Physically Jacked Up Downtown 10 Feet — & Forced Its River Backwards

LEGENDA FACEBOOK:
In 1854, cholera wiped out 5% of Chicago in a single summer. Their solution? Two engineering stunts no American city has ever dared repeat. 🏗️🗺️

1) In 1860, 600 men with 6,000 iron jackscrews lifted an entire downtown half-block on Lake Street—stone storefronts, shoppers, and all—on the blow of a whistle without closing a single store.
2) On January 2, 1900, in freezing predawn darkness, Chicago crews dynamited a dam on a 28-mile canal and forced the Chicago River to flow BACKWARDS—beating St. Louis's Supreme Court injunction by hours.

Even today, sunken front doors, the Deep Tunnel caverns, and underwater electric carp barriers near Romeoville all trace back to those two Victorian gambles. Watch the full documentary right here and tell us which feat blows your mind more! 👇

#ChicagoHistory #ChicagoRiver #MidwestHistory #Engineering #GreatLakes #Illinois #USHistory #HeartlandMapped

--------------------------------------------------------------------------------
4. COMENTARIO PREPARADO / FIXADO (YT + FB — 5 MIN APOS PUBLICAR)
--------------------------------------------------------------------------------
Be honest: which stunt sounds crazier—600 men jacking up an entire downtown block while hotels stayed open, or secretly reversing a whole river before St. Louis could sue? Drop your city below! 👇🏗️

--------------------------------------------------------------------------------
5. TAGS DO YOUTUBE STUDIO
--------------------------------------------------------------------------------
raising of chicago, reversing the chicago river, chicago sanitary and ship canal, ellis chesbrough, george pullman chicago lift, tremont house lift 1861, missouri v illinois 1906, chicago 1854 cholera, chicago deep tunnel tarp, asian carp electric barrier, chicago riverwalk history, chicago history documentary, midwest engineering history, heartland mapped, illinois history

--------------------------------------------------------------------------------
6. CHECKLIST YOUTUBE STUDIO & FACEBOOK (TER 29/12 · 09:00 RR)
--------------------------------------------------------------------------------
- Publico: "Nao, nao e conteudo para criancas" (Not made for kids).
- Legendas: subir `legendas.srt` em English (United States) no YouTube E no Facebook!
- Miniaturas YT (Test & Compare): subir `thumbnail_a_map.jpg` vs `thumbnail_b_archive.jpg`! (No Facebook usar `thumbnail_a_map.jpg`.)
- Playlist YT: adicionar na playlist "Heartland Disasters" (e/ou criar playlist "Heartland Engineering").
- Tela final YT (ultimos 20s): Card esquerdo -> Longo #05 SS Eastland (1915) | Card direito -> Playlist "Heartland Disasters".
- Mid-rolls manuais (se monetizado):
{chr(10).join(midroll_lines)}
"""
    (EP / "youtube.txt").write_text(yt_txt, encoding="utf-8")

    t_arch = sum(s["duration"] for s in scenes if s["type"] in ("archive", "today", "then_now", "composite_pair")) + sum(s["duration"] * 0.45 for s in scenes if s["type"] == "oldmap_to_map")
    t_map = sum(s["duration"] for s in scenes if s["type"] == "map") + sum(s["duration"] * 0.55 for s in scenes if s["type"] == "oldmap_to_map")
    t_content = sum(s["duration"] for s in scenes if s["type"] != "end_screen")
    print(f"Built Longo 6 (Chicago) spec: {len(scenes)} scenes, total={sum(s['duration'] for s in scenes):.2f}s (audio={total_dur:.2f}s)")
    print(f"Visual Mix preview: archive+today={100*t_arch/t_content:.1f}%, house_map={100*t_map/t_content:.1f}%")
    print(f"Chapters ({len(chapters)}):")
    for cl in ch_lines:
        print(" ", cl)


if __name__ == "__main__":
    main()
