from datetime import timedelta
import os

import utils
from achievements import Achievement
from goals import ActionGoal, AmountGoal, TimeGoal, InputMode
from tasks import ActionTask, AmountTask, TimeTask



TASKS_DIR = "content/tasks"
ACHIEVEMENTS_DIR = "content/achievements"
GOALS_DIR = "content/goals"



# ---------- Tasks ----------

def parse_task_file(path):
    data = utils.load_json(path)

    common = {
        "title": data["title"],
        "description": data["description"],
        "cooldown_type": data["cooldown_type"],
        "cooldown": data["cooldown"],
        "available_for": data["available_for"],
        "recommended_for": data["recommended_for"],
        "additional_options_type": data["additional_options_type"],
        "additional_options_select": data["additional_options_select"],
        "additional_options": data["additional_options"],
    }

    task_type = data["type"]
    if task_type == "action":
        task = ActionTask(**common, stats=data["stats"])
    elif task_type == "amount":
        task = AmountTask(
            **common,
            units=data["units"],
            amount_input_mode=data["amount_input_mode"],
            min=data["min"],
            max=data["max"],
            step=data.get("step", 1),
            amount_inputs_multipliers=data["amount_inputs_multipliers"],
        )
    elif task_type == "time":
        task = TimeTask(
            **common,
            time_input=data["time_input"],
            min=data["min"],
            max=data["max"],
            step=data.get("step", 10),
            time_inputs_multipliers=data["time_inputs_multipliers"],
        )
    else:
        raise ValueError(f"Unknown task type: {task_type}")

    return data["id"], task


def parse_tasks(path=TASKS_DIR):
    parsed = {}
    for name in os.listdir(path):
        full_path = os.path.join(path, name)
        if os.path.isdir(full_path):
            parsed[name] = parse_tasks(full_path)
        elif name.endswith(".json"):
            task_id, task = parse_task_file(full_path)
            parsed[task_id] = task
    return parsed


def get_node(path, tasks):
    node = tasks
    for part in path.split("/"):
        node = node[part]
    return node



# ---------- Achievements ----------

def parse_achievement_file(path):
    data = utils.load_json(path)
    achievement = Achievement(
        message=data["message"],
        task=data["task"],
        number=data["number"],
        reference_task=data["ref_task"],
    )
    return data["id"], achievement


def parse_achievements(path=ACHIEVEMENTS_DIR):
    parsed = {}
    for name in os.listdir(path):
        if name.endswith(".json"):
            achievement_id, achievement = parse_achievement_file(os.path.join(path, name))
            parsed[achievement_id] = achievement
    return parsed



# ---------- Goals ----------

def is_available_for(raw_data, role, status):
    return role in raw_data["available_for"] and status in raw_data["available_for"]


def available_periods_dict(raw_data):
    return {
        "daily": raw_data.get("is_daily", False),
        "weekly": raw_data.get("is_weekly", False),
        "custom": raw_data.get("is_custom", False),
    }


def parse_input_mode(raw_value):
    normalized = raw_value.strip().lower()
    if normalized in ("free", "freeform", "free_form", "manual"):
        return InputMode.FREE
    if normalized in ("preset", "presets", "fixed", "options"):
        return InputMode.PRESET
    if normalized in ("timer", "stopwatch"):
        return InputMode.TIMER
    raise ValueError(f"Unknown input_mode value: {raw_value!r}")


def goal_files(kind, role, status):
    folder = os.path.join(GOALS_DIR, kind)
    for name in os.listdir(folder):
        raw_data = utils.load_json(os.path.join(folder, name))
        if is_available_for(raw_data, role, status):
            yield raw_data


def common_goal_fields(raw_data):
    return {
        "title": raw_data["title"],
        "description": raw_data["description"],
        "stats": raw_data.get("stats", {}),
        "additional_options": raw_data.get("additional_options", {}),
        "recommended_for": raw_data.get("recommended_for", []),
        "available_periods": available_periods_dict(raw_data),
    }


def parse_goals(role, status):
    action_goals = [ActionGoal(**common_goal_fields(raw_data)) for raw_data in goal_files("action", role, status)]

    amount_goals = [AmountGoal(
        **common_goal_fields(raw_data),
        target_amount=raw_data["target"],
        unit=raw_data.get("units", ""),
        input_mode=parse_input_mode(raw_data["input_mode"]),
        step=raw_data.get("step", 1),
        preset_options=raw_data.get("input_options", []),
    ) for raw_data in goal_files("amount", role, status)]

    time_goals = []
    for raw_data in goal_files("time", role, status):
        user_defined_target = raw_data["target"] == "free"
        time_goals.append(TimeGoal(
            **common_goal_fields(raw_data),
            target_duration=timedelta() if user_defined_target else utils.parse_time_string(raw_data["target"]),
            user_defined_target=user_defined_target,
            input_mode=parse_input_mode(raw_data["input_mode"]),
            step=raw_data.get("step", 10),
            preset_options=raw_data.get("input_options", []),
        ))

    return action_goals, amount_goals, time_goals
