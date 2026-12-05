from __future__ import annotations
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, time
from enum import Enum
from typing import Optional
import copy

import utils



# ---------- Basic logic ----------

class GoalStatus(Enum):
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELED = "canceled"


class InputMode(Enum):
    PRESET = "preset"
    FREE = "free"
    TIMER = "timer"


@dataclass
class Goal:
    title: str
    description: str
    status: GoalStatus = GoalStatus.IN_PROGRESS
    stats: dict = field(default_factory=dict)
    additional_options: dict = field(default_factory=dict)
    recommended_for: list = field(default_factory=list)
    available_periods: dict = field(default_factory=dict)
    is_system: bool = False
    already_completed: bool = False

    def progress(self) -> float:
        raise NotImplementedError

    def is_complete(self) -> bool:
        return self.progress() >= 1.0

    def cancel(self):
        self.status = GoalStatus.CANCELED

    def refresh_status(self):
        if self.status != GoalStatus.CANCELED:
            self.status = GoalStatus.COMPLETED if self.is_complete() else GoalStatus.IN_PROGRESS



# ---------- Types wrappers ----------

@dataclass
class AmountGoal(Goal):
    target_amount: int = 0
    current_amount: int = 0
    unit: str = ""
    input_mode: InputMode = InputMode.FREE
    step: float = 1.0
    preset_options: list[int] = field(default_factory=list)

    def progress(self) -> float:
        return min(self.current_amount / self.target_amount, 1.0) if self.target_amount else 0.0

    def add_progress(self, value: str):
        self.current_amount += int(value)
        self.refresh_status()


@dataclass
class ActionGoal(Goal):
    done: bool = False

    def progress(self) -> float:
        return 1.0 if self.done else 0.0

    def complete(self):
        self.done = True
        self.refresh_status()


@dataclass
class TimeGoal(Goal):
    target_duration: timedelta = field(default_factory=timedelta)
    accumulated: timedelta = field(default_factory=timedelta)
    input_mode: InputMode = InputMode.FREE
    step: int = 10
    preset_options: list[timedelta] = field(default_factory=list)
    user_defined_target: bool = False
    _timer_start: Optional[datetime] = field(default=None, init=False, repr=False)

    def progress(self) -> float:
        return min(self.accumulated / self.target_duration, 1.0) if self.target_duration else 0.0

    def set_target(self, duration: timedelta):
        if not self.user_defined_target:
            raise ValueError("This goal's target is fixed by its template, not user-settable")
        self.target_duration = duration

    def add_progress(self, duration: str):
        self.accumulated += utils.parse_time_string(duration)
        self.refresh_status()

    def start_timer(self):
        if self.input_mode != InputMode.TIMER:
            raise ValueError("This goal isn't configured for timer input")
        self._timer_start = datetime.now()

    def stop_timer(self):
        if self._timer_start is None:
            raise ValueError("Timer wasn't running")
        self.accumulated += datetime.now() - self._timer_start
        self._timer_start = None
        self.refresh_status()



# ---------- Period wrappers ----------

@dataclass
class DailyGoal:
    goal: Goal
    assigned_time: datetime = field(init=False)
    finish_time: datetime = field(init=False)

    def __post_init__(self):
        today = datetime.now().date()
        self.assigned_time = datetime.combine(today, time.min)
        self.finish_time = datetime.combine(today, time.max)

    def time_left_fraction(self) -> float:
        total = (self.finish_time - self.assigned_time).total_seconds()
        left = (self.finish_time - datetime.now()).total_seconds()
        return max(0.0, min(left / total, 1.0)) if total else 0.0


@dataclass
class WeeklyGoal:
    goal: Goal
    assigned_time: datetime = field(init=False)
    finish_time: datetime = field(init=False)

    def __post_init__(self):
        today = datetime.now().date()
        start = today - timedelta(days=today.weekday())
        end = start + timedelta(days=6)
        self.assigned_time = datetime.combine(start, time.min)
        self.finish_time = datetime.combine(end, time.max)

    def time_left_fraction(self) -> float:
        total = (self.finish_time - self.assigned_time).total_seconds()
        left = (self.finish_time - datetime.now()).total_seconds()
        return max(0.0, min(left / total, 1.0)) if total else 0.0


@dataclass
class MonthlyGoal:
    goal: Goal
    assigned_time: datetime = field(init=False)
    finish_time: datetime = field(init=False)

    def __post_init__(self):
        today = datetime.now().date()
        start = today.replace(day=1)
        next_month = (start.replace(day=28) + timedelta(days=4)).replace(day=1)
        end = next_month - timedelta(days=1)
        self.assigned_time = datetime.combine(start, time.min)
        self.finish_time = datetime.combine(end, time.max)

    def time_left_fraction(self) -> float:
        total = (self.finish_time - self.assigned_time).total_seconds()
        left = (self.finish_time - datetime.now()).total_seconds()
        return max(0.0, min(left / total, 1.0)) if total else 0.0


@dataclass
class CustomGoal:
    goal: Goal
    assigned_time: datetime
    finish_time: datetime

    def time_left_fraction(self) -> float:
        total = (self.finish_time - self.assigned_time).total_seconds()
        left = (self.finish_time - datetime.now()).total_seconds()
        return max(0.0, min(left / total, 1.0)) if total else 0.0



# ---------- Period helpers ----------

PERIODS = ("daily", "weekly", "custom")


def period_name(period_goal):
    return {DailyGoal: "daily", WeeklyGoal: "weekly", MonthlyGoal: "monthly", CustomGoal: "custom"}[type(period_goal)]


def custom_finish_time(days):
    return datetime.combine(date.today() + timedelta(days=days), time.max)


def days_left(period_goal):
    return max((period_goal.finish_time.date() - date.today()).days, 1)



# ---------- Saving progress ----------

def goal_progress_entry(goal):
    common = {
        "status": goal.status.value,
        "already_completed": goal.already_completed,
        "date": date.today().isoformat(),
    }

    if isinstance(goal, ActionGoal):
        return {"type": "action", "completed": goal.done, **common}
    elif isinstance(goal, AmountGoal):
        return {"type": "amount", "current": goal.current_amount, "completed": goal.is_complete(), **common}
    elif isinstance(goal, TimeGoal):
        return {"type": "time", "current": goal.accumulated.total_seconds(), "completed": goal.is_complete(), **common}


def goals_progress_dict(period_goals):
    return {period_goal.goal.title: goal_progress_entry(period_goal.goal) for period_goal in period_goals}


def save_goals_progress(daily, weekly, custom):
    return goals_progress_dict(daily), goals_progress_dict(weekly), goals_progress_dict(custom)


def active_goal_entry(period_goal, period_label):
    return {
        "title": period_goal.goal.title,
        "period": period_label,
        "assigned_time": period_goal.assigned_time.isoformat(),
        "finish_time": period_goal.finish_time.isoformat(),
    }


def save_active_goals_progress(daily, weekly, custom):
    active = {}
    for period_goals, period_label in ((daily, "daily"), (weekly, "weekly"), (custom, "custom")):
        for period_goal in period_goals:
            active[f"{period_label}:{period_goal.goal.title}"] = active_goal_entry(period_goal, period_label)
    return active



# ---------- Loading progress ----------

def find_in_pool(title, action_goals, amount_goals, time_goals):
    for goal in action_goals + amount_goals + time_goals:
        if goal.title == title:
            return goal
    return None


def apply_progress(goal, progress):
    if not progress:
        return
    if isinstance(goal, ActionGoal):
        goal.done = progress.get("completed", False)
    elif isinstance(goal, AmountGoal):
        goal.current_amount = progress.get("current", 0.0)
    elif isinstance(goal, TimeGoal):
        goal.accumulated = timedelta(seconds=progress.get("current", 0))
    goal.status = GoalStatus(progress.get("status", "in_progress"))
    goal.already_completed = progress.get("already_completed", False)


def apply_progress_if_today(goal, progress):
    if progress and progress.get("date") == date.today().isoformat():
        apply_progress(goal, progress)


def restore_period_goal(goal, info, period_class):
    finish_time = datetime.fromisoformat(info["finish_time"])
    if datetime.now() > finish_time:
        reset_progress(goal)
        return period_class(goal=goal)

    wrapped = period_class(goal=goal)
    wrapped.assigned_time = datetime.fromisoformat(info["assigned_time"])
    wrapped.finish_time = finish_time
    return wrapped


def load_goals_progress(active, daily, weekly, custom, action_goals, amount_goals, time_goals, user):
    daily_goals = []
    weekly_goals = []
    custom_goals = []

    for key, info in active.items():
        title = info.get("title", key)     # older saves are keyed by the title alone
        template = find_in_pool(title, action_goals, amount_goals, time_goals)
        if template is None:
            continue  # system goals are handled separately below, never come from the pool

        goal = copy.deepcopy(template)
        period = info["period"]

        if period == "daily":
            apply_progress(goal, daily.get(title))
            daily_goals.append(restore_period_goal(goal, info, DailyGoal))

        elif period == "weekly":
            apply_progress(goal, weekly.get(title))
            weekly_goals.append(restore_period_goal(goal, info, WeeklyGoal))

        elif period == "custom":
            apply_progress(goal, custom.get(title))
            custom_goals.append(CustomGoal(
                goal=goal,
                assigned_time=datetime.fromisoformat(info["assigned_time"]),
                finish_time=datetime.fromisoformat(info["finish_time"]),
            ))

    for system_goal in (make_water_goal(user), make_sleep_goal(user)):
        apply_progress_if_today(system_goal.goal, daily.get(system_goal.goal.title))
        daily_goals.append(system_goal)

    return daily_goals, weekly_goals, custom_goals



# ---------- Resetting ----------

def reset_progress_fields(goal):
    if isinstance(goal, ActionGoal):
        goal.done = False
    elif isinstance(goal, AmountGoal):
        goal.current_amount = 0.0
    elif isinstance(goal, TimeGoal):
        goal.accumulated = timedelta()
    goal.status = GoalStatus.IN_PROGRESS


def reset_progress(goal):
    reset_progress_fields(goal)
    goal.already_completed = False


def check_and_reset_goals(player, user):
    changed = False

    for i, period_goal in enumerate(player.daily_goals):
        if datetime.now() > period_goal.finish_time:
            reset_progress_fields(period_goal.goal)
            refresh_system_goal_target(period_goal.goal, user)
            player.daily_goals[i] = DailyGoal(goal=period_goal.goal)
            changed = True

    for i, period_goal in enumerate(player.weekly_goals):
        if datetime.now() > period_goal.finish_time:
            reset_progress_fields(period_goal.goal)
            player.weekly_goals[i] = WeeklyGoal(goal=period_goal.goal)
            changed = True

    running = [period_goal for period_goal in player.custom_goals if datetime.now() <= period_goal.finish_time]
    if len(running) != len(player.custom_goals):
        player.custom_goals[:] = running   # a custom goal is removed once its finish date passes
        changed = True

    return changed



# ---------- System goals ----------

def make_water_goal(user):
    goal = AmountGoal(
        title="Drinking water",
        description="Water - is the basic component of your life.",
        target_amount=user.initial_water_info(),
        unit="ml",
        step=50,
        is_system=True,
        available_periods={"daily": True, "weekly": False, "custom": False},
        stats={"experience": 30, "creativity": 0, "intelligence": 0, "social": 0, "strength": 0, "mood": 10, "energy": 10, "stress": -5},
    )
    return DailyGoal(goal=goal)


def make_sleep_goal(user):
    goal = TimeGoal(
        title="Sleeping",
        description="Sleep is a key for wellness",
        target_duration=timedelta(minutes=user.sleep_info()["target_minutes"]),
        is_system=True,
        step=900,
        user_defined_target=False,
        available_periods={"daily": True, "weekly": False, "custom": False},
        stats={"experience": 35, "creativity": 0, "intelligence": 0, "social": 0, "strength": 0, "mood": 15, "energy": 50, "stress": -20},
    )
    return DailyGoal(goal=goal)


def refresh_system_goal_target(goal, user):
    if goal.is_system and goal.title == "Drinking water":
        goal.target_amount = user.initial_water_info()
    elif goal.is_system and goal.title == "Sleeping":
        goal.target_duration = timedelta(minutes=user.sleep_info()["target_minutes"])


def refresh_system_goal_targets(player, user):
    for period_goal in player.daily_goals:
        refresh_system_goal_target(period_goal.goal, user)


def find_system_goal(player, title):
    return next((pg.goal for pg in player.daily_goals if pg.goal.is_system and pg.goal.title == title), None)


def update_water_history(history, player):
    water_goal = find_system_goal(player, "Drinking water")
    if water_goal is not None and water_goal.current_amount > 0:
        history[date.today().isoformat()] = water_goal.current_amount
    return history


def update_sleep_history(history, player):
    sleep_goal = find_system_goal(player, "Sleeping")
    if sleep_goal is not None and sleep_goal.accumulated.total_seconds() > 0:
        history[date.today().isoformat()] = sleep_goal.accumulated.total_seconds() / 60
    return history
