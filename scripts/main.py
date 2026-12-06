from datetime import date, datetime
import copy

import achievements as achievement_rules
import content
import goals
import info
import utils
from goals import AmountGoal, TimeGoal, DailyGoal, WeeklyGoal, CustomGoal
from player import Player
from register_manager import Registration
from tasks import ActionTask, AmountTask
from user import User



# ---------- App context ----------

tasks = {}                  # category -> ... -> task id -> Task, parsed from content/tasks
achievements = {}           # achievement id -> Achievement
achievement_progress = {}   # achievement id -> progress of its task (times, units or minutes)

action_goals = []           # goal templates available for the user's role and status
amount_goals = []
time_goals = []

water_history = {}          # ISO date -> ml drunk
sleep_history = {}          # ISO date -> minutes slept

player = None
registration = Registration()   # filled page by page during registration

current_path = ""           # "category/.../task_id" of the open tasks node, "" is the root
open_goal = None            # period goal shown on the goal page
last_completed = {}         # stat -> change, shown on the completement page



# ---------- Start ----------

async def start(app):
    global tasks, achievements, achievement_progress, player, water_history, sleep_history
    global action_goals, amount_goals, time_goals

    tasks = content.parse_tasks()
    achievements = content.parse_achievements()

    if not await app.load("registered"):
        await app.save("registered", False)
        app.navigate("register_1")
        return
    if utils.check_registration(await app.load("registered_version")):
        app.navigate("register_1")
        return

    water_history = utils.get_dict(await app.load("water_history"))
    sleep_history = utils.get_dict(await app.load("sleep_history"))

    user_data = utils.get_dict(await app.load("reg_data"))
    user = User(user_data["name"], date.fromisoformat(user_data["birthday"]), user_data["role"], user_data["status"],
                user_data["weight"], user_data["height"], user_data["gender"], user_data["lifestyle_activeness"],
                user_data["preferences"], user_data["skills"], water_history, sleep_history)

    saved_achievements = utils.get_dict(await app.load("achievements_progress"))
    achievement_progress = saved_achievements.get("progress", {})
    gained_achievements = saved_achievements.get("completed", [])

    action_goals, amount_goals, time_goals = content.parse_goals(user.role, user.status)
    daily_goals, weekly_goals, custom_goals = goals.load_goals_progress(
        utils.get_dict(await app.load("active_goals")),
        utils.get_dict(await app.load("daily_goals")),
        utils.get_dict(await app.load("weekly_goals")),
        utils.get_dict(await app.load("custom_goals")),
        action_goals, amount_goals, time_goals, user)

    player = Player(user, daily_goals, weekly_goals, custom_goals, gained_achievements)

    if goals.check_and_reset_goals(player, user):
        await save_goals(app)
    goals.refresh_system_goal_targets(player, user)

    player.start(utils.get_dict(await app.load("statistics")) or utils.get_initial_stats())
    app.navigate("main_page")


async def finish_registration(app):
    await app.save("reg_data", utils.save_dict(registration.to_user_data()))
    await app.save("registered", True)
    await app.save("registered_version", info.VERSION)
    await start(app)



# ---------- Tasks navigation ----------

def current_node():
    return content.get_node(current_path, tasks) if current_path else tasks


def open_node(key):
    global current_path
    current_path = f"{current_path}/{key}" if current_path else key


def close_node():
    global current_path
    current_path = "/".join(current_path.split("/")[:-1])



# ---------- Tasks ----------

def complete_task(app, task, value, options):
    global last_completed

    if isinstance(task, ActionTask):
        last_completed = player.action_task(task, options)
    elif isinstance(task, AmountTask):
        last_completed = player.amount_task(task, value, options)
    else:
        last_completed = player.time_task(task, value, options)

    app.page.run_task(check_and_save_achievement, app, current_path, achievement_rules.progress_increment(task, value))
    app.page.run_task(save_stats, app)



# ---------- Goals ----------

def active_goals():
    return player.daily_goals + player.weekly_goals + player.custom_goals


def user_goals():
    return [period_goal for period_goal in active_goals() if not period_goal.goal.is_system]


def goal_templates():
    return {goal.title: goal for goal in action_goals + amount_goals + time_goals}


def complete_goal(app, period_goal, value=""):
    global last_completed

    result = player.complete_goal(period_goal, value)
    app.page.run_task(save_goals, app)
    if result:
        last_completed = result
        app.page.run_task(save_stats, app)
    return result


def free_periods(template):
    taken = {goals.period_name(period_goal) for period_goal in user_goals() if period_goal.goal.title == template.title}
    return [period for period in goals.PERIODS if template.available_periods.get(period) and period not in taken]


def set_goal_target(goal, target):
    if target is None:
        return
    if isinstance(goal, AmountGoal):
        goal.target_amount = int(target)
    elif isinstance(goal, TimeGoal) and goal.user_defined_target:
        goal.target_duration = utils.parse_time_string(target)
    goal.refresh_status()


def add_goal(app, template, period, target=None, days=None):
    goal = copy.deepcopy(template)
    set_goal_target(goal, target)

    if period == "daily":
        player.daily_goals.append(DailyGoal(goal=goal))
    elif period == "weekly":
        player.weekly_goals.append(WeeklyGoal(goal=goal))
    else:
        player.custom_goals.append(CustomGoal(goal=goal, assigned_time=datetime.now(), finish_time=goals.custom_finish_time(int(days))))
    app.page.run_task(save_goals, app)


def edit_goal(app, period_goal, target=None, days=None):
    set_goal_target(period_goal.goal, target)
    if isinstance(period_goal, CustomGoal) and days is not None:
        period_goal.finish_time = goals.custom_finish_time(int(days))
    app.page.run_task(save_goals, app)


def delete_goal(app, period_goal):
    for period_goals in (player.daily_goals, player.weekly_goals, player.custom_goals):
        period_goals[:] = [g for g in period_goals if g is not period_goal]
    app.page.run_task(save_goals, app)



# ---------- Achievements ----------

def achievement_list():
    reached = [(a, True) for key, a in achievements.items() if key in player.achievements]
    unreached = [(a, False) for key, a in achievements.items() if key not in player.achievements]
    return reached + unreached


async def check_and_save_achievement(app, task_ref, increment=1):
    changed = False
    for achievement_id, achievement in achievements.items():
        if achievement.reference_task != task_ref or achievement_id in player.achievements:
            continue

        achievement_progress[achievement_id] = achievement_progress.get(achievement_id, 0) + increment
        changed = True
        if achievement_progress[achievement_id] >= achievement.number:
            player.achievements.append(achievement_id)

    if changed:
        await save_achievements(app)



# ---------- Savers ----------

async def save_stats(app):
    await app.save("statistics", utils.save_dict({
        "exp": player.experience,
        "level": player.level,
        "health": player.health,
        "creativity": player.creativity,
        "intelligence": player.intelligence,
        "social": player.social,
        "strength": player.strength,
        "mood": player.mood,
        "energy": player.energy,
        "stress": player.stress,
    }))


async def save_goals(app):
    daily, weekly, custom = goals.save_goals_progress(player.daily_goals, player.weekly_goals, player.custom_goals)
    active = goals.save_active_goals_progress(player.daily_goals, player.weekly_goals, player.custom_goals)
    goals.update_water_history(water_history, player)
    goals.update_sleep_history(sleep_history, player)

    await app.save("daily_goals", utils.save_dict(daily))
    await app.save("weekly_goals", utils.save_dict(weekly))
    await app.save("custom_goals", utils.save_dict(custom))
    await app.save("active_goals", utils.save_dict(active))
    await app.save("water_history", utils.save_dict(water_history))
    await app.save("sleep_history", utils.save_dict(sleep_history))


async def save_achievements(app):
    await app.save("achievements_progress", utils.save_dict({
        "progress": achievement_progress,
        "completed": player.achievements,
    }))
