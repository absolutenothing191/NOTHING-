import time
import random
import json
import os
import ctypes
from datetime import datetime
import pytz
import threading
import msvcrt
from rich.console import Console
from rich.panel import Panel
from rich.live import Live
from rich.text import Text

brisbane = pytz.timezone("Australia/Brisbane")
HIDE_CURSOR = "\033[?25l"
SHOW_CURSOR = "\033[?25h"
CLEAR_LINE = "\033[2K\033[1G"
CLEAR_SCREEN = "\033[2J\033[H"
RESET = "\033[0m"

THEMES = {
    "Default": {
        "nothing": "\033[90m", "critical": "\033[93m", "super_hit": "\033[95m",
        "omega": "\033[38;5;214m", "heavenly": "\033[97m", "godly": "\033[97m",
        "everything": "\033[38;5;88m", "paused": "\033[97m", "luck": "\033[93m",
        "ui": "\033[97m", "ui_dim": "\033[90m", "red": "\033[91m", "green": "\033[92m",
        "gradient_gold": (196,214), "gradient_impossible": (46,22),
        "gradient_perfect": (17,51), "gradient_something": (240,255),
        "gradient_ssgold": (196,214), "gradient_godly": (226,255),
        "rainbow": ["\033[91m","\033[93m","\033[92m","\033[96m","\033[94m","\033[95m"],
    },
    "Catppuccin Mocha": {
        "nothing": "\033[38;5;245m", "critical": "\033[38;5;221m", "super_hit": "\033[38;5;183m",
        "omega": "\033[38;5;215m", "heavenly": "\033[38;5;189m", "godly": "\033[38;5;189m",
        "everything": "\033[38;5;124m", "paused": "\033[38;5;189m", "luck": "\033[38;5;221m",
        "ui": "\033[38;5;189m", "ui_dim": "\033[38;5;245m", "red": "\033[38;5;210m", "green": "\033[38;5;150m",
        "gradient_gold": (214,221), "gradient_impossible": (150,28),
        "gradient_perfect": (33,75), "gradient_something": (245,189),
        "gradient_ssgold": (214,221), "gradient_godly": (221,189),
        "rainbow": ["\033[38;5;210m","\033[38;5;215m","\033[38;5;221m","\033[38;5;150m","\033[38;5;117m","\033[38;5;183m"],
    },
    "Gruvbox": {
        "nothing": "\033[38;5;243m", "critical": "\033[38;5;214m", "super_hit": "\033[38;5;175m",
        "omega": "\033[38;5;208m", "heavenly": "\033[38;5;223m", "godly": "\033[38;5;223m",
        "everything": "\033[38;5;88m", "paused": "\033[38;5;223m", "luck": "\033[38;5;214m",
        "ui": "\033[38;5;223m", "ui_dim": "\033[38;5;243m", "red": "\033[38;5;167m", "green": "\033[38;5;142m",
        "gradient_gold": (208,214), "gradient_impossible": (142,58),
        "gradient_perfect": (66,109), "gradient_something": (243,223),
        "gradient_ssgold": (208,214), "gradient_godly": (214,223),
        "rainbow": ["\033[38;5;167m","\033[38;5;208m","\033[38;5;214m","\033[38;5;142m","\033[38;5;108m","\033[38;5;175m"],
    },
    "Tokyo Night": {
        "nothing": "\033[38;5;240m", "critical": "\033[38;5;179m", "super_hit": "\033[38;5;141m",
        "omega": "\033[38;5;173m", "heavenly": "\033[38;5;189m", "godly": "\033[38;5;189m",
        "everything": "\033[38;5;88m", "paused": "\033[38;5;189m", "luck": "\033[38;5;179m",
        "ui": "\033[38;5;189m", "ui_dim": "\033[38;5;240m", "red": "\033[38;5;204m", "green": "\033[38;5;114m",
        "gradient_gold": (173,179), "gradient_impossible": (114,22),
        "gradient_perfect": (25,69), "gradient_something": (240,189),
        "gradient_ssgold": (173,179), "gradient_godly": (179,189),
        "rainbow": ["\033[38;5;204m","\033[38;5;173m","\033[38;5;179m","\033[38;5;114m","\033[38;5;117m","\033[38;5;141m"],
    },
}

THEME_ORDER = ["Default", "Catppuccin Mocha", "Gruvbox", "Tokyo Night"]
current_theme_idx = 0

def T(): return THEMES[THEME_ORDER[current_theme_idx]]
def tc(key): return T()[key]
def gradient(text, start, end):
    result = ""
    for i, c in enumerate(text):
        idx = start + round((end - start) * i / max(len(text) - 1, 1))
        result += f"\033[38;5;{idx}m{c}"
    return result + RESET
def themed_rainbow(text):
    colors = T()["rainbow"]
    return "".join(colors[i % len(colors)] + c for i, c in enumerate(text)) + RESET
def grad(text, key):
    s, e = T()[key]
    return gradient(text, s, e)

console = Console()

counts = {
    "EVERYTHING": 0, "GODLY": 0, "HEAVENLY": 0, "SUPER SUPER GOLD GOLD GOLD": 0,
    "Something?": 0, "GOLD GOLD GOLD": 0, "PERFECT HIT!": 0,
    "IMPOSSIBLE!": 0, "OMEGA HIT!": 0, "SUPER HIT!": 0, "CRITICAL HIT!": 0,
}
chances_base = {
    "EVERYTHING": (0.0000001, 0.0),
    "GODLY": (0.000002, 0.0000001), "HEAVENLY": (0.00001, 0.000002),
    "SUPER SUPER GOLD GOLD GOLD": (0.0001, 0.00001), "Something?": (0.0005, 0.0001),
    "GOLD GOLD GOLD": (0.0025, 0.0005), "PERFECT HIT!": (0.005, 0.0025),
    "IMPOSSIBLE!": (0.01, 0.005), "OMEGA HIT!": (0.025, 0.01),
    "SUPER HIT!": (0.05, 0.025), "CRITICAL HIT!": (0.15, 0.05),
}

def get_chance_str(name):
    if name not in chances_base: return "?"
    hi, lo = chances_base[name]
    boosted = time.time() < luck_boost_until
    m = (2.0 if boosted else 1.0) * manual_luck
    pct = min((hi - lo) * m * 100, 100)
    if pct < 0.001: return f"{pct:.5f}%"
    if pct < 0.01:  return f"{pct:.4f}%"
    if pct < 0.1:   return f"{pct:.3f}%"
    if pct < 1:     return f"{pct:.2f}%"
    return f"{pct:.2f}%"

save_slot = 1

def get_save_file(slot=None):
    if slot is None: slot = save_slot
    if slot == 1: return os.path.join(os.path.expanduser("~"), "nothin2-save.json")
    return os.path.join(os.path.expanduser("~"), f"nothin2-save{slot}.json")

ACHIEVEMENTS = [
    ("nothing_10",       "A Dry Spell",         "Get 10 Nothings in a row",                   False),
    ("nothing_25",       "Losing Hope",         "Get 25 Nothings in a row",                   False),
    ("nothing_50",       "Empty Inside",        "Get 50 Nothings in a row",                   False),
    ("rock_bottom",      "Rock Bottom",         "Get 75 Nothings in a row",                   False),
    ("warming_up",       "Warming Up",          "Reach 1.5x speed",                           False),
    ("light_speed",      "Light Speed",         "Reach 2x speed",                             False),
    ("turbo",            "Turbo",               "Reach 5x speed",                             False),
    ("fast_lightning",   "Fast as Lightning",   "Reach 10x speed",                            False),
    ("ludicrous_speed",  "Ludicrous Speed",     "Reach 50x speed",                            False),
    ("danger_zone",      "Danger Zone",         "Reach 100x speed",                           False),
    ("max_speed",        "MAX SPEED",           "Reach 120x speed",                           False),
    ("gold_rush",        "Gold Rush",           "Get 10 GOLD GOLD GOLDs",                     False),
    ("first_blood",      "First Blood",         "Get your first CRITICAL HIT",                False),
    ("on_a_roll",        "On a Roll",           "Get 10 CRITICAL HITs",                       False),
    ("century",          "Century",             "Get 100 CRITICAL HITs",                      False),
    ("critical_mass",    "Critical Mass",       "Get 500 CRITICAL HITs",                      False),
    ("first_step",       "First Step",          "Get your first SUPER HIT",                   False),
    ("omega_initiate",   "Omega Initiate",      "Get your first OMEGA HIT",                   False),
    ("perfectionist",    "Perfectionist",       "Get your first PERFECT HIT",                 False),
    ("impossible_dream", "Impossible Dream",    "Get your first IMPOSSIBLE!",                 False),
    ("gold_standard",    "The Gold Standard",   "Get your first GOLD GOLD GOLD",              False),
    ("something",        "Something!?",         "Get your first Something?",                  False),
    ("first_contact",    "First Contact",       "Get SUPER SUPER GOLD GOLD GOLD",             False),
    ("heavens_above",    "Heavens Above",       "Get your first HEAVENLY",                    False),
    ("divine",           "Divine",              "Get your first GODLY",                       False),
    ("double_gold",      "Double Gold",         "Get 2 GOLD GOLD GOLDs",                      False),
    ("golden_age",       "Golden Age",          "Get 25 GOLD GOLD GOLDs",                     False),
    ("super_saiyan",     "Super Saiyan",        "Get 50 SUPER HITs",                          False),
    ("omega_force",      "Omega Force",         "Get 25 OMEGA HITs",                          False),
    ("perfection",       "Perfection",          "Get 10 PERFECT HITs",                        False),
    ("baby_steps",       "Baby Steps",          "Roll 100 times",                             False),
    ("getting_started",  "Getting Started",     "Roll 500 times",                             False),
    ("committed",        "Committed",           "Roll 1000 times",                            False),
    ("dedicated",        "Dedicated",           "Roll 5000 times",                            False),
    ("obsessed",         "Obsessed",            "Roll 10000 times",                           False),
    ("no_life",          "No Life",             "Roll 50000 times",                           False),
    ("night_owl",        "Night Owl",           "Play past midnight Brisbane time",           False),
    ("early_bird",       "Early Bird",          "Play before 6am Brisbane time",              False),
    ("hourly",           "Hourly",              "Survive a 2x luck event",                    False),
    ("lucky_hour",       "Lucky Hour",          "Get a rarity during 2x luck",                False),
    ("double_lucky",     "Double Lucky",        "Get GOLD GOLD GOLD during 2x luck",          False),
    ("slow_steady",      "Slow and Steady",     "Roll 100 times at 0.5x speed",               False),
    ("themer",           "Themer",              "Cycle through all 4 themes",                 False),
    ("pauser",           "Pauser",              "Pause the game",                             False),
    ("collector",        "Collector",           "Unlock 25 achievements",                     False),
    ("where_are_we",     "Where Are We?",       "Get the EVERYTHING rarity",                  False),
    ("the_full_set",     "The Full Set",        "Unlock all achievements",                    False),
]

def save():
    data = {"counts": counts, "high_score": high_score, "achievements": list(unlocked_achievements), "time_played": time_played, "shop_upgrades": shop_upgrades, "hit_delays": hit_delays, "notifications": notifications, "last_hour_boost": last_hour_boost, "show_startup": show_startup, "logo_color": logo_color, "current_theme_idx": current_theme_idx, "game_mode": game_mode, "party_time": party_time}
    with open(get_save_file(), "w") as f:
        json.dump(data, f)

def load():
    global high_score, time_played, last_hour_boost, show_startup
    global logo_color, current_theme_idx, game_mode, party_time
    if os.path.exists(get_save_file()):
        try:
            with open(get_save_file(), "r") as f:
                content = f.read().strip()
            if not content:
                return
            data = json.loads(content)
            counts.update(data.get("counts", {}))
            high_score = data.get("high_score", 0)
            time_played = data.get("time_played", 0)
            shop_upgrades["critical_luck"] = data.get("shop_upgrades", {}).get("critical_luck", 0)
            shop_upgrades["rebirths"] = data.get("shop_upgrades", {}).get("rebirths", 0)
            shop_upgrades["rebirth_unlocked"] = data.get("shop_upgrades", {}).get("rebirth_unlocked", False)
            shop_upgrades["rebirths_used"] = data.get("shop_upgrades", {}).get("rebirths_used", 0)
            saved_delays = data.get("hit_delays", {})
            for k in hit_delays:
                if k in saved_delays:
                    hit_delays[k] = saved_delays[k]
            saved_notifs = data.get("notifications", {})
            for k in notifications:
                if k in saved_notifs:
                    notifications[k] = saved_notifs[k]
            last_hour_boost = data.get("last_hour_boost", -1)
            show_startup = data.get("show_startup", True)
            logo_color = data.get("logo_color", "red")
            current_theme_idx = data.get("current_theme_idx", 0)
            game_mode = data.get("game_mode", "default")
            party_time = data.get("party_time", False)
            for a in data.get("achievements", []):
                unlocked_achievements.add(a)
        except (json.JSONDecodeError, KeyError, TypeError):
            pass  # corrupt save, start fresh

def reset_save():
    global high_score, last_hit, combo, oh_no_count, total_rolls, time_played
    for k in counts: counts[k] = 0
    high_score = 0; last_hit = None; combo = 0; oh_no_count = 0; total_rolls = 0
    time_played = 0
    shop_upgrades["critical_luck"] = 0
    shop_upgrades["rebirths"] = 0
    shop_upgrades["rebirths_used"] = 0
    shop_upgrades["rebirth_unlocked"] = False
    unlocked_achievements.clear()
    save()

last_hit = None; combo = 0; high_score = 0; paused = False; speed = 1.0
total_rolls = 0; oh_no_count = 0; in_menu = True
last_input_time = 0; manual_luck = 1.0
return_to_menu = threading.Event()
luck_boost_until = 0; last_hour_boost = -1
nothing_streak = 0; slow_rolls = 0; themes_seen = {0}
has_paused = False; got_luck_event = False
unlocked_achievements = set()
time_played = 0
session_start = None
shop_upgrades = {"critical_luck": 0, "rebirths": 0, "rebirth_unlocked": False, "rebirths_used": 0}

notifications = {k: False for k in counts}
party_time = False
game_mode = "default"
stats_mode_active = False
logo_color = "red"
show_startup = True
hit_delays = {
    "EVERYTHING": True, "GODLY": True, "HEAVENLY": True,
    "SUPER SUPER GOLD GOLD GOLD": True, "Something?": True,
    "GOLD GOLD GOLD": True, "PERFECT HIT!": False, "IMPOSSIBLE!": False,
    "OMEGA HIT!": False, "SUPER HIT!": False, "CRITICAL HIT!": False,
}
load()

live_display = None
ach_queue = []
ach_lock = threading.Lock()

def unlock(ach_id):
    if ach_id in unlocked_achievements: return
    unlocked_achievements.add(ach_id)
    name = next((a[1] for a in ACHIEVEMENTS if a[0] == ach_id), ach_id)
    with ach_lock:
        ach_queue.append(name)
    n = len(unlocked_achievements)
    if n >= 25: unlock("collector")
    if n >= len(ACHIEVEMENTS): unlock("the_full_set")

def show_ach_popup(name):
    msg = f"Achievement: {name}"
    console.print(f"\n[bold yellow]+{'-'*(len(msg)+2)}+[/]\n[bold yellow]| {msg} |[/]\n[bold yellow]+{'-'*(len(msg)+2)}+[/]")
    time.sleep(3)

def ach_popup_worker():
    while True:
        with ach_lock:
            name = ach_queue.pop(0) if ach_queue else None
        if name and not in_menu:
            show_ach_popup(name)
        time.sleep(0.2)

ach_thread = threading.Thread(target=ach_popup_worker, daemon=True)
ach_thread.start()

def check_achievements():
    if nothing_streak >= 10:  unlock("nothing_10")
    if nothing_streak >= 25:  unlock("nothing_25")
    if nothing_streak >= 50:  unlock("nothing_50")
    if nothing_streak >= 75:  unlock("rock_bottom")
    if speed >= 1.5:  unlock("warming_up")
    if speed >= 2.0:  unlock("light_speed")
    if speed >= 5.0:  unlock("turbo")
    if speed >= 10.0:  unlock("fast_lightning")
    if speed >= 50.0:  unlock("ludicrous_speed")
    if speed >= 100.0: unlock("danger_zone")
    if speed >= 120.0: unlock("max_speed")
    if counts["CRITICAL HIT!"] >= 1:   unlock("first_blood")
    if counts["CRITICAL HIT!"] >= 10:  unlock("on_a_roll")
    if counts["CRITICAL HIT!"] >= 100: unlock("century")
    if counts["CRITICAL HIT!"] >= 500: unlock("critical_mass")
    if counts["SUPER HIT!"] >= 1:      unlock("first_step")
    if counts["SUPER HIT!"] >= 50:     unlock("super_saiyan")
    if counts["OMEGA HIT!"] >= 1:      unlock("omega_initiate")
    if counts["OMEGA HIT!"] >= 25:     unlock("omega_force")
    if counts["PERFECT HIT!"] >= 1:    unlock("perfectionist")
    if counts["PERFECT HIT!"] >= 10:   unlock("perfection")
    if counts["IMPOSSIBLE!"] >= 1:     unlock("impossible_dream")
    if counts["GOLD GOLD GOLD"] >= 1:  unlock("gold_standard")
    if counts["GOLD GOLD GOLD"] >= 2:  unlock("double_gold")
    if counts["GOLD GOLD GOLD"] >= 10: unlock("gold_rush")
    if counts["GOLD GOLD GOLD"] >= 25: unlock("golden_age")
    if counts["Something?"] >= 1:      unlock("something")
    if counts["SUPER SUPER GOLD GOLD GOLD"] >= 1: unlock("first_contact")
    if counts["HEAVENLY"] >= 1:        unlock("heavens_above")
    if counts["GODLY"] >= 1:
        unlock("divine")
        if not shop_upgrades["rebirth_unlocked"]:
            shop_upgrades["rebirth_unlocked"] = True
            save()
    if total_rolls >= 100:   unlock("baby_steps")
    if total_rolls >= 500:   unlock("getting_started")
    if total_rolls >= 1000:  unlock("committed")
    if total_rolls >= 5000:  unlock("dedicated")
    if total_rolls >= 10000: unlock("obsessed")
    if total_rolls >= 50000: unlock("no_life")
    if slow_rolls >= 100:    unlock("slow_steady")
    now = datetime.now(brisbane)
    if now.hour == 0: unlock("night_owl")
    if now.hour < 6:  unlock("early_bird")
    if got_luck_event: unlock("hourly")
    if has_paused:     unlock("pauser")
    if len(themes_seen) >= 4: unlock("themer")

def make_speed_panel():
    boosted = time.time() < luck_boost_until
    luck_str = " [2x]" if boosted else ""
    theme_name = THEME_ORDER[current_theme_idx]
    if speed > 100:
        r = min(255, int((speed - 100.1) / 19.9 * 200) + 55)
        speed_color = f"rgb({r},0,0)"
    else:
        speed_color = "yellow" if boosted else "white"
    luck_color = "green" if manual_luck > 1.0 else ("red" if manual_luck < 1.0 else "white")
    t = Text()
    t.append(f" {speed:.1f}x{luck_str}", style=speed_color)
    gold_cap = min(120.0, 1.5 + counts["GOLD GOLD GOLD"] * 0.1)
    t.append(f"\n {theme_name} ", style="yellow" if boosted else "white")
    t.append(f"\n Luck: {manual_luck:.2f}x", style=luck_color)
    return Panel(t, title="Speed", border_style="bright_black", width=24)

def format_time(seconds):
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    if h > 0: return f"{h}h {m}m {s}s"
    if m > 0: return f"{m}m {s}s"
    return f"{s}s"

def notify(title, message):
    threading.Thread(
        target=lambda t=title, m=message: ctypes.windll.user32.MessageBoxW(0, m, t, 0x40),
        daemon=True
    ).start()

def print_stats():
    UI = tc("ui"); DIM = tc("ui_dim")
    boosted = time.time() < luck_boost_until
    shop_bonus = 1 + shop_upgrades["critical_luck"] * 0.05 + shop_upgrades["rebirths_used"] * 0.10
    m = (2.0 if boosted else 1.0) * manual_luck
    boost_note = " [2x LUCK ACTIVE]" if boosted else ""
    thresholds_ordered = [
        ("EVERYTHING",                 0.0000001, 0.0),
        ("GODLY",                      0.000002, 0.0000001),
        ("HEAVENLY",                   0.00001,  0.000002),
        ("SUPER SUPER GOLD GOLD GOLD", 0.0001,   0.00001),
        ("Something?",                 0.0005,   0.0001),
        ("GOLD GOLD GOLD",             0.0025,   0.0005),
        ("PERFECT HIT!",               0.005,    0.0025),
        ("IMPOSSIBLE!",                0.01,     0.005),
        ("OMEGA HIT!",                 0.025,    0.01),
        ("SUPER HIT!",                 0.05,     0.025),
        ("CRITICAL HIT!",              0.15,     0.05),
    ]
    thresh_pct = {name: min((hi - lo) * m * 100, 100) for name, hi, lo in thresholds_ordered}
    nothing_pct = max(0, 100 - min(0.15 * m * 100, 100))
    print(f"\n{UI}{'='*44}\n  STATS  (luck bonus: +{int((m-1)*100)}%)\n{'='*44}{RESET}")
    print(f"{DIM}  Nothing...     {oh_no_count:>6}  ({nothing_pct:.2f}%){RESET}")
    rarity_map = {
        "EVERYTHING": tc("everything"),
        "CRITICAL HIT!": tc("critical"), "SUPER HIT!": tc("super_hit"),
        "OMEGA HIT!": tc("omega"), "IMPOSSIBLE!": tc("ui"),
        "PERFECT HIT!": tc("ui"), "GOLD GOLD GOLD": tc("luck"),
        "Something?": tc("ui"), "SUPER SUPER GOLD GOLD GOLD": tc("ui"),
        "HEAVENLY": tc("heavenly"), "GODLY": tc("luck"),
    }
    for name, count in counts.items():
        color = rarity_map.get(name, tc("ui"))
        pct = thresh_pct.get(name, 0)
        if pct == 0:       pct_str = "0%"
        elif pct < 0.0001: pct_str = f"{pct:.7f}%"
        elif pct < 0.001:  pct_str = f"{pct:.6f}%"
        elif pct < 0.01:   pct_str = f"{pct:.5f}%"
        elif pct < 0.1:    pct_str = f"{pct:.4f}%"
        elif pct < 1:      pct_str = f"{pct:.3f}%"
        else:              pct_str = f"{pct:.2f}%"
        print(f"{color}  {name:<28} {count:>6}  ({pct_str}){RESET}")
    print(f"{UI}  High Score Combo: {high_score}\n  Speed: {speed}x\n  Shop luck bonus: +{int((shop_bonus-1)*100)}%\n{'='*44}{RESET}\n")

def achievements_menu():
    while msvcrt.kbhit(): msvcrt.getch()
    page = 0; per_page = 15
    total_pages = (len(ACHIEVEMENTS) + per_page - 1) // per_page
    while True:
        print(CLEAR_SCREEN, end="")
        UI = tc("ui"); DIM = tc("ui_dim"); G = tc("green")
        unlocked = len(unlocked_achievements)
        print(f"\n{UI}  ACHIEVEMENTS  ({unlocked}/{len(ACHIEVEMENTS)})  Page {page+1}/{total_pages}\n")
        start = page * per_page
        for ach in ACHIEVEMENTS[start:start+per_page]:
            aid, name, desc, secret = ach
            if aid in unlocked_achievements:
                print(f"{G}  + {name:<25} {desc}{RESET}")
            elif secret:
                print(f"{DIM}  ? {'???':<25} ???{RESET}")
            else:
                print(f"{DIM}  - {name:<25} {desc}{RESET}")
        print(f"\n{UI}  [A/D] or arrows: page   [Q] Back{RESET}\n")
        key = msvcrt.getch()
        if key in (b'q', b'Q'): return
        elif key in (b'\xe0', b'\x00'):
            key2 = msvcrt.getch()
            if key2 == b'M':   page = (page + 1) % total_pages
            elif key2 == b'K': page = (page - 1) % total_pages
        elif key in (b'd', b'D'): page = (page + 1) % total_pages
        elif key in (b'a', b'A'): page = (page - 1) % total_pages

def key_listener():
    global paused, speed, in_menu, return_to_menu, has_paused, slow_rolls, last_input_time, manual_luck, time_played, session_start
    last_stats_time = 0
    while True:
        if in_menu or not msvcrt.kbhit():
            time.sleep(0.05); continue
        key = msvcrt.getch()
        last_input_time = time.time()
        if key in (b'q', b'Q'):
            if session_start: time_played += time.time() - session_start
            save(); in_menu = True; return_to_menu.set()
        elif key in (b's', b'S'):
            if time.time() - last_stats_time >= 10:
                last_stats_time = time.time()
                print_stats(); time.sleep(5)
        elif key in (b'a', b'A'):
            speed = max(0.5, round(speed - 0.1, 1))
            if live_display: live_display.update(make_speed_panel())
        elif key in (b'd', b'D'):
            gold_cap = min(120.0, 1.5 + counts["GOLD GOLD GOLD"] * 0.1)
            speed = min(gold_cap, round(speed + 0.1, 1))
            check_achievements()
            if live_display: live_display.update(make_speed_panel())
        elif key in (b'e', b'E'):
            save()
            print(f"{CLEAR_LINE}{tc('ui')}-- Saved --{RESET}", flush=True)
        elif key in (b'f', b'F'):
            gold_cap = min(120.0, 1.5 + counts["GOLD GOLD GOLD"] * 0.1)
            speed = min(100.0, gold_cap)
            check_achievements()
            if live_display: live_display.update(make_speed_panel())
        elif key in (b'l', b'L'):
            manual_luck = round(1.0 + shop_upgrades["critical_luck"] * 0.05 + shop_upgrades["rebirths_used"] * 0.10, 2)
            if live_display: live_display.update(make_speed_panel())
        elif key in (b'j', b'J'):
            manual_luck = max(0.5, round(manual_luck - 0.05, 2))
            if live_display: live_display.update(make_speed_panel())
        elif key in (b'p', b'P'):
            paused = not paused
            has_paused = True
            unlock("pauser")
            msg = "-- PAUSED (press P to resume) --" if paused else "-- RESUMED --"
            print(f"{CLEAR_LINE}{tc('paused')}{msg}{RESET}", flush=True)

listener = threading.Thread(target=key_listener, daemon=True)
listener.start()

def notifications_menu():
    keys = list(notifications.keys())
    key_map = {str(i+1).encode(): keys[i] for i in range(9)}
    key_map[b'0'] = keys[9]
    key_map[b'-'] = keys[10]
    while True:
        while msvcrt.kbhit(): msvcrt.getch()
        print(CLEAR_SCREEN, end="")
        UI = tc("ui"); G = tc("green"); R = tc("red"); RD = tc("red")
        print(f"\n{UI}  NOTIFICATIONS\n")
        for i, name in enumerate(keys):
            if i < 9:    num = str(i+1)
            elif i == 9: num = "0"
            else:        num = "-"
            status = f"{G}ON{RESET}" if notifications[name] else f"{R}OFF{RESET}"
            print(f"  [{num}] {name:<32} [{status}]")
        print(f"\n  [A] All ON   [Z] All OFF   [Q] Back{RESET}\n")
        key = msvcrt.getch()
        if key in (b'q', b'Q'): save(); return
        elif key in (b'a', b'A'):
            for k in notifications: notifications[k] = True
        elif key in (b'z', b'Z'):
            for k in notifications: notifications[k] = False
        elif key in key_map:
            notifications[key_map[key]] = not notifications[key_map[key]]

def keybinds_menu():
    while msvcrt.kbhit(): msvcrt.getch()
    print(CLEAR_SCREEN, end="")
    UI = tc("ui")
    print(f"\n{UI}  KEYBINDS\n")
    print(f"  -- In Game --")
    print(f"  [P]   Pause / Resume")
    print(f"  [S]   Show stats (5s)")
    print(f"  [A]   Slow down (min 0.5x)")
    print(f"  [D]   Speed up")
    print(f"  [E]   Save")
    print(f"  [F]   Jump to 100x speed")
    print(f"  [L]   Set luck to max")
    print(f"  [J]   -5% luck")
    print(f"  [Q]   Return to main menu\n")
    print(f"  -- Main Menu --")
    print(f"  [1]   Play        [2]  Stats")
    print(f"  [S]   Settings    [A]  Achievements")
    print(f"  [B]   Shop        [Q]  Quit\n")
    print(f"  [Q] Back{RESET}\n")
    while True:
        if msvcrt.getch() in (b'q', b'Q'): return

def delays_menu():
    delay_keys = [
        "EVERYTHING", "GODLY", "HEAVENLY", "SUPER SUPER GOLD GOLD GOLD",
        "Something?", "GOLD GOLD GOLD", "PERFECT HIT!", "IMPOSSIBLE!",
        "OMEGA HIT!", "SUPER HIT!", "CRITICAL HIT!",
    ]
    key_map = {str(i+1).encode(): delay_keys[i] for i in range(9)}
    key_map[b'0'] = delay_keys[9]
    key_map[b'-'] = delay_keys[10]
    key_map[b'q'] = None  # quit sentinel — handled below
    while True:
        while msvcrt.kbhit(): msvcrt.getch()
        print(CLEAR_SCREEN, end="")
        UI = tc("ui"); G = tc("green"); RD = tc("red")
        print(f"\n{UI}  HIT DELAYS\n")
        for i, name in enumerate(delay_keys):
            if i < 9:    num = str(i+1)
            elif i == 9: num = "0"
            else:        num = "-"
            status = f"{G}ON{RESET}" if hit_delays[name] else f"{RD}OFF{RESET}"
            print(f"  [{num}] {name:<32} [{status}]")
        print(f"\n  [A] All ON   [Z] All OFF   [Q] Back{RESET}\n")
        key = msvcrt.getch()
        if key in (b'q', b'Q'): save(); return
        elif key in (b'a', b'A'):
            for k in hit_delays: hit_delays[k] = True
        elif key in (b'z', b'Z'):
            for k in hit_delays: hit_delays[k] = False
        elif key in key_map and key_map[key] is not None:
            name = key_map[key]
            hit_delays[name] = not hit_delays[name]

LOGO_COLORS = [
    ("Red",     "red"),
    ("Green",   "green"),
    ("Blue",    "\033[94m"),
    ("Orange",  "omega"),
    ("Yellow",  "luck"),
    ("Purple",  "super_hit"),
    ("White",   "ui"),
    ("Cyan",    "\033[96m"),
]

def color_theme_menu():
    global current_theme_idx, themes_seen, logo_color
    while True:
        while msvcrt.kbhit(): msvcrt.getch()
        print(CLEAR_SCREEN, end="")
        UI = tc("ui"); G = tc("green"); DIM = tc("ui_dim")
        print(f"\n{UI}  COLOR THEME\n")
        theme_name = THEME_ORDER[current_theme_idx]
        print(f"  [1] UI Theme: {theme_name}  (cycles through all themes)\n")
        print(f"  Logo Color:")
        for i, (name, key) in enumerate(LOGO_COLORS):
            num = str(i + 2)
            color = tc(key) if not key.startswith("\033") else key
            active = f" {G}← active{RESET}" if logo_color == key else ""
            print(f"  [{num}] {color}{name}{RESET}{active}")
        print(f"\n  [Q] Back{RESET}\n")
        key = msvcrt.getch()
        if key in (b'q', b'Q'): save(); return
        elif key == b'1':
            current_theme_idx = (current_theme_idx + 1) % len(THEME_ORDER)
            themes_seen.add(current_theme_idx)
            if len(themes_seen) >= 4: unlock("themer")
        else:
            try:
                idx = int(key.decode()) - 2
                if 0 <= idx < len(LOGO_COLORS):
                    logo_color = LOGO_COLORS[idx][1]
            except: pass

def modes_menu():
    global game_mode
    while True:
        while msvcrt.kbhit(): msvcrt.getch()
        print(CLEAR_SCREEN, end="")
        UI = tc("ui"); G = tc("green"); DIM = tc("ui_dim")
        print(f"\n{UI}  MODES\n")
        def sel(m): return f"{G}● selected{RESET}" if game_mode == m else f"{DIM}○{RESET}"
        print(f"  [1] Default   — normal game                    {sel('default')}")
        print(f"  [2] Stats     — live updating stats view        {sel('stats')}")
        print(f"\n  [Q] Back{RESET}\n")
        key = msvcrt.getch()
        if key in (b'q', b'Q'): return
        elif key == b'1': game_mode = "default"
        elif key == b'2': game_mode = "stats"

def save_slots_menu():
    global save_slot, high_score, oh_no_count, total_rolls, time_played, last_hit, combo, nothing_streak
    slot_map = {b'1':1, b'2':2, b'3':3, b'4':4, b'5':5,
                b'6':6, b'7':7, b'8':8, b'9':9, b'0':10, b'-':11, b'=':12}
    while True:
        while msvcrt.kbhit(): msvcrt.getch()
        print(CLEAR_SCREEN, end="")
        UI = tc("ui"); G = tc("green"); DIM = tc("ui_dim")
        print(f"\n{UI}  SAVE SLOTS\n")
        for key_b, slot in slot_map.items():
            key_label = key_b.decode()
            fname = "nothin2-save.json" if slot == 1 else f"nothin2-save{slot}.json"
            exists = os.path.exists(os.path.join(os.path.expanduser("~"), fname))
            active = f"{G} ← active{RESET}" if slot == save_slot else ""
            has_data = f"{UI}[saved]{RESET}" if exists else f"{DIM}[empty]{RESET}"
            print(f"  [{key_label}] Slot {slot:>2}  {fname:<22} {has_data}{active}")
        print(f"\n  [Q] Back{RESET}\n")
        key = msvcrt.getch()
        if key in (b'q', b'Q'): return
        if key in slot_map:
            new_slot = slot_map[key]
            if new_slot != save_slot:
                save()
                save_slot = new_slot
                for k in counts: counts[k] = 0
                high_score = 0; oh_no_count = 0; total_rolls = 0
                time_played = 0; last_hit = None; combo = 0; nothing_streak = 0
                unlocked_achievements.clear()
                shop_upgrades["critical_luck"] = 0
                shop_upgrades["rebirths"] = 0
                shop_upgrades["rebirth_unlocked"] = False
                shop_upgrades["rebirths_used"] = 0
                load()
                print(f"\n{G}  Switched to slot {save_slot}{RESET}"); time.sleep(1)

def appearance_menu():
    global current_theme_idx, themes_seen, logo_color, show_startup, game_mode, party_time
    while True:
        while msvcrt.kbhit(): msvcrt.getch()
        print(CLEAR_SCREEN, end="")
        UI = tc("ui"); G = tc("green"); RD = tc("red")
        theme_name = THEME_ORDER[current_theme_idx]
        logo_col = logo_color if logo_color.startswith("\033") else tc(logo_color)
        su_status = f"{G}ON{RESET}{UI}" if show_startup else f"{RD}OFF{RESET}{UI}"
        pt_status = f"{G}ON{RESET}{UI}" if party_time else f"{RD}OFF{RESET}{UI}"
        print(f"\n{UI}  APPEARANCE\n")
        print(f"{RESET}{UI}  [1] Color Theme  (UI: {theme_name}  Logo: {logo_col}■■■{RESET}{UI})")
        print(f"{RESET}{UI}  [2] Modes  (current: {game_mode})")
        print(f"{RESET}{UI}  [3] Startup Animation: {su_status}")
        print(f"{RESET}{UI}  [4] Party Time: {pt_status}")
        print(f"{RESET}\n{UI}  [Q] Back{RESET}\n")
        key = msvcrt.getch()
        if key in (b'q', b'Q'): save(); return
        elif key == b'1': color_theme_menu()
        elif key == b'2': modes_menu()
        elif key == b'3': show_startup = not show_startup; save()
        elif key == b'4': party_time = not party_time

def hit_settings_menu():
    while True:
        while msvcrt.kbhit(): msvcrt.getch()
        print(CLEAR_SCREEN, end="")
        UI = tc("ui")
        print(f"\n{UI}  HIT SETTINGS\n")
        print(f"{RESET}{UI}  [1] Notifications")
        print(f"{RESET}{UI}  [2] Hit Delays")
        print(f"{RESET}\n{UI}  [Q] Back{RESET}\n")
        key = msvcrt.getch()
        if key in (b'q', b'Q'): return
        elif key == b'1': notifications_menu()
        elif key == b'2': delays_menu()

def saves_menu():
    global save_slot
    global high_score, oh_no_count, total_rolls, time_played, last_hit, combo, nothing_streak
    while True:
        while msvcrt.kbhit(): msvcrt.getch()
        print(CLEAR_SCREEN, end="")
        UI = tc("ui"); G = tc("green"); RD = tc("red")
        print(f"\n{UI}  SAVES\n")
        print(f"{RESET}{UI}  [1] Save Slots  (current: {save_slot})")
        print(f"{RESET}{UI}  [2] Reset save")
        print(f"{RESET}\n{UI}  [Q] Back{RESET}\n")
        key = msvcrt.getch()
        if key in (b'q', b'Q'): return
        elif key == b'1': save_slots_menu()
        elif key == b'2':
            reset_save(); load()
            print(f"\n{RD}  Save reset!{RESET}"); time.sleep(1)

def settings_menu():
    while True:
        while msvcrt.kbhit(): msvcrt.getch()
        print(CLEAR_SCREEN, end="")
        UI = tc("ui"); G = tc("green"); RD = tc("red")
        print(f"\n{UI}  SETTINGS\n")
        print(f"{RESET}{UI}  [1] Appearance")
        print(f"{RESET}{UI}  [2] Hit Settings")
        print(f"{RESET}{UI}  [3] Keybinds")
        print(f"{RESET}{UI}  [4] Saves")
        print(f"{RESET}{UI}  [5] Version")
        print(f"{RESET}\n{UI}  [Q] Back{RESET}\n")
        key = msvcrt.getch()
        if key in (b'q', b'Q'): return
        elif key == b'1': appearance_menu()
        elif key == b'2': hit_settings_menu()
        elif key == b'3': keybinds_menu()
        elif key == b'4': saves_menu()
        elif key == b'5':
            print(f"\n{UI}  NOTHIN! v2.0.3\n  Made in Python{RESET}\n"); time.sleep(3)

def shop_menu():
    while True:
        while msvcrt.kbhit(): msvcrt.getch()
        print(CLEAR_SCREEN, end="")
        UI = tc("ui"); DIM = tc("ui_dim"); G = tc("green"); RD = tc("red")
        crits = counts["CRITICAL HIT!"]
        bought = shop_upgrades["critical_luck"]
        rebirths = shop_upgrades["rebirths"]
        unlocked = shop_upgrades["rebirth_unlocked"]
        total_luck = int((bought * 5) + (shop_upgrades["rebirths_used"] * 10))
        print(f"\n{UI}  SHOP\n")
        print(f"  Your CRITICAL HITs: {crits}")
        print(f"  Your GODLYs: {counts['GODLY']}")
        print(f"  Total luck bonus: +{total_luck}%\n")

        can_afford_crit = crits >= 1000 and bought < 25
        crit_status = f"{G}BUY{RESET}" if can_afford_crit else f"{DIM}{'MAX' if bought >= 25 else 'NEED MORE'}{RESET}"
        print(f"  [1] Critical Luck  ({bought}/25)  cost: 1000 CRITICAL HITs  +5% luck  [{crit_status}]")

        if unlocked:
            can_rebirth = counts["GODLY"] >= 1 and rebirths < 25
            reb_status = f"{G}BUY{RESET}" if can_rebirth else f"{DIM}{'MAX' if rebirths >= 25 else 'NEED GODLY'}{RESET}"
            print(f"  [2] Rebirth        ({rebirths}/25)  cost: 1 GODLY            +10% luck  [{reb_status}]")
        else:
            print(f"  {DIM}[2] Rebirth        (locked — get a GODLY to unlock){RESET}")

        print(f"\n{UI}  [Q] Back{RESET}\n")
        key = msvcrt.getch()
        if key in (b'q', b'Q'): return
        elif key == b'1':
            if bought >= 25:
                print(f"  {DIM}Already maxed!{RESET}"); time.sleep(1)
            elif crits < 1000:
                print(f"  {RD}Not enough CRITICAL HITs! Need 1000, have {crits}.{RESET}"); time.sleep(1.5)
            else:
                counts["CRITICAL HIT!"] -= 1000
                shop_upgrades["critical_luck"] += 1
                save()
                print(f"  {G}Bought! Luck bonus now +{shop_upgrades['critical_luck'] * 5 + shop_upgrades['rebirths_used'] * 10}%{RESET}"); time.sleep(1)
        elif key == b'2':
            if not unlocked:
                print(f"  {RD}Locked! Get a GODLY first.{RESET}"); time.sleep(1.5)
            elif rebirths >= 25:
                print(f"  {DIM}Already maxed!{RESET}"); time.sleep(1)
            elif counts["GODLY"] < 1:
                print(f"  {RD}Not enough GODLYs! Need 1.{RESET}"); time.sleep(1.5)
            else:
                counts["GODLY"] -= 1
                shop_upgrades["rebirths"] += 1
                save()
                print(f"  {G}Rebirth unlocked! Use [R] on the main menu to rebirth.{RESET}"); time.sleep(2)

def title_screen():
    global in_menu
    in_menu = True
    while msvcrt.kbhit(): msvcrt.getch()
    print(CLEAR_SCREEN, end="")
    import re
    try:
        cols = os.get_terminal_size().columns
        rows = os.get_terminal_size().lines
    except:
        cols = 80; rows = 24
    R = logo_color if logo_color.startswith("\033") else tc(logo_color); UI = tc("ui"); DIM = tc("ui_dim")
    logo = [
        "  _   _  ___ _____ _   _ ___ _   _  _ ",
        " | \\ | |/ _ \\_   _| | | |_ _| \\ | || |",
        " |  \\| | | | || | | |_| || ||  \\| || |",
        " | |\\  | |_| || | |  _  || || |\\  ||_|",
        " |_| \\_|\\___/ |_| |_| |_|___|_| \\_|(_)",
    ]
    total = sum(counts.values())
    unlocked = len(unlocked_achievements)
    played = format_time(time_played + (time.time() - session_start if session_start else 0))
    stats1 = f"Hits: {total}   Best combo: {high_score}   Achievements: {unlocked}/{len(ACHIEVEMENTS)}"
    stats2 = f"Time played: {played}"
    rebirths = shop_upgrades["rebirths"]
    rebirth_line = f"[R] Rebirth ({rebirths}/25)  " if rebirths > 0 else ""
    menu_lines = [
        "[1] Play         [2] Stats",
        "[S] Settings     [A] Achievements",
        f"[B] Shop         {rebirth_line}[Q] Quit",
    ]
    all_lines = [""] + [f"{R}{l}{RESET}" for l in logo] + [
        "",
        f"{DIM}{stats1}{RESET}",
        f"{DIM}{stats2}{RESET}",
        "",
    ] + [f"{UI}{l}{RESET}" for l in menu_lines]
    top_pad = max(0, (rows - len(all_lines)) // 2)
    print("\n" * top_pad, end="")
    for line in all_lines:
        plain = re.sub(r'\033\[[0-9;]*m', '', line)
        pad = max(0, (cols - len(plain)) // 2)
        print(" " * pad + line)

    while True:
        key = msvcrt.getch()
        if key == b'1': return
        elif key == b'2':
            print(CLEAR_SCREEN, end=""); print_stats(); time.sleep(5); return title_screen()
        elif key in (b's', b'S'):
            settings_menu(); return title_screen()
        elif key in (b'a', b'A'):
            achievements_menu(); return title_screen()
        elif key in (b'b', b'B'):
            shop_menu(); return title_screen()
        elif key in (b'r', b'R'):
            global speed, oh_no_count, total_rolls, last_hit, combo, nothing_streak
            if shop_upgrades["rebirths"] <= 0:
                pass
            else:
                print(CLEAR_SCREEN, end="")
                UI = tc("ui"); RD = tc("red"); G = tc("green")
                rb = shop_upgrades["rebirths"]
                print(f"\n{UI}  REBIRTH\n")
                print(f"  Rebirths available: {rb}")
                print(f"  This will reset your counts and speed.")
                print(f"  Your shop upgrades and achievements are kept.")
                print(f"  Each rebirth used gives +10% permanent luck.\n")
                print(f"  {RD}[Y] Confirm   [N] Cancel{RESET}\n")
                confirm = msvcrt.getch()
                if confirm in (b'y', b'Y'):
                    shop_upgrades["rebirths"] -= 1
                    shop_upgrades["rebirths_used"] += 1
                    for k in counts: counts[k] = 0
                    speed = 1.0; oh_no_count = 0; total_rolls = 0
                    last_hit = None; combo = 0; nothing_streak = 0
                    save()
                    new_bonus = int((shop_upgrades['critical_luck'] * 0.05 + shop_upgrades['rebirths_used'] * 0.10) * 100)
                    print(f"\n{G}  Reborn! Luck bonus: +{new_bonus}%{RESET}")
                    time.sleep(2)
            return title_screen()
        elif key in (b'q', b'Q'):
            print(SHOW_CURSOR, end="", flush=True); os._exit(0)

def hit(name, color_key, delay=0):
    global last_hit, combo, high_score
    counts[name] += 1; n = counts[name]; chance = get_chance_str(name)
    combo = (combo + 1) if last_hit == name else 1
    last_hit = name
    if combo > high_score: high_score = combo
    combo_str = f" {{{combo}}}" if combo >= 2 else ""
    hs_str = f" [HS:{high_score}]" if combo >= 2 else ""
    label = f"{name} [{chance}] ({n}){combo_str}{hs_str}"
    if not stats_mode_active:
        if color_key == "rainbow": print(themed_rainbow(label))
        elif color_key.startswith("grad_"): print(grad(label, color_key[5:]))
        else: print(f"{tc(color_key)}{label}{RESET}")
    if delay and hit_delays.get(name, True): time.sleep(delay)

def show_banner(lines, color_fn, hold=4):
    import re
    try:
        cols = os.get_terminal_size().columns
        rows = os.get_terminal_size().lines
    except:
        cols = 80; rows = 24
    print(CLEAR_SCREEN, end="")
    top_pad = max(0, (rows - len(lines)) // 2)
    print("\n" * top_pad, end="")
    for line in lines:
        plain = re.sub(r'\033\[[0-9;]*m', '', line)
        pad = " " * max(0, (cols - len(plain)) // 2)
        print(pad + color_fn(line))
    time.sleep(hold)
    print(CLEAR_SCREEN, end="")

def banner_everything():
    lines = [
        "███████╗██╗   ██╗███████╗██████╗ ██╗   ██╗████████╗██╗  ██╗██╗███╗   ██╗ ██████╗",
        "██╔════╝██║   ██║██╔════╝██╔══██╗╚██╗ ██╔╝╚══██╔══╝██║  ██║██║████╗  ██║██╔════╝",
        "█████╗  ██║   ██║█████╗  ██████╔╝ ╚████╔╝    ██║   ███████║██║██╔██╗ ██║██║  ███╗",
        "██╔══╝  ╚██╗ ██╔╝██╔══╝  ██╔══██╗  ╚██╔╝     ██║   ██╔══██║██║██║╚██╗██║██║   ██║",
        "███████╗ ╚████╔╝ ███████╗██║  ██║   ██║      ██║   ██║  ██║██║██║ ╚████║╚██████╔╝",
        "╚══════╝  ╚═══╝  ╚══════╝╚═╝  ╚═╝   ╚═╝      ╚═╝   ╚═╝  ╚═╝╚═╝╚═╝  ╚═══╝ ╚═════╝",
        "",
        "          . . . w h e r e   a r e   w e ? . . .",
    ]
    show_banner(lines, lambda l: f"{tc('everything')}{l}{RESET}", hold=6)

def banner_godly():
    lines = [
        "  ██████╗  ██████╗ ██████╗ ██╗  ██╗   ██╗",
        " ██╔════╝ ██╔═══██╗██╔══██╗██║  ╚██╗ ██╔╝",
        " ██║  ███╗██║   ██║██║  ██║██║   ╚████╔╝ ",
        " ██║   ██║██║   ██║██║  ██║██║    ╚██╔╝  ",
        " ╚██████╔╝╚██████╔╝██████╔╝███████╗██║   ",
        "  ╚═════╝  ╚═════╝ ╚═════╝ ╚══════╝╚═╝   ",
        "",
        "       ✦  0 . 0 0 0 2 %  ✦",
    ]
    show_banner(lines, lambda l: grad(l, "gradient_godly"), hold=5)

def banner_heavenly():
    lines = [
        " ██╗  ██╗███████╗ █████╗ ██╗   ██╗███████╗███╗   ██╗██╗  ██╗   ██╗",
        " ██║  ██║██╔════╝██╔══██╗██║   ██║██╔════╝████╗  ██║██║  ╚██╗ ██╔╝",
        " ███████║█████╗  ███████║██║   ██║█████╗  ██╔██╗ ██║██║   ╚████╔╝ ",
        " ██╔══██║██╔══╝  ██╔══██║╚██╗ ██╔╝██╔══╝  ██║╚██╗██║██║    ╚██╔╝  ",
        " ██║  ██║███████╗██║  ██║ ╚████╔╝ ███████╗██║ ╚████║███████╗██║   ",
        " ╚═╝  ╚═╝╚══════╝╚═╝  ╚═╝  ╚═══╝  ╚══════╝╚═╝  ╚═══╝╚══════╝╚═╝   ",
        "",
        "              ~  0 . 0 0 1 %  ~",
    ]
    show_banner(lines, lambda l: f"{tc('heavenly')}{l}{RESET}", hold=5)

def banner_ssgold():
    lines = [
        " ███████╗██╗   ██╗██████╗ ███████╗██████╗     ███████╗██╗   ██╗██████╗ ███████╗██████╗",
        " ██╔════╝██║   ██║██╔══██╗██╔════╝██╔══██╗    ██╔════╝██║   ██║██╔══██╗██╔════╝██╔══██╗",
        "███████╗██║   ██║██████╔╝█████╗  ██████╔╝    ███████╗██║   ██║██████╔╝█████╗  ██████╔╝",
        " ╚════██║██║   ██║██╔═══╝ ██╔══╝  ██╔══██╗    ╚════██║██║   ██║██╔═══╝ ██╔══╝  ██╔══██╗",
        " ███████║╚██████╔╝██║     ███████╗██║  ██║    ███████║╚██████╔╝██║     ███████╗██║  ██║",
        " ╚══════╝ ╚═════╝ ╚═╝     ╚══════╝╚═╝  ╚═╝    ╚══════╝ ╚═════╝ ╚═╝     ╚══════╝╚═╝  ╚═╝",
        "",
        "  G O L D   G O L D   G O L D     0 . 0 1 %",
    ]
    show_banner(lines, lambda l: grad(l, "gradient_ssgold"), hold=5)

def maybe_crit():
    global last_hit, combo, speed, total_rolls, oh_no_count
    global luck_boost_until, last_hour_boost, nothing_streak, slow_rolls, got_luck_event, stats_mode_active
    total_rolls += 1
    if speed <= 0.5: slow_rolls += 1
    now = datetime.now(brisbane)
    if party_time and now.second == 0 and getattr(maybe_crit, '_last_party_minute', -1) != now.minute:
        maybe_crit._last_party_minute = now.minute
        if not stats_mode_active: print(f"{tc('red')}Party Time!{RESET}")
    # trigger boost if we're in the first 5 mins of the hour and haven't boosted this hour
    if now.minute < 5 and now.hour != last_hour_boost:
        # calculate how much time is left in the 5 min window
        elapsed = now.minute * 60 + now.second
        remaining = 300 - elapsed
        if remaining > 0:
            luck_boost_until = time.time() + remaining
            last_hour_boost = now.hour
            got_luck_event = True
            if remaining < 300:
                if not stats_mode_active: print(f"{tc('luck')}★ 2x LUCK ACTIVE — {remaining}s remaining! ★{RESET}")
            else:
                if not stats_mode_active: print(f"{tc('luck')}★ 2x LUCK ACTIVE for 5 minutes! ★{RESET}")
            unlock("hourly")
            if live_display: live_display.update(make_speed_panel())
    boosted = time.time() < luck_boost_until
    shop_bonus = 1 + shop_upgrades["critical_luck"] * 0.05 + shop_upgrades["rebirths_used"] * 0.10
    m = (2.0 if boosted else 1.0) * manual_luck
    roll = random.random()
    if roll < 0.0000001 * m:
        nothing_streak = 0
        if hit_delays.get("EVERYTHING", True): banner_everything()
        hit("EVERYTHING", "everything", 5)
        if boosted: unlock("lucky_hour")
        if notifications.get("EVERYTHING"): notify("EVERYTHING!", f"You got EVERYTHING! ({get_chance_str('EVERYTHING')})")
        unlock("where_are_we")
    elif roll < 0.000002 * m:
        nothing_streak = 0
        if hit_delays.get("GODLY", True): banner_godly()
        hit("GODLY", "grad_gradient_godly", 5)
        if boosted: unlock("lucky_hour")
        if notifications["GODLY"]: notify("GODLY!", f"You got GODLY! ({get_chance_str('GODLY')})")
    elif roll < 0.00001 * m:
        nothing_streak = 0
        if hit_delays.get("HEAVENLY", True): banner_heavenly()
        hit("HEAVENLY", "heavenly", 5)
        if boosted: unlock("lucky_hour")
        if notifications["HEAVENLY"]: notify("HEAVENLY!", f"You got HEAVENLY! ({get_chance_str('HEAVENLY')})")
    elif roll < 0.0001 * m:
        nothing_streak = 0
        if hit_delays.get("SUPER SUPER GOLD GOLD GOLD", True): banner_ssgold()
        hit("SUPER SUPER GOLD GOLD GOLD", "grad_gradient_ssgold", 5)
        if boosted: unlock("lucky_hour")
        if notifications["SUPER SUPER GOLD GOLD GOLD"]: notify("SUPER SUPER GOLD GOLD GOLD!", f"You got SUPER SUPER GOLD GOLD GOLD! ({get_chance_str('SUPER SUPER GOLD GOLD GOLD')})")
    elif roll < 0.0005 * m:
        nothing_streak = 0
        hit("Something?", "grad_gradient_something", 5)
        if boosted: unlock("lucky_hour")
        if notifications["Something?"]: notify("Something?", f"You got Something?! ({get_chance_str('Something?')})")
    elif roll < 0.0025 * m:
        nothing_streak = 0
        hit("GOLD GOLD GOLD", "rainbow", 5)
        if boosted: unlock("lucky_hour"); unlock("double_lucky")
        if notifications["GOLD GOLD GOLD"]: notify("GOLD GOLD GOLD!", f"You got GOLD GOLD GOLD! ({get_chance_str('GOLD GOLD GOLD')})")
    elif roll < 0.005 * m:
        nothing_streak = 0
        hit("PERFECT HIT!", "grad_gradient_perfect")
        if boosted: unlock("lucky_hour")
        if notifications["PERFECT HIT!"]: notify("PERFECT HIT!", f"You got PERFECT HIT! ({get_chance_str('PERFECT HIT!')})")
    elif roll < 0.01 * m:
        nothing_streak = 0
        hit("IMPOSSIBLE!", "grad_gradient_impossible")
        if boosted: unlock("lucky_hour")
        if notifications["IMPOSSIBLE!"]: notify("IMPOSSIBLE!", f"You got IMPOSSIBLE!! ({get_chance_str('IMPOSSIBLE!')})")
    elif roll < 0.025 * m:
        nothing_streak = 0
        hit("OMEGA HIT!", "omega")
        if boosted: unlock("lucky_hour")
        if notifications["OMEGA HIT!"]: notify("OMEGA HIT!", f"You got OMEGA HIT! ({get_chance_str('OMEGA HIT!')})")
    elif roll < 0.05 * m:
        nothing_streak = 0
        hit("SUPER HIT!", "super_hit")
        if boosted: unlock("lucky_hour")
        if notifications["SUPER HIT!"]: notify("SUPER HIT!", f"You got SUPER HIT! ({get_chance_str('SUPER HIT!')})")
    elif roll < 0.15 * m:
        nothing_streak = 0
        hit("CRITICAL HIT!", "critical")
        if boosted: unlock("lucky_hour")
        if notifications["CRITICAL HIT!"]: notify("CRITICAL HIT!", f"You got CRITICAL HIT! ({get_chance_str('CRITICAL HIT!')})")
    else:
        last_hit = None; combo = 0; oh_no_count += 1; nothing_streak += 1
        if not stats_mode_active:
            print(f"{tc('nothing')}Nothing...{RESET}")

def startup_animation():
    import re
    try:
        cols = os.get_terminal_size().columns
        rows = os.get_terminal_size().lines
    except:
        cols = 80; rows = 24
    R = logo_color if logo_color.startswith("\033") else tc(logo_color)
    logo = [
        "    _   _  ___ _____ _   _ ___ _   _  _  2",
        " | \\ | |/ _ \\_   _| | | |_ _| \\ | || |",
        " |  \\| | | | || | | |_| || ||  \\| || |",
        " | |\\  | |_| || | |  _  || || |\\  ||_|",
        " |_| \\_|\\___/ |_| |_| |_|___|_| \\_|(_)",
    ]
    total_lines = len(logo) + 2
    top_pad = max(0, (rows - total_lines) // 2)
    print(CLEAR_SCREEN, end="")
    print("\n" * top_pad, end="")
    for line in logo:
        pad = " " * max(0, (cols - len(line)) // 2)
        display = ""
        for ch in line:
            display += ch
            print(f"\r{pad}{R}{display}{RESET}", end="", flush=True)
            time.sleep(0.012)
        print()
    msg = "press any key..."
    pad = " " * max(0, (cols - len(msg)) // 2)
    print()
    for i in range(len(msg)):
        print(f"\r{pad}{tc('ui_dim')}{msg[:i+1]}{RESET}", end="", flush=True)
        time.sleep(0.04)
    msvcrt.getch()

print(HIDE_CURSOR, end="", flush=True)
try:
    first_run = True
    while True:
        if first_run:
            if show_startup: startup_animation()
            first_run = False
        title_screen()
        in_menu = False
        return_to_menu.clear()
        print(CLEAR_SCREEN, end="")

        if game_mode == "stats":
            from rich.columns import Columns
            stats_mode_active = True

            def make_stats_panel():
                m = (2.0 if time.time() < luck_boost_until else 1.0) * manual_luck
                nothing_pct = max(0, 100 - min(0.15 * m * 100, 100))
                out = f" Nothing...  {oh_no_count:>7}  ({nothing_pct:.2f}%)\n"
                for name, count in counts.items():
                    pct = get_chance_str(name)
                    out += f" {name:<30} {count:>7}  [{pct}]\n"
                out += f"\n Rolls: {total_rolls}   Combo: {combo}   HS: {high_score}"
                return Panel(Text(out, style="white"), title="STATS", border_style="bright_black")

            with Live(Columns([make_stats_panel(), make_speed_panel()]),
                      console=console, screen=False, refresh_per_second=2) as live:
                live_display = live
                session_start = time.time()
                last_input_time = time.time()
                last_save_time = time.time()
                last_ach_check = time.time()
                while True:
                    now = datetime.now(brisbane)
                    if now.hour == 3 and now.minute == 0: break
                    if return_to_menu.is_set(): break
                    if paused: time.sleep(0.1); continue
                    maybe_crit()
                    live.update(Columns([make_stats_panel(), make_speed_panel()]))
                    if time.time() - last_ach_check >= 2.0:
                        check_achievements()
                        last_ach_check = time.time()
                    if time.time() - last_save_time >= 30.0:
                        save()
                        last_save_time = time.time()
                    time.sleep(1 / speed)
                time_played += time.time() - session_start
                session_start = None
                save()
            stats_mode_active = False
            live_display = None

        else:
            with Live(make_speed_panel(), console=console, screen=False, vertical_overflow="visible", refresh_per_second=2) as live:
                live_display = live
                session_start = time.time()
                last_input_time = time.time()
                last_save_time = time.time()
                last_ach_check = time.time()
                idle_prompted = False
                while True:
                    now = datetime.now(brisbane)
                    if now.hour == 3 and now.minute == 0: break
                    if return_to_menu.is_set(): break
                    if paused: time.sleep(0.1); continue
                    # idle check — 20 mins no input
                    if not idle_prompted and time.time() - last_input_time >= 1200:
                        idle_prompted = True
                        live.stop()
                        print(f"\n{tc('paused')}Are you there?\nPress [S] to confirm{RESET}\n")
                        while True:
                            if msvcrt.kbhit():
                                k = msvcrt.getch()
                                if k in (b's', b'S'):
                                    last_input_time = time.time()
                                    idle_prompted = False
                                    break
                            time.sleep(0.1)
                        live.start()
                        continue
                    maybe_crit()
                    # throttle achievement checks to every 2s
                    if time.time() - last_ach_check >= 2.0:
                        check_achievements()
                        last_ach_check = time.time()
                    # autosave every 30s
                    if time.time() - last_save_time >= 30.0:
                        save()
                        last_save_time = time.time()
                    time.sleep(1 / speed)
                time_played += time.time() - session_start
                session_start = None
                save()
            live_display = None
finally:
    print(SHOW_CURSOR, end="", flush=True)