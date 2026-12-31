"""Observed temperatures with Open-Meteo fallback for Metropolis."""
from datetime import datetime, timedelta, timezone
from http.client import HTTPException
import json
import math
import random
import sys
from urllib.request import urlopen

from .engine import clouds, overlay, SUB, FAINT, INK


def district_report(data, code, now):
    """Validate mainland district identity and report freshness in China Standard Time."""
    if not data.get("district") or str(data["adcode"]) != code:
        raise ValueError
    report = datetime.strptime(data["report_time"], "%Y-%m-%d %H:%M:%S")
    if not -300 <= (now - report).total_seconds() <= 5400:
        raise ValueError
    today = next(row for row in data["forecast"] if row["date"] == now.date().isoformat())
    rise, setting = [datetime.strptime(today[k], "%H:%M").time() for k in ("sunrise", "sunset")]
    if rise >= setting:
        raise ValueError
    temp = float(data["temperature"])
    if not -100 < temp < 70:
        raise ValueError
    for kind, symbols in (("Storm", "雷雹"), ("Snow", "雪霰"), ("Rain", "雨"),
                          ("Fog", "雾霾尘沙"), ("Overcast", "阴"), ("Cloudy", "云"), ("Clear", "晴")):
        if any(c in data["weather"] for c in symbols):
            return kind, round(temp, 1), rise <= now.time() < setting, report.strftime("%m-%d %H:%M")
    raise ValueError


def read_json(url):
    with urlopen(url, timeout=8) as response:
        return json.load(response)


def nmc_report(data, station, now):
    if data["station"]["code"] != station:
        raise ValueError
    fmt = "%Y-%m-%d %H:%M"
    report = datetime.strptime(data["publish_time"], fmt)
    temp = float(data["weather"]["temperature"])
    if not -300 <= (now - report).total_seconds() <= 5400 or not -100 < temp < 70:
        raise ValueError
    sun = data["sunriseSunset"]
    rise, setting = (datetime.strptime(sun[k], fmt) for k in ("sunrise", "sunset"))
    if rise >= setting or rise.date() != report.date() or setting.date() != report.date():
        raise ValueError
    return report, round(temp, 1), rise.time() <= now.time() < setting.time()


def current(location, district="", station=""):
    now = datetime.now(timezone(timedelta(hours=8))).replace(tzinfo=None)
    errors = (HTTPException, OSError, ValueError, KeyError, TypeError, AttributeError, StopIteration, OverflowError)
    local = None
    if district and district.isascii() and district.isdigit() and len(district) == 6:
        try:
            data = read_json(f"https://uapis.cn/api/v1/misc/weather?adcode={district}&forecast=true")
            local = district_report(data, district, now)
            local_time = datetime.strptime(data["report_time"], "%Y-%m-%d %H:%M:%S")
        except errors:
            print("District report unavailable or stale.", file=sys.stderr)
    if station and station.isascii() and station.isalnum() and len(station) <= 16:
        try:
            data = read_json(f"https://www.nmc.cn/rest/real/{station}")
            report, temp, day = nmc_report(data, station, now)
            if not local or report >= local_time:
                source = "Conditions: UAPI · Temp: NMC" if local else "NMC"
                return (local[0] if local else "Temp", temp, day, report.strftime("%m-%d %H:%M"), source)
        except errors:
            print("NMC report unavailable or stale.", file=sys.stderr)
    if local:
        return local

    if not location:
        return None
    try:
        lat, lon = map(float, location.split(","))
        if not (-90 <= lat <= 90 and -180 <= lon <= 180):
            raise ValueError
        url = ("https://api.open-meteo.com/v1/forecast?"
               f"latitude={lat:.2f}&longitude={lon:.2f}&current=weather_code,temperature_2m,is_day")
        with urlopen(url, timeout=8) as response:
            data = json.load(response)["current"]
        code, temp, day = data["weather_code"], data["temperature_2m"], data["is_day"]
        if day not in (0, 1) or not math.isfinite(temp) or not -100 < temp < 70:
            raise ValueError
        return condition(code), round(temp), bool(day)
    except (HTTPException, OSError, ValueError, KeyError, TypeError):
        print("Weather unavailable; using the original city.", file=sys.stderr)
        return None


def condition(code):
    for name, codes in (("Clear", (0, 1)), ("Cloudy", (2, 3)), ("Fog", (45, 48)),
                        ("Snow", (71, 73, 75, 77, 85, 86)), ("Storm", (95, 96, 99)),
                        ("Rain", (51, 53, 55, 56, 57, 61, 63, 65, 66, 67, 80, 81, 82))):
        if code in codes:
            return name
    raise ValueError


def flock(kind, day):
    """Keep the flock off canvas between passes and clear of the two headers."""
    count = {"Clear": 5, "Cloudy": 4, "Overcast": 3}.get(kind, 0)
    if not day or not count:
        return ""
    period = {5: 36, 4: 44, 3: 52}[count]
    # Seconds from takeoff, x, y. Cross above the statistics at the right.
    route = [(0, -30, 100), (2, 165, 94), (4, 365, 112), (5, 465, 105), (6.8, 685, 102),
             (7.8, 770, 22), (10, 1010, 18), (period, 1010, 18)]
    times = ";".join(f"{t/period:.6f}" for t, x, y in route)
    coords = ";".join(f"{x} {y}" for t, x, y in route)
    up = "M-10 -5 Q-4 -6 0 0 Q3 -7 9 -7"
    glide = "M-10 0 Q-5 -2 0 0 Q4 -3 9 -2"
    down = "M-9 4 Q-4 0 0 0 Q4 0 8 3"
    svg = '<g id="flock" fill="none" stroke="#29455f" stroke-linecap="round" stroke-width="1.7">'
    for i, (dx, dy, size) in enumerate([(0, 0, 1), (-26, -9, .76), (-37, 10, .88),
                                         (-59, -12, .57), (-77, 5, .65)][:count]):
        svg += (f'<g transform="translate(-120 0)"><animateTransform attributeName="transform" '
                f'type="translate" values="{coords}" keyTimes="{times}" begin="{1+i*.035:.2f}s" '
                f'dur="{period}s" repeatCount="indefinite"/>'
                f'<g transform="translate({dx} {dy}) scale({size})" opacity="{.48+.4*size:.2f}">'
                f'<path d="{up}"><animate attributeName="d" dur="{.82+i*.067:.3f}s" '
                f'values="{up};{glide};{down};{glide};{up};{up}" keyTimes="0;.17;.34;.55;.76;1" '
                'repeatCount="indefinite"/></path></g></g>')
    return svg + "</g>"


def festival(date):
    # 2027 holiday periods: https://www.gov.cn/zhengce/content/202611/content_7085101.htm
    # Lunar dates: https://www.hko.gov.hk/tc/gts/time/calendar/pdf/files/2027.pdf
    md = date.month * 100 + date.day
    fixed = {101: "元旦", 501: "劳动节", 601: "儿童节", 1001: "国庆节", 1231: "跨年夜"}
    if md in fixed:
        return fixed[md]
    if date.year == 2027:
        special = {205: "除夕", 206: "春节", 220: "元宵节", 405: "清明节", 409: "三月三",
                   609: "端午节", 915: "中秋节"}
        if md in special:
            return special[md]
        for start, end, title in [(102, 103, "元旦"), (207, 213, "春节"), (403, 404, "清明"),
                                  (502, 505, "劳动节"), (1002, 1007, "国庆")]:
            if start <= md <= end:
                return title + "假期"
    return ""


def clock_icon(local):
    # Discrete SMIL gives each of the 60 values exactly 1/60 of the minute.
    steps = ";".join(str(6 * ((local.second + i) % 60)) for i in range(60))
    hour = 30 * (local.hour % 12) + local.minute / 2
    return ('<g id="update-clock" transform="translate(-96 14) scale(1.2)" stroke-linecap="round">'
            '<circle r="9" fill="#112d4a" stroke="#c4e6ff" stroke-width="1.3"/>'
            '<path d="M0 -7V-6M7 0H6M0 7V6M-7 0H-6" stroke="#9bcee5"/>'
            f'<path d="M0 0V-4" transform="rotate({hour})" stroke="white" stroke-width="1.7"/>'
            f'<path d="M0 0V-6" transform="rotate({6 * local.minute})" stroke="white" stroke-width="1.3"/>'
            f'<path d="M0 1.5V-7" stroke="#ffbd61" stroke-width="1.3" transform="rotate({6 * local.second})">'
            f'<animateTransform attributeName="transform" type="rotate" calcMode="discrete" '
            f'values="{steps}" dur="60s" repeatCount="indefinite"/></path>'
            '<circle r="1.35" fill="#ffbd61"/></g>')


def calendar_badge(now, dark=False):
    if now is None:
        return ""
    local = now.astimezone(timezone(timedelta(hours=8)))
    weekday = "一二三四五六日"[local.weekday()]
    event = festival(local)
    title, detail, accent = (("#ffffff", "#c4e6ff", "#ffda88") if dark
                             else ("#102747", "#163656", "#804000"))
    extra = f'<tspan fill="{accent}"> · {event}</tspan>' if event else ""
    return ('<g id="calendar" transform="translate(450 42)" text-anchor="middle">'
            f'<text y="-5" fill="{title}" font-size="16">{local:%Y年%m月%d日} · 星期{weekday}{extra}</text>'
            f'{clock_icon(local)}'
            f'<text x="12" y="18" fill="{detail}" font-size="13">北京时间 · 更新于 <tspan>{local:%H:%M:%S}</tspan></text></g>')


def weather_icon(kind, day):
    light_sky = day and kind != "Storm"
    cloud, sun, mist, rain, snow = (("#395e80", "#a85800", "#375b79", "#13568b", "#204969")
                                    if light_sky else ("#e0efff", "#ffda79", "#c6dff1", "#73dfff", "white"))
    drift = ('<animateTransform attributeName="transform" type="translate" '
             'values="-1 0;1 -1;-1 0" dur="4s" repeatCount="indefinite"/>')
    parts = ['<g id="weather-icon" transform="translate(20 16)">']
    if kind in ("Clear", "Cloudy"):
        parts.append('<g transform="translate(-3 -2) scale(.76)">' if kind == "Cloudy" else '<g>')
        if day:
            parts.append(f'<circle r="5" fill="{sun}"/><g stroke="{sun}" stroke-linecap="round">'
                         '<animateTransform attributeName="transform" type="rotate" from="0" to="360" '
                         'dur="32s" repeatCount="indefinite"/>')
            parts.extend(f'<path transform="rotate({angle})" d="M0 -7V-10"/>' for angle in range(0, 360, 45))
            parts.append('</g>')
        else:
            parts.append('<path fill="#fff3c6" d="M2 -9A9 9 0 1 0 9 4Q-4 6 2 -9Z"/>'
                         '<circle cx="6" cy="-5" r="1.5" fill="white"><animate attributeName="opacity" '
                         'values=".25;1;.25" dur="2.4s" repeatCount="indefinite"/></circle>')
        parts.append('</g>')
    if kind in ("Cloudy", "Overcast", "Rain", "Storm", "Snow"):
        parts.append(f'<g>{drift}<path fill="{cloud}" d="M-6 3a4 4 0 0 1 0-8a6 6 0 0 1 11 0'
                     'a4 4 0 1 1 1 8Z"/></g>')
    if kind in ("Rain", "Snow"):
        for i in (-5, 0, 5):
            drop = f'<circle r="1.25" fill="{snow}"/>' if kind == "Snow" else f'<path d="M0 0l-1 3" stroke="{rain}" stroke-width="1.5"/>'
            parts.append(f'<g transform="translate({i} 5)"><g>{drop}<animateTransform attributeName="transform" '
                         f'type="translate" values="0 0;0 4" begin="{(i-5)*.08}s" dur="1s" repeatCount="indefinite"/>'
                         '<animate attributeName="opacity" values="1;0" dur="1s" '
                         f'begin="{(i-5)*.08}s" repeatCount="indefinite"/></g></g>')
    elif kind == "Storm":
        parts.append('<path d="M0 1L-4 7H0L-1 12L6 4H2L4 1Z" fill="#ffcf55">'
                     '<animate attributeName="opacity" values=".5;1;.5" dur="2s" repeatCount="indefinite"/></path>')
    elif kind == "Fog":
        parts.append(f'<g>{drift}<path stroke="{mist}" stroke-width="2" d="M-9 -5H7M-6 0H10M-9 5H5"/></g>')
    elif kind == "Temp":
        parts.append(f'<g>{drift}<path stroke="{cloud}" stroke-width="4" d="M0 -8V5"/><circle cy="5" r="4" fill="#ff986b"/></g>')
    return "".join(parts) + "</g>"


def scene(weather, city, info, *, badge_y=32):
    kind, temp, day, *stamp = weather
    rng = random.Random(477)
    dark = not day or kind == "Storm"
    bg = ("#102343", "#405a81") if dark else {
        "Clear": ("#8fd2ff", "#fff3d8"), "Cloudy": ("#aac4dc", "#f5f8fa"),
        "Overcast": ("#96b0c4", "#e5edf3"), "Fog": ("#b6c7cc", "#eef4f4"), "Snow": ("#94b6d3", "#e5f2ff"),
        "Temp": ("#aac4dc", "#eef4f4"), "Rain": ("#7498b9", "#d4e4ef")}[kind]
    sky = ""
    if kind == "Clear":
        if not day:
            sky = "".join(f'<circle cx="{rng.randrange(670)}" cy="{rng.randrange(250)}" r=".9" fill="#e5f4ff"/>'
                          for _ in range(58))
        for r, alpha in ((56, .09), (40, .16), (25, 1)):
            sky += f'<circle cx="644" cy="76" r="{r}" fill="{"#ffefb0" if day else "#fff8de"}" opacity="{alpha}"/>'
    sky += f'<g opacity="{.22 if dark else .66}">' + clouds(rng, 1 if kind == "Clear" else 8, (20, 185)) + '</g>'
    sky += flock(kind, day)
    front = ""
    if dark:
        front += '<rect width="900" height="480" fill="#081631" opacity=".34"/>'
    if kind == "Fog":
        front += '<rect width="900" height="480" fill="#f6ffff" opacity=".28"/>'
    if kind in ("Snow", "Rain", "Storm"):
        snow = kind == "Snow"
        front += ('<defs><clipPath id="precip"><path d="M0 0H650V185H900V430H630V480H420V400H0Z"/>'
                  '</clipPath></defs><g clip-path="url(#precip)">')
        for layer in range(3):
            duration = (9 if snow else 1.4) / (1 + layer*.35)
            front += (f'<g opacity="{.4 + layer*.18}"><animateTransform attributeName="transform" '
                      f'type="translate" from="0 -140" to="-30 0" dur="{duration:.2f}s" repeatCount="indefinite"/>')
            for _ in range(30):
                x, y = rng.randrange(950), rng.randrange(140)
                for i in range(5):
                    a, b = x-30*i+90, y+140*i
                    front += (f'<circle cx="{a}" cy="{b}" r="{1+layer*.5}" fill="white"/>' if snow else
                              f'<path d="M{a} {b}l-2 10" stroke="#ecfaff" stroke-width="1.3"/>')
            front += '</g>'
        front += "</g>"
    stats = overlay(info, "#a8e6ff" if dark else "#174477")
    if dark:
        stats = stats.replace(SUB, "#e4f1ff").replace(FAINT, "#d1e0f5").replace(INK, "#ffffff")
    else:
        stats = stats.replace(FAINT, "#354f69").replace(SUB, "#243b53")
    label = f'{kind} · {temp}°C'
    credit = f"{stamp[1] if len(stamp) > 1 else 'UAPI'} · {stamp[0]} UTC+8" if stamp else "Weather by Open-Meteo"
    ink = "#ffffff" if dark else "#102747"
    badge = (f'<g id="weather-badge" transform="translate(36 {badge_y})">'
             + weather_icon(kind, day)
             + f'<text x="40" y="21" text-anchor="start" font-size="14" fill="{ink}">{label}</text></g>'
             '<text id="weather-source" x="36" y="390" text-anchor="start" font-size="11" fill="'
             + ('#e4f1ff' if dark else '#354f69') + f'">{credit}</text>')
    return sky + city + front + stats + badge, bg
