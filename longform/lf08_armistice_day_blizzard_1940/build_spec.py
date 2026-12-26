"""
Builds `longform_spec.json`, polishes `legendas.srt`, renders 2 Test & Compare thumbnails,
and exports `youtube.txt` for Longform 08 (Tue 05/01/2027 · 09:00 RR YT + FB):
"The 1940 Armistice Day Blizzard: From a 60°F Morning to 154 Dead"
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
        ("80-mile-per-hour", "80-mile-per-hour"),
        ("mid-westerners", "Midwesterners"),
        ("mid-west", "Midwest"),
        ("panhandle-hooked", "panhandle-hook"),
        ("duck hunters di\n", "duck hunters died,\n"),
        ("war-only", "wore only"),
        ("five-foot white caps", "five-foot whitecaps"),
        ("marsh reads", "marsh reeds"),
        ("Aerometric pressure", "Barometric pressure"),
        ("Davok", "Davock"),
        ("Anna C., Minch", "Anna C. Minch"),
        ("Novadok", "Novadoc"),
        ("Piper cub", "Piper Cub"),
        ("Luddington", "Ludington"),
        ("twin cities", "Twin Cities"),
        ("weather bureau", "Weather Bureau"),
        ("armistice day", "Armistice Day"),
        ("william b. davock", "William B. Davock"),
        ("anna c. minch", "Anna C. Minch"),
        ("la crosse", "La Crosse"),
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
            # Split proportionally into 2 cues so every single line is <= 42 chars with zero truncation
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


def build_lf08_thumbnails():
    if (EP / "thumb_a_base.jpg").exists():
        lines_a = [
            ("60°F TO", (255, 252, 242)),
            ("154 DEAD", (255, 206, 46)),
            ("IN 1 DAY", (255, 252, 242)),
        ]
        bt.build_thumb(EP / "thumb_a_base.jpg", EP / "thumbnail_a_map.jpg", lines_a, badge="NOV 11, 1940 · MIDWEST")

    src_p = EP / "archive" / "arc_05_william_b_davock.jpg"
    if src_p.exists():
        src = Image.open(src_p).convert("RGB")
        sw, sh = src.size
        src = src.crop((int(sw * 0.02), int(sh * 0.04), int(sw * 0.98), int(sh * 0.96)))
        w, h = src.size
        scale = 720.0 / float(h)
        nw = int(round(w * scale))
        resized = src.resize((nw, 720), Image.Resampling.LANCZOS)
        resized = ImageEnhance.Contrast(resized).enhance(1.22)
        canvas = Image.new("RGB", (1280, 720), (14, 20, 30))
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
                px[x, y] = (
                    int(14 * (1 - t) + r * t),
                    int(20 * (1 - t) + g * t),
                    int(30 * (1 - t) + b * t),
                )
        b_base = EP / "thumb_b_archive_base.jpg"
        canvas.save(b_base, quality=95)
        lines_b = [
            ("CAUGHT", (255, 252, 242)),
            ("BLIND", (255, 206, 46)),
            ("154 DEAD", (255, 252, 242)),
        ]
        bt.build_thumb(b_base, EP / "thumbnail_b_archive.jpg", lines_b, badge="1940 BLIZZARD")


def main():
    build_lf08_thumbnails()
    if not (EP / "audio_timings.json").exists():
        print("LF08 Thumbnails built! Waiting for Ethan audio + --audio-only.")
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
    chapters.append({"start": 0.0, "title": "Cold Open: From a 60°F Morning to 154 Dead (Nov 11, 1940)"})
    foley_cues.append({"t": 0.5, "type": "whoosh", "gain": 0.45})
    silence_dips.append((round(b1["speech_end"] - 4.5, 2), round(b1["speech_end"] - 3.0, 2)))

    scenes += split_segment(0.0, b1["block_end"], [
        {
            "id": "s01_cold_open_panhandle_map", "type": "map", "image": "maps/map_01_panhandle_hook_1940.jpg",
            "weight": 1.35, "z0": 1.04, "z1": 1.18, "px0": -0.04, "px1": 0.05, "first_cut": 2.3,
            "overlays": [{"type": "stat", "big": "154 DEAD", "label": "60°F MORNING TO 80 MPH WHITEOUT · NOV 11, 1940", "pos": "top_left", "start": 0.5, "end": 5.5}],
        },
        {
            "id": "s02_cold_open_st_peter", "type": "archive", "image": "archive/arc_02_st_peter_blizzard_1.jpg",
            "frame_style": "photo",
            "weight": 1.20, "z0": 1.00, "z1": 1.12,
            "overlays": [{"type": "rodape", "title": "November 11, 1940 · Upper Midwest", "subtitle": "Sixteen hours separated shirt-sleeve weather from blinding drifts", "start": 0.6}],
        },
        {
            "id": "s03_cold_open_weather_map", "type": "archive", "image": "archive/arc_01_armistice_weather_map_1940.jpg",
            "frame_style": "fullbleed",
            "weight": 1.30, "z0": 1.02, "z1": 1.14,
            "overlays": [{"type": "destaque", "lines": ["\"Turning colder with snow flurries.\""], "attribution": "Regional Chicago Weather Forecast — Nov 11, 1940", "pos": "bottom", "start": 0.7}],
        },
    ], archive_by_path)

    # ---- BLOCK 02: PROMISE MAP ----
    b3 = bmap["03_cap1_false_spring_and_silence"]
    foley_cues.append({"t": round(b2["speech_start"] + 0.5, 2), "type": "parchment", "gain": 0.52})
    scenes += split_segment(b1["block_end"], b3["chapter_card_start"], [
        {
            "id": "s04_promise_lake_storm", "type": "archive", "image": "archive/arc_08_lake_michigan_storm_nara.jpg",
            "frame_style": "fullbleed",
            "weight": 1.25, "z0": 1.02, "z1": 1.14,
            "overlays": [{"type": "stat", "big": "50° DROP", "label": "THE DAY THE DUCK HUNTERS DIED", "pos": "top_left", "start": 0.5}],
        },
        {
            "id": "s05_promise_forecast_map", "type": "map", "image": "maps/map_02_forecast_vs_reality.jpg",
            "weight": 1.25, "z0": 1.00, "z1": 1.12,
            "overlays": [{"type": "rodape", "title": "Heartland Mapped", "subtitle": "How One Forgotten Blizzard Forced 24-Hour Midwest Storm Warnings", "start": 0.6}],
        },
    ], archive_by_path)

    # ---- CHAPTER 1: THE FALSE SPRING ----
    b4 = bmap["04_cap2_trapped_on_the_mississippi"]
    chapters.append({"start": round(b3["chapter_card_start"], 2), "title": "1. A False Spring & A Blind Weather Bureau"})
    foley_cues.append({"t": round(b3["chapter_card_start"] + 0.15, 2), "type": "parchment", "gain": 0.58})

    scenes.append({
        "id": "s06_ch1_card", "type": "chapter_card",
        "duration": round(b3["chapter_card_end"] - b3["chapter_card_start"], 3),
        "card": b3["chapter_card"], "soft_fade": True,
    })
    scenes += split_segment(b3["chapter_card_end"], b4["chapter_card_start"], [
        {
            "id": "s07_ch1_duck_marsh", "type": "archive", "image": "archive/arc_10_duck_hunting_marsh_1920.jpg",
            "frame_style": "photo",
            "weight": 1.25, "z0": 1.00, "z1": 1.12,
            "overlays": [{"type": "rodape", "title": "Armistice Day Holiday · 50°F to 60°F", "subtitle": "Hunters launched light wooden skiffs wearing thin canvas coats", "start": 0.6}],
        },
        {
            "id": "s08_ch1_winona_river", "type": "archive", "image": "archive/arc_13_winona_river_dpla.jpg",
            "frame_style": "fullbleed",
            "weight": 1.25, "z0": 1.02, "z1": 1.14,
            "overlays": [{"type": "rodape", "title": "Winona, Red Wing & La Crosse Backwaters", "subtitle": "Huge flocks of migrating ducks drew hundreds onto open islands", "start": 0.6}],
        },
        {
            "id": "s09_ch1_mississippi_map", "type": "map", "image": "maps/map_03_mississippi_backwaters.jpg",
            "weight": 1.35, "z0": 1.00, "z1": 1.14, "px0": -0.04, "px1": 0.04,
            "overlays": [{"type": "rodape", "title": "Local Weather Offices Were Not Allowed to Warn", "subtitle": "Every major alert for Minnesota had to come from Chicago", "start": 0.6}],
        },
        {
            "id": "s10_ch1_weather_kiosk_pair", "type": "composite_pair",
            "image": "archive/arc_11_weather_bureau_kiosk_nara.jpg", "image_b": "archive/arc_12_weather_balloon_nara.jpg",
            "label_a": "1940 Weather Bureau Desk", "label_b": "Limited Upper-Air Data",
            "weight": 1.35, "z0": 1.00, "z1": 1.08,
            "overlays": [{"type": "rodape", "title": "No Radar · No Satellites · Part-Time Shifts", "subtitle": "A violent cyclone exploded over Kansas while the forecast sat silent", "start": 0.6}],
        },
    ], archive_by_path)

    # ---- CHAPTER 2: TRAPPED ON THE MISSISSIPPI ----
    b5 = bmap["05_cap3_terror_on_lake_michigan"]
    chapters.append({"start": round(b4["chapter_card_start"], 2), "title": "2. The 50-Degree Plunge: Trapped on the Mississippi"})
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
            "id": "s12_ch2_st_peter_pair", "type": "composite_pair",
            "image": "archive/arc_03_st_peter_blizzard_2.jpg", "image_b": "archive/arc_04_st_peter_blizzard_3.jpg",
            "label_a": "St. Peter, Minnesota (Nov 1940)", "label_b": "Wind-Packed Drifts Overnight",
            "weight": 1.35, "z0": 1.00, "z1": 1.08,
            "overlays": [{"type": "rodape", "title": "60 to 80 MPH Gales & Single-Digit Cold", "subtitle": "Rain flipped to sleet and horizontal snow in minutes", "start": 0.6}],
        },
        {
            "id": "s13_ch2_panhandle_callback", "type": "map", "image": "maps/map_01_panhandle_hook_1940.jpg",
            "intentional_callback": True,
            "weight": 1.25, "z0": 1.06, "z1": 1.18, "px0": 0.00, "px1": 0.04,
            "overlays": [
                {"type": "highlight_ring", "cx": 0.52, "cy": 0.44, "radius": 0.13, "color": "red", "start": 1.0, "end": 5.5},
                {"type": "rodape", "title": "Five-Foot Whitecaps Swamped Wooden Boats", "subtitle": "Stranded hunters burned wooden duck decoys on bare mud sandbars", "start": 0.6},
            ],
        },
        {
            "id": "s14_ch2_scale_graphic", "type": "graphic", "graphic_type": "scale_compare",
            "weight": 1.15,
            "headline": "NOVEMBER 11, 1940 — THE SUDDEN FREEZE",
            "left": {"title": "ARMISTICE MORNING", "value": "60°F", "subtitle": "Clear skies · Shirt-sleeve holiday"},
            "right": {"title": "BY NIGHTFALL", "value": "5°F", "subtitle": "80 mph gales · 27 in. of snow"},
        },
        {
            "id": "s15_ch2_drifts_today", "type": "today", "image": "today/today_06_downtown_drifts_today.jpg",
            "frame_style": "fullbleed",
            "weight": 1.25, "z0": 1.02, "z1": 1.14,
            "overlays": [{"type": "rodape", "title": "49 Lives Lost in Minnesota Alone", "subtitle": "20 hunters froze on Mississippi islands; 27 inches buried the Twin Cities", "start": 0.6}],
        },
    ], archive_by_path)

    # ---- CHAPTER 3: LAKE MICHIGAN SHIPWRECKS ----
    b5b = bmap["05b_cap4_max_conrad_and_inland_toll"]
    b6 = bmap["06_cap4_legacy_and_today"]
    chapters.append({"start": round(b5["chapter_card_start"], 2), "title": "3. Three Freighters Lost on Lake Michigan (59 Sailors)"})
    foley_cues.append({"t": round(b5["chapter_card_start"] + 0.15, 2), "type": "parchment", "gain": 0.60})
    foley_cues.append({"t": round(b5["speech_start"] + 28.0, 2), "type": "bell", "gain": 0.48})
    silence_dips.append((round(b5["speech_end"] - 5.0, 2), round(b5["speech_end"] - 3.5, 2)))

    scenes.append({
        "id": "s16_ch3_card", "type": "chapter_card",
        "duration": round(b5["chapter_card_end"] - b5["chapter_card_start"], 3),
        "card": b5["chapter_card"], "soft_fade": True,
    })
    scenes += split_segment(b5["chapter_card_end"], b5b["chapter_card_start"], [
        {
            "id": "s17_ch3_beverly_shores", "type": "archive", "image": "archive/arc_09_beverly_shores_storm_nara.jpg",
            "frame_style": "fullbleed",
            "weight": 1.15, "z0": 1.02, "z1": 1.14,
            "overlays": [{"type": "rodape", "title": "30-to-40-Foot Waves on Lake Michigan", "subtitle": "Near-hurricane barometric pressure turned the lake into a death trap", "start": 0.6}],
        },
        {
            "id": "s18_ch3_wrecks_map", "type": "map", "image": "maps/map_04_lake_michigan_wrecks.jpg",
            "weight": 1.35, "z0": 1.00, "z1": 1.14, "px0": -0.04, "px1": 0.04,
            "overlays": [{"type": "rodape", "title": "Three Steel Freighters Off Ludington & Pentwater", "subtitle": "William B. Davock (33 lost) · Anna C. Minch (24) · Novadoc (2)", "start": 0.6}],
        },
        {
            "id": "s19_ch3_davock_minch_pair", "type": "composite_pair",
            "image": "archive/arc_05_william_b_davock.jpg", "image_b": "archive/arc_06_anna_c_minch.jpg",
            "label_a": "SS William B. Davock (33 Lost)", "label_b": "SS Anna C. Minch (24 Lost)",
            "weight": 1.35, "z0": 1.00, "z1": 1.08,
            "overlays": [{"type": "rodape", "title": "57 Sailors Vanished Without a Single Survivor", "subtitle": "Davock sank whole with coal; Anna C. Minch snapped in two", "start": 0.6}],
        },
        {
            "id": "s20_ch3_ice_freighter_pair", "type": "composite_pair",
            "image": "archive/arc_07_ice_encrusted_freighter.jpg", "image_b": "archive/arc_14_ishpeming_freighter.jpg",
            "label_a": "Ice-Encrusted Hull in Gale", "label_b": "Great Lakes Bulk Carrier",
            "weight": 1.25, "z0": 1.00, "z1": 1.08,
            "overlays": [{"type": "rodape", "title": "Novadoc: 36 Hours Clinging to Ice-Coated Steel", "subtitle": "A local fishing tug rescued 17 sailors off Pentwater shoals", "start": 0.6}],
        },
        {
            "id": "s21_ch3_storms_chart_map", "type": "map", "image": "maps/map_05_deadliest_storms_chart.jpg",
            "weight": 1.25, "z0": 1.00, "z1": 1.02,
            "shots": [
                {"t": 0.0, "zoom": 1.00, "pan_x": 0.0, "pan_y": 0.0, "end_zoom": 1.02, "end_pan_x": 0.0, "end_pan_y": 0.0},
                {"t": 5.5, "zoom": 1.02, "pan_x": 0.0, "pan_y": 0.0, "end_zoom": 1.00, "end_pan_x": 0.0, "end_pan_y": 0.0},
                {"t": 11.0, "zoom": 1.00, "pan_x": 0.0, "pan_y": 0.0, "end_zoom": 1.02, "end_pan_x": 0.0, "end_pan_y": 0.0},
            ],
            "overlays": [{"type": "rodape", "title": "59 Mariners Lost in One November Night", "subtitle": "Deadliest Great Lakes storm between 1913 and the Edmund Fitzgerald", "start": 0.6}],
        },
    ], archive_by_path)

    # ---- CHAPTER 4: MAX CONRAD & INLAND RESCUES ----
    chapters.append({"start": round(b5b["chapter_card_start"], 2), "title": "4. Heroic Rescues & a Frozen Heartland (Nov 12)"})
    foley_cues.append({"t": round(b5b["chapter_card_start"] + 0.15, 2), "type": "parchment", "gain": 0.56})

    scenes.append({
        "id": "s21b_ch4_card", "type": "chapter_card",
        "duration": round(b5b["chapter_card_end"] - b5b["chapter_card_start"], 3),
        "card": b5b["chapter_card"], "soft_fade": True,
    })
    scenes += split_segment(b5b["chapter_card_end"], b6["chapter_card_start"], [
        {
            "id": "s21c_ch4_inland_drifts", "type": "archive", "image": "archive/arc_02_st_peter_blizzard_1.jpg",
            "intentional_callback": True,
            "frame_style": "photo",
            "weight": 1.20, "z0": 1.02, "z1": 1.14,
            "overlays": [{"type": "rodape", "title": "1 Million+ Turkeys Lost Before Thanksgiving", "subtitle": "Ten-foot drifts paralyzed highways & passenger trains across three states", "start": 0.6}],
        },
        {
            "id": "s21d_ch4_winona_callback", "type": "archive", "image": "archive/arc_13_winona_river_dpla.jpg",
            "intentional_callback": True,
            "frame_style": "fullbleed",
            "weight": 1.30, "z0": 1.04, "z1": 1.16,
            "overlays": [{"type": "rodape", "title": "Winona Aviator Max Conrad Flew Straight Into the Gale", "subtitle": "Men held the wings of his Piper Cub so the wind wouldn't flip it", "start": 0.6}],
        },
        {
            "id": "s21e_ch4_backwaters_rescue_map", "type": "map", "image": "maps/map_03_mississippi_backwaters.jpg",
            "intentional_callback": True,
            "weight": 1.30, "z0": 1.04, "z1": 1.16, "px0": 0.02, "px1": -0.04,
            "overlays": [
                {"type": "highlight_ring", "cx": 0.50, "cy": 0.52, "radius": 0.14, "color": "gold", "start": 0.8, "end": 5.5},
                {"type": "rodape", "title": "Sandwiches, Matches & Guided Rescue Boats", "subtitle": "Low-altitude flights saved dozens from a fatal second night on ice", "start": 0.6},
            ],
        },
    ], archive_by_path)

    # ---- CHAPTER 5: LEGACY & TODAY ----
    chapters.append({"start": round(b6["chapter_card_start"], 2), "title": "5. How 1940 Built 24-Hour Midwest Forecasting & Today"})
    foley_cues.append({"t": round(b6["chapter_card_start"] + 0.15, 2), "type": "parchment", "gain": 0.55})
    end_screen_start = round(total_dur - 19.5, 3)

    scenes.append({
        "id": "s22_ch4_card", "type": "chapter_card",
        "duration": round(b6["chapter_card_end"] - b6["chapter_card_start"], 3),
        "card": b6["chapter_card"], "soft_fade": True,
    })
    scenes += split_segment(b6["chapter_card_end"], end_screen_start, [
        {
            "id": "s23_ch4_historic_marker", "type": "archive", "image": "archive/arc_15_armistice_marker.jpg",
            "frame_style": "fullbleed",
            "weight": 1.20, "z0": 1.02, "z1": 1.14,
            "overlays": [{"type": "rodape", "title": "Public Outrage Overhaul of U.S. Weather Warnings", "subtitle": "Newspapers demanded answers after 154 lives ended without warning", "start": 0.6}],
        },
        {
            "id": "s24_ch4_forecasting_map", "type": "map", "image": "maps/map_06_24h_forecasting_legacy.jpg",
            "weight": 1.30, "z0": 1.00, "z1": 1.12,
            "overlays": [{"type": "rodape", "title": "24-Hour Minneapolis Forecast Center Created", "subtitle": "Local meteorologists gained power to issue urgent storm warnings", "start": 0.6}],
        },
        {
            "id": "s25_ch4_winona_lacrosse_pair", "type": "composite_pair",
            "image": "today/today_01_winona_bridge_today.jpg", "image_b": "today/today_02_lacrosse_river_today.jpg",
            "label_a": "Winona, Minnesota Today", "label_b": "La Crosse, Wisconsin Today",
            "weight": 1.30, "z0": 1.00, "z1": 1.08,
            "overlays": [{"type": "rodape", "title": "TODAY · Along the Upper Mississippi Bluffs", "subtitle": "River towns still preserve family memories of November 11, 1940", "start": 0.6}],
        },
        {
            "id": "s26_ch4_ludington_waves_then_now", "type": "then_now",
            "image": "today/today_03_ludington_light_today.jpg", "image_b": "today/today_04_lake_michigan_waves_today.jpg",
            "frame_style_a": "fullbleed", "frame_style_b": "fullbleed",
            "weight": 1.30, "z0": 1.02, "z1": 1.14,
            "overlays": [{"type": "rodape", "title": "TODAY · Lake Michigan's Eastern Shore", "subtitle": "Honoring the 59 sailors lost off Ludington and Pentwater", "start": 0.6}],
        },
        {
            "id": "s27_ch4_minneapolis_freighter_pair", "type": "composite_pair",
            "image": "today/today_05_minneapolis_snow_today.jpg", "image_b": "today/today_07_freighter_today.jpg",
            "label_a": "Twin Cities Winter Today", "label_b": "Modern Great Lakes Carrier",
            "weight": 1.25, "z0": 1.00, "z1": 1.08,
            "overlays": [{"type": "rodape", "title": "Every Storm Alert Today Traces Back to 1940", "subtitle": "Never again would a thousand-mile blizzard catch the Heartland blind", "start": 0.6}],
        },
    ], archive_by_path)

    scenes.append({
        "id": "s28_end_screen", "type": "end_screen",
        "duration": round(total_dur - end_screen_start, 3),
        "headline": "HEARTLAND MAPPED",
        "subline": "Did anyone in your family live through the 1940 blizzard? Tell us below!",
        "left_label": "WATCH NEXT: EDMUND FITZGERALD (1975)",
        "right_label": "PLAYLIST: HEARTLAND DISASTERS",
    })

    spec = {
        "episode": "lf08_armistice_day_blizzard_1940",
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
HEARTLAND MAPPED — LONGO #08 (TERCA-FEIRA 05/01/2027)
THE 1940 ARMISTICE DAY BLIZZARD: FROM A 60°F MORNING TO 154 DEAD
================================================================================

DATA E HORARIO OFICIAIS (GRADE FIXA):
Terca-feira, 05/01/2027 — 09:00 (Horario de Roraima — YouTube + Facebook simultaneos!)

PASTA NO GOOGLE DRIVE:
[PENDENTE UPLOAD]

ARQUIVOS DESTE KIT:
- video.mp4 (1920x1080 | 24 FPS | {fmt_mmss(total_dur)} | -14 LUFS | Fish Audio Ethan)
- legendas.srt (Ingles revisado — subir em Subtitles -> English (United States) no YT e no FB!)
- thumbnail_a_map.jpg (1280x720 — Variante A ilustracao "60°F TO 154 DEAD IN 1 DAY")
- thumbnail_b_archive.jpg (1280x720 — Variante B foto historica SS William B. Davock "CAUGHT BLIND · 154 DEAD")
- fontes_imagens.txt & fontes_musica.txt

--------------------------------------------------------------------------------
1. YOUTUBE — TITULO (COPIAR E COLAR — 64 caracteres)
--------------------------------------------------------------------------------
The 1940 Armistice Day Blizzard: From a 60°F Morning to 154 Dead

(Alternativa A/B: How a 60°F Holiday Morning Turned Into 154 Deaths in 16 Hours (1940 Blizzard))

--------------------------------------------------------------------------------
2. YOUTUBE — DESCRICAO (COPIAR E COLAR)
--------------------------------------------------------------------------------
On the morning of November 11, 1940, families across Minnesota, Iowa, and Wisconsin stepped outside in shirt-sleeves to enjoy a golden 60-degree holiday. Sixteen hours later, 154 Midwesterners were freezing to death in blinding 80 mph snow—trapped on icy Mississippi River islands and aboard three sinking steel freighters on Lake Michigan.

Worse still, the official morning forecast only mentioned "turning colder with snow flurries" because the single Weather Bureau desk responsible for the Upper Midwest sat hundreds of miles away in Chicago and wasn't even staffed around the clock. Remembered forever as "the day the duck hunters died," the 1940 Armistice Day Blizzard claimed 59 Great Lakes sailors aboard the SS William B. Davock, Anna C. Minch, and Novadoc—and forced America to build 24-hour regional storm forecasting.

CHAPTERS:
{chr(10).join(ch_lines)}

HISTORICAL SOURCES & ARCHIVES:
{chr(10).join(src_lines)}

IMAGE CREDITS (CREATIVE COMMONS & PUBLIC DOMAIN):
All historical photographs, National Archives weather records, and modern Upper Midwest photography are Public Domain (NOAA, NARA, DPLA) or Creative Commons licensed:
{chr(10).join(cc_credits)}

Did anyone in your family live through the 1940 Armistice Day Blizzard—or another sudden Midwest winter storm? Tell us which state you're watching from down in the comments!

#ArmisticeDayBlizzard #1940Blizzard #MidwestHistory #MinnesotaHistory #LakeMichigan #GreatLakesShipwrecks #WeatherHistory #ForgottenHistory #HeartlandMapped

--------------------------------------------------------------------------------
3. FACEBOOK NATIVO 16:9 — TITULO E LEGENDA (PUBLICAR JUNTO TER 05/01 09:00 RR!)
--------------------------------------------------------------------------------
TITULO FACEBOOK:
From a 60°F Holiday Morning to 154 Dead in 16 Hours — The 1940 Midwest Blizzard

LEGENDA FACEBOOK:
On November 11, 1940, people across Minnesota, Iowa, and Wisconsin woke up in shirt-sleeves to a warm 60-degree holiday morning. By nightfall, 154 Midwesterners were freezing to death in an 80 mph blizzard—with ZERO severe storm warning. ❄️🗺️

Why? Because in 1940, local weather offices in Minneapolis and La Crosse weren't even allowed to issue major storm warnings—everything came from a part-time desk hundreds of miles away in Chicago! Hundreds of duck hunters in light jackets were trapped on Mississippi River sandbars burning wooden decoys just to stay alive, while THREE steel freighters sank on Lake Michigan killing 59 sailors in a single night.

Watch the full 8-minute documentary right here—and tell us if anyone in your family ever told stories about November 11, 1940! 👇

#ArmisticeDayBlizzard #1940Blizzard #MidwestHistory #Minnesota #Wisconsin #Iowa #LakeMichigan #WeatherHistory #HeartlandMapped

--------------------------------------------------------------------------------
4. COMENTARIO PREPARADO / FIXADO (YT + FB — 5 MIN APOS PUBLICAR)
--------------------------------------------------------------------------------
Hard to imagine waking up to a 60°F sunny morning and watching the thermometer plunge 50 degrees into an 80 mph whiteout by afternoon! Did anyone in your family live through November 11, 1940? Drop your state below! 👇❄️

--------------------------------------------------------------------------------
5. TAGS DO YOUTUBE STUDIO
--------------------------------------------------------------------------------
armistice day blizzard 1940, november 11 1940 storm, day the duck hunters died, minnesota 1940 blizzard, william b davock shipwreck, anna c minch lake michigan, novadoc pentwater 1940, winona la crosse duck hunters 1940, panhandle hook blizzard, great lakes shipwrecks 1940, midwest weather history, forgotten american disasters, heartland mapped

--------------------------------------------------------------------------------
6. CHECKLIST YOUTUBE STUDIO & FACEBOOK (TER 05/01 · 09:00 RR)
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

    t_arch = sum(s["duration"] for s in scenes if s["type"] in ("archive", "today", "then_now", "composite_pair"))
    t_map = sum(s["duration"] for s in scenes if s["type"] == "map")
    t_content = sum(s["duration"] for s in scenes if s["type"] != "end_screen")
    print(f"Built Longo 8 (Armistice Blizzard) spec: {len(scenes)} scenes, total={sum(s['duration'] for s in scenes):.2f}s (audio={total_dur:.2f}s)")
    print(f"Visual Mix preview: archive+today={100*t_arch/t_content:.1f}%, house_map={100*t_map/t_content:.1f}%")
    for cl in ch_lines:
        print(" ", cl)


if __name__ == "__main__":
    main()
