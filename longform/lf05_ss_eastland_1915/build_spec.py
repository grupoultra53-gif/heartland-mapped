"""
Builds `longform_spec.json`, polishes `legendas.srt`, renders 2 Test & Compare thumbnails,
and exports `youtube.txt` + `facebook.txt` for Longform 05 (URGENT Tue 22/12):
"The 1915 SS Eastland Disaster: More Passengers Died Than on the Titanic"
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

    # Fix Whisper glitch on cues 72-74 ("Across the street, the Second Regiment Armory became a makeshift morgue...")
    txt = re.sub(
        r"72\r?\n00:05:08,760 --> 00:05:10,900\r?\nAcross the street, the second regiment\r?\n\r?\n73\r?\n00:05:10,940 --> 00:05:16,940\r?\narmory\r?\n\r?\n74\r?\n00:05:17,660 --> 00:05:19,740\r?\nbecame a more passengers\r?\nlost than on the Titanic,",
        "72\n00:05:08,760 --> 00:05:12,400\nAcross the street, the Second Regiment\nArmory became a makeshift morgue\n\n73\n00:05:12,450 --> 00:05:16,900\nstretching row after row with 844 bodies—\n\n74\n00:05:16,950 --> 00:05:19,740\nmore passengers lost\nthan on the Titanic,",
        txt,
    )

    fixes = [
        ("At 728 in the morning", "At 7:28 in the morning"),
        ("By 710 AM", "By 7:10 AM"),
        ("Around 7.23 AM", "Around 7:23 AM"),
        ("at 7.28 AM", "at 7:28 AM"),
        ("five deck vessels", "five-deck vessel"),
        ("top heavy", "top-heavy"),
        ("Lucile Streets", "LaSalle Streets"),
        ("Lucile streets", "LaSalle Streets"),
        ("265 -foot", "265-foot"),
        ("speed queen", "Speed Queen"),
        ("Luft -Fallett Siemens Act", "La Follette Seamen's Act"),
        ("Wathorn Works", "Hawthorne Works"),
        ("working -class", "working-class"),
        ("shoulder -to -shoulder", "shoulder-to-shoulder"),
        ("rain -damp", "rain-damp"),
        ("rain\n-damp", "rain-damp"),
        ("Piano, ice boxes", "Pianos, iceboxes"),
        ("70 %", "70%"),
        ("Harry Pederson", "Harry Pedersen"),
        ("court -ordered", "court-ordered"),
        ("USS Wilmet", "USS Wilmette"),
        ("world wars", "World Wars"),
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


def build_lf05_thumbnails():
    # Variant A: Dramatic capsizing SS Eastland artwork + shocking dock hook
    lines_a = [
        ("844 DEAD", (255, 206, 46)),
        ("20 FT", (255, 252, 242)),
        ("FROM SHORE", (255, 252, 242)),
    ]
    bt.build_thumb(EP / "thumb_a_base.jpg", EP / "thumbnail_a_map.jpg", lines_a, badge="1915 · CHICAGO")

    # Variant B: Real iconic 1915 archival photograph from fire tug blended dark left
    src = Image.open(EP / "archive" / "arc_03_eastland_fire_tug.jpg").convert("RGB")
    w, h = src.size
    scale = 720.0 / float(h)
    nw = int(round(w * scale))
    resized = src.resize((nw, 720), Image.Resampling.LANCZOS)
    resized = ImageEnhance.Contrast(resized).enhance(1.24)
    canvas = Image.new("RGB", (1280, 720), (14, 18, 24))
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
                int(14 * (1 - t) + r * t),
                int(18 * (1 - t) + g * t),
                int(24 * (1 - t) + b * t),
            )
    b_base = EP / "thumb_b_archive_base.jpg"
    canvas.save(b_base, quality=95)
    lines_b = [
        ("CHICAGO'S", (255, 252, 242)),
        ("FORGOTTEN", (255, 206, 46)),
        ("TITANIC", (255, 252, 242)),
    ]
    bt.build_thumb(b_base, EP / "thumbnail_b_archive.jpg", lines_b, badge="JULY 24, 1915")


def main():
    build_lf05_thumbnails()
    if not (EP / "audio_timings.json").exists():
        print("Thumbnails built! Waiting for Ethan audio + --audio-only.")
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
    chapters.append({"start": 0.0, "title": "Cold Open: 844 Dead 20 Feet From Shore (July 24, 1915)"})
    foley_cues.append({"t": 0.6, "type": "bell", "gain": 0.44})
    silence_dips.append((round(b1["speech_end"] - 4.5, 2), round(b1["speech_end"] - 3.0, 2)))

    scenes += split_segment(0.0, b1["block_end"], [
        {
            "id": "s01_cold_open_river_map", "type": "map", "image": "maps/map_01_chicago_river_1915.jpg",
            "weight": 1.35, "z0": 1.04, "z1": 1.18, "px0": -0.04, "px1": 0.05, "first_cut": 2.3,
            "overlays": [{"type": "stat", "big": "844 DEAD", "label": "20 FEET FROM THE CHICAGO DOCK · JULY 24, 1915", "pos": "top_left", "start": 0.5, "end": 5.5}],
        },
        {
            "id": "s02_cold_open_titanic", "type": "archive", "image": "archive/arc_12_titanic_1912.jpg",
            "frame_style": "fullbleed",
            "weight": 1.15, "z0": 1.02, "z1": 1.14, "px0": 0.02, "px1": -0.02,
            "overlays": [{"type": "rodape", "title": "More Passengers Died Than on the Titanic", "subtitle": "841 passengers lost on the Eastland vs. 832 on the Titanic", "start": 0.6}],
        },
        {
            "id": "s03_cold_open_fire_tug", "type": "archive", "image": "archive/arc_03_eastland_fire_tug.jpg",
            "frame_style": "fullbleed",
            "weight": 1.35, "z0": 1.02, "z1": 1.15,
            "overlays": [{"type": "destaque", "lines": ["\"22 entire families wiped out\"", "\"without ever leaving the wharf.\""], "attribution": "SS Eastland — Chicago River, July 24, 1915", "pos": "bottom", "start": 0.7}],
        },
    ], archive_by_path)

    # ---- BLOCK 02: PROMISE MAP ----
    b3 = bmap["03_cap1_floating_trap"]
    foley_cues.append({"t": round(b2["speech_start"] + 0.5, 2), "type": "parchment", "gain": 0.52})
    scenes += split_segment(b1["block_end"], b3["chapter_card_start"], [
        {
            "id": "s04_promise_satterfield", "type": "archive", "image": "archive/arc_02_eastland_satterfield_capsize.jpg",
            "frame_style": "photo",
            "weight": 1.25, "z0": 1.00, "z1": 1.12,
            "overlays": [{"type": "stat", "big": "2,572 ABOARD", "label": "DEADLIEST SHIPWRECK ON THE GREAT LAKES", "pos": "top_left", "start": 0.5}],
        },
        {
            "id": "s05_promise_excursion_map", "type": "map", "image": "maps/map_03_excursion_route_1915.jpg",
            "weight": 1.20, "z0": 1.02, "z1": 1.16, "px0": -0.03, "px1": 0.04,
            "overlays": [{"type": "rodape", "title": "Heartland Mapped", "subtitle": "How Post-Titanic Lifeboat Laws Helped Tip a Chicago Steamer", "start": 0.6}],
        },
    ], archive_by_path)

    # ---- CHAPTER 1: A TOP-HEAVY TRAP (1903–1915) ----
    b4 = bmap["04_cap2_fifteen_minutes"]
    chapters.append({"start": round(b3["chapter_card_start"], 2), "title": "1. A Top-Heavy Trap & Post-Titanic Lifeboats (1903–1915)"})
    foley_cues.append({"t": round(b3["chapter_card_start"] + 0.15, 2), "type": "parchment", "gain": 0.58})

    scenes.append({
        "id": "s06_ch1_card", "type": "chapter_card",
        "duration": round(b3["chapter_card_end"] - b3["chapter_card_start"], 3),
        "card": b3["chapter_card"], "soft_fade": True,
    })
    scenes += split_segment(b3["chapter_card_end"], b4["chapter_card_start"], [
        {
            "id": "s07_ch1_eastland_1911", "type": "archive", "image": "archive/arc_01_eastland_1911_upright.jpg",
            "frame_style": "fullbleed",
            "weight": 1.20, "z0": 1.02, "z1": 1.14,
            "overlays": [{"type": "rodape", "title": "SS Eastland — Launched 1903", "subtitle": "265-foot 'Speed Queen' built with an unusually narrow, shallow hull", "start": 0.6}],
        },
        {
            "id": "s08_ch1_profile_bridge_pair", "type": "composite_pair",
            "image": "archive/arc_10_eastland_nara_upright.jpg", "image_b": "archive/arc_18_eastland_state_bridge_1908.jpg",
            "label_a": "Tall, Narrow 5-Deck Hull", "label_b": "Chicago River Postcard, 1908",
            "weight": 1.35, "z0": 1.00, "z1": 1.08,
            "overlays": [{"type": "rodape", "title": "Repeated Near-Capsizes (1904 & 1906)", "subtitle": "Whenever passengers shifted rails, she tilted like a top-heavy canoe", "start": 0.6}],
        },
        {
            "id": "s09_ch1_stability_diagram", "type": "map", "image": "maps/map_02_stability_cross_section.jpg",
            "weight": 1.35, "z0": 1.00, "z1": 1.14, "px0": -0.04, "px1": 0.05,
            "overlays": [{"type": "rodape", "title": "Fatally Top-Heavy by Design", "subtitle": "Extra deck weight raised the Eastland's center of gravity dangerously high", "start": 0.6}],
        },
        {
            "id": "s10_ch1_titanic_senate_pair", "type": "composite_pair",
            "image": "archive/arc_13_titanic_nyt_1912.jpg", "image_b": "archive/arc_19_titanic_senate_inquiry.jpg",
            "label_a": "April 1912: RMS Titanic", "label_b": "U.S. Senate Safety Inquiry",
            "weight": 1.35, "z0": 1.00, "z1": 1.08,
            "overlays": [{"type": "rodape", "title": "La Follette Seamen's Act of 1915", "subtitle": "Mandated heavy wooden lifeboats & rafts on top decks after Titanic", "start": 0.6}],
        },
        {
            "id": "s11_ch1_tribune_1913_letter", "type": "archive", "image": "archive/arc_11_tribune_1913_warning.jpg",
            "frame_style": "photo",
            "weight": 1.30, "z0": 1.00, "z1": 1.12,
            "overlays": [{"type": "rodape", "title": "Warnings Ignored Before July 1915", "subtitle": "Inspectors actually raised legal capacity to 2,500 passengers", "start": 0.6}],
        },
    ], archive_by_path)

    # ---- CHAPTER 2: 7:28 AM AT THE DOCK ----
    b5 = bmap["05_cap3_aftermath_injustice"]
    chapters.append({"start": round(b4["chapter_card_start"], 2), "title": "2. July 24, 1915: Fifteen Minutes on the Chicago River"})
    foley_cues.append({"t": round(b4["chapter_card_start"] + 0.15, 2), "type": "parchment", "gain": 0.60})
    foley_cues.append({"t": round(b4["speech_start"] + 62.0, 2), "type": "whoosh", "gain": 0.48})
    silence_dips.append((round(b4["speech_end"] - 5.2, 2), round(b4["speech_end"] - 3.6, 2)))

    scenes.append({
        "id": "s12_ch2_card", "type": "chapter_card",
        "duration": round(b4["chapter_card_end"] - b4["chapter_card_start"], 3),
        "card": b4["chapter_card"], "soft_fade": True,
    })
    scenes += split_segment(b4["chapter_card_end"], b5["chapter_card_start"], [
        {
            "id": "s13_ch2_hawthorne_works", "type": "archive", "image": "archive/arc_14_hawthorne_works_1925.jpg",
            "frame_style": "photo",
            "weight": 1.30, "z0": 1.00, "z1": 1.12,
            "overlays": [{"type": "rodape", "title": "Western Electric Hawthorne Works", "subtitle": "7,000 immigrant factory workers & children bound for Michigan City", "start": 0.6}],
        },
        {
            "id": "s14_ch2_river_map_callback", "type": "map", "image": "maps/map_01_chicago_river_1915.jpg",
            "intentional_callback": True,
            "weight": 1.15, "z0": 1.06, "z1": 1.22, "px0": 0.00, "py0": 0.04, "px1": 0.04, "py1": 0.06,
            "overlays": [
                {"type": "highlight_ring", "cx": 0.54, "cy": 0.60, "radius": 0.12, "color": "red", "start": 1.0, "end": 5.8},
                {"type": "stat", "big": "7:10 AM", "label": "2,500+ CROWDED ONTO RAIN-DAMP UPPER DECKS", "pos": "top_left", "start": 0.6},
            ],
        },
        {
            "id": "s15_ch2_fifteen_min_timeline", "type": "map", "image": "maps/map_04_fifteen_minutes_timeline.jpg",
            "weight": 1.45, "z0": 1.00, "z1": 1.12, "px0": -0.04, "px1": 0.05,
            "overlays": [{"type": "rodape", "title": "7:23 AM (25° List) to 7:28 AM (Capsized)", "subtitle": "Water flooded open portholes before mooring ropes snapped like shots", "start": 0.6}],
        },
        {
            "id": "s16_ch2_tribune_amazing", "type": "archive", "image": "archive/arc_05_tribune_amazing_photo.jpg",
            "frame_style": "photo",
            "weight": 1.35, "z0": 1.00, "z1": 1.12,
            "overlays": [{"type": "rodape", "title": "Rolled Completely Onto Her Port Side", "subtitle": "Resting on the muddy riverbed just 20 feet from downtown dry land", "start": 0.6}],
        },
        {
            "id": "s17_ch2_rescue_decks", "type": "archive", "image": "archive/arc_04_eastland_rescue_decks.jpg",
            "frame_style": "fullbleed",
            "weight": 1.40, "z0": 1.02, "z1": 1.15, "px0": -0.03, "px1": 0.03,
            "overlays": [{"type": "rodape", "title": "Rescue From the Clark Street Bridge", "subtitle": "Bystanders threw ladders & crates while hundreds were trapped inside", "start": 0.6}],
        },
    ], archive_by_path)

    # ---- CHAPTER 3: ZERO CONVICTIONS ----
    b6 = bmap["06_cap4_why_forgotten_today"]
    chapters.append({"start": round(b5["chapter_card_start"], 2), "title": "3. Zero Convictions, Clarence Darrow & The USS Wilmette"})
    foley_cues.append({"t": round(b5["chapter_card_start"] + 0.15, 2), "type": "parchment", "gain": 0.60})
    foley_cues.append({"t": round(b5["speech_start"] + 16.0, 2), "type": "bell", "gain": 0.50})
    silence_dips.append((round(b5["speech_end"] - 5.2, 2), round(b5["speech_end"] - 3.6, 2)))

    scenes.append({
        "id": "s18_ch3_card", "type": "chapter_card",
        "duration": round(b5["chapter_card_end"] - b5["chapter_card_start"], 3),
        "card": b5["chapter_card"], "soft_fade": True,
    })
    scenes += split_segment(b5["chapter_card_end"], b6["chapter_card_start"], [
        {
            "id": "s19_ch3_helen_repa", "type": "archive", "image": "archive/arc_15_helen_repa_nurse.jpg",
            "frame_style": "photo",
            "weight": 1.15, "z0": 1.00, "z1": 1.12,
            "overlays": [{"type": "rodape", "title": "Acetylene Torches & Makeshift Morgue", "subtitle": "844 bodies filled the Second Regiment Armory across the street", "start": 0.6}],
        },
        {
            "id": "s20_ch3_titanic_compare_map", "type": "map", "image": "maps/map_05_titanic_vs_eastland.jpg",
            "weight": 1.35, "z0": 1.00, "z1": 1.12,
            "overlays": [{"type": "rodape", "title": "70% of the Victims Were Under Age 25", "subtitle": "844 total lives lost · 22 entire immigrant families erased in minutes", "start": 0.6}],
        },
        {
            "id": "s21_ch3_mourners", "type": "archive", "image": "archive/arc_06_tribune_mourners.jpg",
            "frame_style": "photo",
            "weight": 1.20, "z0": 1.00, "z1": 1.12,
            "overlays": [{"type": "rodape", "title": "20 Years of Court Battles (1915–1935)", "subtitle": "Federal prosecutors indicted the captain, engineer & 4 executives", "start": 0.6}],
        },
        {
            "id": "s22_ch3_darrow_pair", "type": "composite_pair",
            "image": "archive/arc_16_clarence_darrow.jpg", "image_b": "archive/arc_03_eastland_fire_tug.jpg",
            "intentional_callback": True,
            "label_a": "Attorney Clarence Darrow", "label_b": "Zero Convictions (1935)",
            "weight": 1.40, "z0": 1.00, "z1": 1.08,
            "overlays": [{"type": "rodape", "title": "Not One Person Ever Went to Prison", "subtitle": "Federal appeals court cleared the owners; families received zero damages", "start": 0.6}],
        },
        {
            "id": "s23_ch3_scale_compare_graphic", "type": "graphic", "graphic_type": "scale_compare",
            "weight": 1.10,
            "headline": "PASSENGERS LOST: TITANIC VS. EASTLAND",
            "left": {"title": "RMS TITANIC (1912)", "value": "832", "subtitle": "Mid-Atlantic · 12,500 ft deep"},
            "right": {"title": "SS EASTLAND (1915)", "value": "841", "subtitle": "Chicago dock · 20 ft from shore"},
        },
        {
            "id": "s24_ch3_uss_wilmette_callback", "type": "archive", "image": "archive/arc_01_eastland_1911_upright.jpg",
            "intentional_callback": True,
            "frame_style": "fullbleed",
            "weight": 1.25, "z0": 1.04, "z1": 1.16,
            "overlays": [{"type": "rodape", "title": "Raised & Renamed USS Wilmette", "subtitle": "Trained U.S. Navy sailors on Lake Michigan through both World Wars", "start": 0.6}],
        },
    ], archive_by_path)

    # ---- CHAPTER 4: WHY AMERICA FORGOT & WHAT'S LEFT TODAY ----
    chapters.append({"start": round(b6["chapter_card_start"], 2), "title": "4. Why America Forgot & What's Left Today"})
    foley_cues.append({"t": round(b6["chapter_card_start"] + 0.15, 2), "type": "parchment", "gain": 0.55})
    end_screen_start = round(total_dur - 19.5, 3)

    scenes.append({
        "id": "s25_ch4_card", "type": "chapter_card",
        "duration": round(b6["chapter_card_end"] - b6["chapter_card_start"], 3),
        "card": b6["chapter_card"], "soft_fade": True,
    })
    scenes += split_segment(b6["chapter_card_end"], end_screen_start, [
        {
            "id": "s26_ch4_lusitania_nyt", "type": "archive", "image": "archive/arc_17_lusitania_nyt_1915.jpg",
            "frame_style": "photo",
            "weight": 1.35, "z0": 1.00, "z1": 1.12,
            "overlays": [{"type": "rodape", "title": "Overshadowed by World War I", "subtitle": "Lusitania headlines & working-class victims pushed Eastland from memory", "start": 0.6}],
        },
        {
            "id": "s27_ch4_heritage_map", "type": "map", "image": "maps/map_06_remembering_eastland_today.jpg",
            "weight": 1.25, "z0": 1.00, "z1": 1.12,
            "overlays": [{"type": "rodape", "title": "Remembering the SS Eastland Today", "subtitle": "Clark & LaSalle Riverwalk · Bohemian National Cemetery · Hawthorne", "start": 0.6}],
        },
        {
            "id": "s28_ch4_river_bridge_today", "type": "today", "image": "today/today_06_chicago_river_bridge.jpg",
            "frame_style": "fullbleed",
            "weight": 1.25, "z0": 1.02, "z1": 1.14,
            "overlays": [{"type": "rodape", "title": "Lasting Maritime Stability Laws", "subtitle": "Naval architects tightened stability testing for U.S. passenger vessels", "start": 0.6}],
        },
        {
            "id": "s29_ch4_clark_bridge_today", "type": "today", "image": "today/today_03_clark_street_bridge.jpg",
            "frame_style": "fullbleed",
            "weight": 1.20, "z0": 1.02, "z1": 1.14,
            "overlays": [{"type": "rodape", "title": "TODAY · Clark Street Bridge, Chicago", "subtitle": "Millions stroll past the exact stretch where 844 lives ended", "start": 0.6}],
        },
        {
            "id": "s30_ch4_plaque_hawthorne_pair", "type": "composite_pair",
            "image": "today/today_02_eastland_plaque_clean.jpg", "image_b": "today/today_05_hawthorne_tower.jpg",
            "label_a": "Wacker Drive Bronze Marker", "label_b": "Hawthorne Works Tower Today",
            "weight": 1.35, "z0": 1.00, "z1": 1.08,
            "overlays": [{"type": "rodape", "title": "A Quiet Marker Along Wacker Drive", "subtitle": "Honoring the Western Electric families lost on July 24, 1915", "start": 0.6}],
        },
        {
            "id": "s31_ch4_riverwalk_then_now", "type": "then_now",
            "image": "today/today_07_clark_bridge_river_theater.jpg", "image_b": "today/today_01_chicago_riverwalk.jpg",
            "frame_style_a": "fullbleed", "frame_style_b": "fullbleed",
            "weight": 1.35, "z0": 1.02, "z1": 1.14,
            "overlays": [{"type": "rodape", "title": "TODAY · The Chicago Riverwalk", "subtitle": "Never forget the 844 lives lost in 20 feet of water", "start": 0.6}],
        },
    ], archive_by_path)

    scenes.append({
        "id": "s32_end_screen", "type": "end_screen",
        "duration": round(total_dur - end_screen_start, 3),
        "headline": "HEARTLAND MAPPED",
        "subline": "Had you ever heard of the 1915 SS Eastland before today? Tell us your state below!",
        "left_label": "WATCH NEXT: EDMUND FITZGERALD (1975)",
        "right_label": "PLAYLIST: HEARTLAND DISASTERS",
    })

    spec = {
        "episode": "lf05_ss_eastland_1915",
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
HEARTLAND MAPPED — LONGO #05 (TERCA-FEIRA 22/12/2026 — URGENTE!)
THE 1915 SS EASTLAND DISASTER: MORE PASSENGERS DIED THAN ON THE TITANIC
================================================================================

DATA E HORARIO OFICIAIS (GRADE FIXA):
Terca-feira, 22/12/2026 — 09:00 (Horario de Roraima — YouTube + Facebook simultaneos!)

PASTA NO GOOGLE DRIVE:
[PENDENTE UPLOAD]

ARQUIVOS DESTE KIT:
- video.mp4 (1920x1080 | 24 FPS | {fmt_mmss(total_dur)} | -14 LUFS | Fish Audio Ethan)
- legendas.srt (Ingles revisado — subir em Subtitles -> English (United States) no YT e no FB!)
- thumbnail_a_map.jpg (1280x720 — Variante A ilustracao dramatica "844 DEAD / 20 FT FROM SHORE")
- thumbnail_b_archive.jpg (1280x720 — Variante B foto historica real 1915 "CHICAGO'S FORGOTTEN TITANIC")
- fontes_imagens.txt & fontes_musica.txt

--------------------------------------------------------------------------------
1. YOUTUBE — TITULO (COPIAR E COLAR — 71 caracteres)
--------------------------------------------------------------------------------
The 1915 SS Eastland Disaster: More Passengers Died Than on the Titanic

(Alternativa A/B: How 844 People Died 20 Feet From Shore in Chicago: The 1915 SS Eastland)

--------------------------------------------------------------------------------
2. YOUTUBE — DESCRICAO (COPIAR E COLAR)
--------------------------------------------------------------------------------
Everyone knows the Titanic—yet almost nobody remembers that three years later, an American passenger ship killed MORE passengers than the Titanic while still tied to a downtown dock in 20 feet of muddy water.

At 7:28 AM on July 24, 1915, the excursion steamer SS Eastland rolled onto its side along the Chicago River between Clark and LaSalle Streets, drowning 844 Western Electric workers and children and erasing 22 entire families. Even more shocking: the already top-heavy hull had just been loaded with extra lifeboats required by post-Titanic safety laws—and after 20 years in court, not a single person ever went to prison, while the ship itself was salvaged and renamed the USS Wilmette.

CHAPTERS:
{chr(10).join(ch_lines)}

HISTORICAL SOURCES & ARCHIVES:
{chr(10).join(src_lines)}

IMAGE CREDITS (CREATIVE COMMONS & PUBLIC DOMAIN):
All historical photographs and Chicago River photography are Public Domain (National Archives, Library of Congress, Chicago Tribune 1915) or Creative Commons licensed:
{chr(10).join(cc_credits)}

Had you ever heard of the 1915 SS Eastland disaster before today—or have you walked past that stretch of the Chicago Riverwalk? Tell us which state you're watching from down in the comments!

#SSEastland #ChicagoHistory #MidwestHistory #GreatLakes #Titanic #ForgottenHistory #AmericanHistory #HeartlandMapped #Shipwreck #IllinoisHistory

--------------------------------------------------------------------------------
3. FACEBOOK NATIVO 16:9 — TITULO E LEGENDA (PUBLICAR JUNTO TER 22/12 09:00 RR!)
--------------------------------------------------------------------------------
TITULO FACEBOOK:
More Passengers Died Than on the Titanic — 20 Feet From a Chicago Dock (1915)

LEGENDA FACEBOOK:
Everyone knows the Titanic. Almost nobody remembers that three years later, an American passenger ship killed MORE passengers than the Titanic—while still tied to a downtown dock in 20 feet of muddy water. 🚢🗺️

On July 24, 1915, the excursion steamer SS Eastland rolled over on the Chicago River during a factory picnic—drowning 844 people, wiping out 22 whole families, and becoming the deadliest shipwreck in Great Lakes history. The cruelest irony? Extra lifeboats ordered AFTER the Titanic helped make her fatally top-heavy. After 20 years of court battles, NOT ONE PERSON went to prison—and the ship was raised and sailed for the U.S. Navy as the USS Wilmette.

Why did history books almost completely erase the SS Eastland? Watch the full 8-minute documentary right here—and tell us if you had ever heard this story before! 👇

#SSEastland #ChicagoHistory #MidwestHistory #GreatLakes #Titanic #ForgottenHistory #Illinois #USHistory #HeartlandMapped

--------------------------------------------------------------------------------
4. COMENTARIO PREPARADO / FIXADO (YT + FB — 5 MIN APOS PUBLICAR)
--------------------------------------------------------------------------------
Honest question: had you EVER heard of the 1915 SS Eastland disaster before today—or walked past Clark & LaSalle on the Chicago Riverwalk without knowing 844 lives ended right there? Drop your state below! 👇🚢

--------------------------------------------------------------------------------
5. TAGS DO YOUTUBE STUDIO
--------------------------------------------------------------------------------
ss eastland disaster, 1915 ss eastland, chicago river shipwreck, worse than titanic passengers, great lakes deadliest shipwreck, uss wilmette, western electric hawthorne works, la follette seamens act, clarence darrow eastland, chicago history documentary, forgotten american disasters, midwest history, heartland mapped, chicago riverwalk history, clark street bridge 1915

--------------------------------------------------------------------------------
6. CHECKLIST YOUTUBE STUDIO & FACEBOOK (TER 22/12 · 09:00 RR)
--------------------------------------------------------------------------------
- Publico: "Nao, nao e conteudo para criancas" (Not made for kids).
- Legendas: subir `legendas.srt` em English (United States) no YouTube E no Facebook!
- Miniaturas YT (Test & Compare): subir `thumbnail_a_map.jpg` vs `thumbnail_b_archive.jpg`! (No Facebook usar `thumbnail_a_map.jpg`.)
- Playlist YT: adicionar na playlist "Heartland Disasters".
- Tela final YT (ultimos 20s): Card esquerdo -> Longo #03 Edmund Fitzgerald (https://youtu.be/OAJTLhXhajY) | Card direito -> Playlist "Heartland Disasters".
- Mid-rolls manuais (se monetizado):
{chr(10).join(midroll_lines)}
"""
    (EP / "youtube.txt").write_text(yt_txt, encoding="utf-8")

    t_arch = sum(s["duration"] for s in scenes if s["type"] in ("archive", "today", "then_now", "composite_pair")) + sum(s["duration"] * 0.45 for s in scenes if s["type"] == "oldmap_to_map")
    t_map = sum(s["duration"] for s in scenes if s["type"] == "map") + sum(s["duration"] * 0.55 for s in scenes if s["type"] == "oldmap_to_map")
    t_content = sum(s["duration"] for s in scenes if s["type"] != "end_screen")
    print(f"Built Longo 5 (Eastland) spec: {len(scenes)} scenes, total={sum(s['duration'] for s in scenes):.2f}s (audio={total_dur:.2f}s)")
    print(f"Visual Mix preview: archive+today={100*t_arch/t_content:.1f}%, house_map={100*t_map/t_content:.1f}%")
    print(f"Chapters ({len(chapters)}):")
    for cl in ch_lines:
        print(" ", cl)


if __name__ == "__main__":
    main()
