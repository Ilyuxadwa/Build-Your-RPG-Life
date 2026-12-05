from datetime import datetime, date, timedelta
import json
import random

from flet import Icons
from packaging.version import Version



# ---------- Config loading ----------

def load_json(path):
    with open(path, encoding="utf-8") as file:
        return json.load(file)


ICONS = load_json("config/icons.json")
WELCOME_MESSAGES = load_json("config/welcome_messages.json")
INITIAL_STATS = load_json("config/initial.json")
LEVELS = load_json("config/levels.json")
ROLES = load_json("config/roles.json")
STATUSES = load_json("config/statuses.json")
SKILLS = load_json("config/skills.json")
PREFERENCES = load_json("config/preferences.json")
REGISTER_FIELDS = load_json("config/register_fields.json")

STAT_KEYS = ["creativity", "intelligence", "social", "strength", "mood", "energy", "stress"]

WEIGHT_MIN = 20.0
WEIGHT_MAX = 300.0

CUSTOM_DAYS_MAX = 365



# ---------- Config lookups ----------

def get_initial_stats():
    return dict(INITIAL_STATS)


def get_roles():
    return ROLES


def get_statuses():
    return STATUSES


def get_available_skills():
    return SKILLS


def get_available_preferences():
    return PREFERENCES


def get_required_exp(level):
    return LEVELS[str(level)]


def get_affinities(status, role, prefs, skills):
    prefs_affinity = {stat: 0 for stat in STAT_KEYS}
    for pref in prefs:
        for stat in STAT_KEYS:
            prefs_affinity[stat] += PREFERENCES[pref]["affinity"][stat]

    skills_affinity = {stat: 0 for stat in STAT_KEYS}
    for skill in skills:
        for stat in STAT_KEYS:
            skills_affinity[stat] += SKILLS[skill]["affinity"][stat]

    roles_multiplier = {stat: ROLES[role][stat] for stat in STAT_KEYS}
    statuses_multiplier = {stat: STATUSES[status][stat] for stat in STAT_KEYS}

    return prefs_affinity, skills_affinity, roles_multiplier, statuses_multiplier


def icon(name):
    icon_key = ICONS.get(name)
    if icon_key is None:
        raise KeyError(f"No icon mapped for '{name}'")
    icon_value = getattr(Icons, icon_key, None)
    if icon_value is None:
        raise AttributeError(f"ft.Icons has no attribute '{icon_key}'")
    return icon_value


def welcome_message(user):
    if user.birthday == date.today():
        return icon("welcome-birthday"), f"Happy birthday, {user.name}!"
    message = random.choice(list(WELCOME_MESSAGES))
    return icon("welcome-" + WELCOME_MESSAGES[message]), message.replace("{name}", user.name)


def check_registration(version):
    if version is None:
        return True
    version = Version(version)
    return any(version < Version(field_version) for field_version in REGISTER_FIELDS)



# ---------- Storage format ----------

def save_dict(value):
    return json.dumps(value)


def get_dict(raw):
    return json.loads(raw) if raw else {}



# ---------- Registration checks ----------

def get_latest():
    return date(date.today().year - 12, date.today().month, date.today().day)


def get_earliest():
    return date(date.today().year - 100, date.today().month, date.today().day)


def nickname_error(nickname):
    if nickname and 3 < len(nickname) < 20:
        return ""
    return "Nickname must be between 3 and 20 characters"


def clean_weight_input(value):
    # Keeps only the first dot and one digit after it
    if value.count(".") > 1:
        first_dot = value.find(".")
        value = value[:first_dot + 1] + value[first_dot + 1:].replace(".", "")
    if "." in value:
        whole, _, fraction = value.partition(".")
        value = whole + "." + fraction[:1]
    return value


def weight_error(value):
    value = value.strip() if value else ""
    try:
        weight = float(value)
    except ValueError:
        return "Please enter a valid weight"
    if not WEIGHT_MIN <= weight <= WEIGHT_MAX:
        return f"Enter a weight between {WEIGHT_MIN:.0f} and {WEIGHT_MAX:.0f} kg"
    return ""



# ---------- Goal input checks ----------

def amount_error(value):
    value = (value or "").strip()
    if not value.isdigit() or int(value) <= 0:
        return "Enter a whole number above 0"
    return ""


def duration_error(value):
    try:
        seconds = parse_time_string((value or "").strip()).total_seconds()
    except ValueError:
        return "Enter a time like 00:30:00"
    return "" if seconds > 0 else "Enter a time above 00:00:00"


def days_error(value):
    value = (value or "").strip()
    if not value.isdigit() or not 1 <= int(value) <= CUSTOM_DAYS_MAX:
        return f"Enter from 1 to {CUSTOM_DAYS_MAX} days"
    return ""



# ---------- Time helpers ----------

def to_seconds(time_str):
    h, m, s = map(int, time_str.split(":"))
    return h * 3600 + m * 60 + s


def seconds_until(finish_time):
    return (finish_time - datetime.now()).total_seconds()


def format_time_left_days(finish_time):
    seconds = seconds_until(finish_time)
    if seconds <= 0:
        return "Time left: 0:00:00:00"

    days, remainder = divmod(int(seconds), 86400)
    hours, remainder = divmod(remainder, 3600)
    minutes, seconds = divmod(remainder, 60)
    return f"Time left: {days}:{hours:02d}:{minutes:02d}:{seconds:02d}"


def format_time_left_hours(finish_time):
    seconds = seconds_until(finish_time)
    if seconds <= 0:
        return "Time left: 0:00:00:00"

    hours, remainder = divmod(int(seconds), 3600)
    minutes, seconds = divmod(remainder, 60)
    return f"Time left: {hours:02d}:{minutes:02d}:{seconds:02d}"


def parse_time_string(duration):
    h, m, s = (int(x) for x in duration.split(":"))
    return timedelta(hours=h, minutes=m, seconds=s)


def format_duration(duration):
    hours, remainder = divmod(int(duration.total_seconds()), 3600)
    minutes, seconds = divmod(remainder, 60)
    return f"{hours:02d}:{minutes:02d}:{seconds:02d}"


def add_time(current_time, max_time, step):
    result = datetime.strptime(current_time, "%H:%M:%S") + timedelta(seconds=step)
    if result > datetime.strptime(max_time, "%H:%M:%S"):
        return current_time
    return result.strftime("%H:%M:%S")


def remove_time(current_time, min_time, step):
    result = datetime.strptime(current_time, "%H:%M:%S") - timedelta(seconds=step)
    if result < datetime.strptime(min_time, "%H:%M:%S"):
        return current_time
    return result.strftime("%H:%M:%S")



# ---------- Math ----------

def clamp(value, min_value=0, max_value=100):
    return max(min_value, min(max_value, value))
