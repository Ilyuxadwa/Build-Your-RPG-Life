from datetime import datetime, time
import asyncio

import flet as ft
from unified_ui import App, tools

import info
import main
import utils
from goals import ActionGoal, AmountGoal, TimeGoal, DailyGoal, WeeklyGoal, GoalStatus
from tasks import Task, ActionTask, AmountTask, TimeTask



ROUNDED = ft.RoundedRectangleBorder(radius=10)
GOAL_TARGET_STEP = 900      # seconds added or removed by the time target buttons in the goal dialog

ui_state = {
    "goal_timers": [],          # (period goal, Text) on the main page, refreshed every second
    "timers_running": False,    # the refresh loop is started only once
}



# ---------- Shared helpers ----------

def button_colors(app, kind):
    return {
        "main": (app.theme.button, app.theme.primary),
        "additional": (app.theme.button_additional, app.theme.secondary),
        "ok": (app.theme.ok_button, app.theme.background),
        "cancel": (app.theme.cancel_button, app.theme.background),
    }[kind]


def text_button(app, kind, text, w=None, font_size=16, icon=None, on_click=None, rounded=False, **kwargs):
    builders = {"main": tools.main_button, "additional": tools.additional_button, "ok": tools.ok_button, "cancel": tools.cancel_button}
    if rounded:
        kwargs["style"] = ft.ButtonStyle(shape=ROUNDED)
    return builders[kind](app, text, w=w, font_size=font_size, icon=icon, on_click=on_click, **kwargs)


def set_button_kind(app, button, kind):
    bgcolor, color = button_colors(app, kind)
    button.bgcolor = bgcolor
    button.color = color
    if isinstance(button.content, ft.Text):
        button.content.color = color
    if isinstance(button.icon, ft.Icon):
        button.icon.color = color


def set_enabled(app, button, enabled):
    button.disabled = not enabled
    set_button_kind(app, button, "main" if enabled else "additional")


def tile_button(app, content, kind, w, h, on_click):
    # w and h are both percents of the body width, so tiles keep their shape
    return ft.Button(
        content=content,
        bgcolor=button_colors(app, kind)[0],
        style=ft.ButtonStyle(shape=ROUNDED),
        width=tools.adapt_width(app, w),
        height=tools.adapt_width(app, h),
        on_click=on_click)


def wide_button(app, kind, text, on_click):
    button = text_button(app, kind, text, w=60, font_size=28, rounded=True, on_click=on_click)
    button.height = tools.adapt_width(app, 8)
    return app.alignment("rcenter", button, w=100)


def icon_button(app, icon, kind, on_click, w=None, h=None):
    bgcolor, color = button_colors(app, kind)
    side = tools.adapt_width(app, w) if w is not None else tools.adapt_height(app, h)
    return ft.IconButton(icon, bgcolor=bgcolor, icon_color=color, icon_size=side * 0.5, width=side, height=side, padding=5,
                         style=ft.ButtonStyle(shape=ROUNDED), on_click=on_click)


def back_button(app, on_click):
    return app.alignment("rstart", icon_button(app, ft.Icons.ARROW_BACK_ROUNDED, "main", on_click, h=10))


def colored_text(app, value, color, font_size):
    return ft.Text(value, color=color, size=tools.adapt_font(app, font_size), font_family=app.theme.font_family)


def card(app, content, w, h, bgcolor=None):
    return ft.Container(
        content=content,
        bgcolor=bgcolor or app.theme.additional_color,
        border_radius=10,
        padding=tools.adapt_width(app, 5),
        width=tools.adapt_width(app, w),
        height=tools.adapt_height(app, h))


def page_column(app, *controls, **kwargs):
    return app.alignment("cstart", *controls, w=100, spacing=tools.adapt_width(app, 4), **kwargs)


def grid_rows(app, buttons, per_row=3):
    return [app.alignment("rcenter", *buttons[i:i + per_row], spacing=tools.adapt_width(app, 4))
            for i in range(0, len(buttons), per_row)]


def detail_header(app, on_back, title, description):
    return [
        back_button(app, on_back),
        app.alignment("rcenter", tools.primary_text(app, title, 48)),
        app.alignment("rcenter", card(app, tools.secondary_text(app, description, 22), w=90, h=20, bgcolor=app.theme.entry)),
    ]



# ---------- Steppers ----------

def stepper_entry(app, value, **kwargs):
    entry = tools.entry(app, w=20, font_size=24, value=str(value), **kwargs)
    entry.height = tools.adapt_width(app, 8)
    return entry


def stepper_row(app, entry, on_decrease, on_increase):
    return app.alignment("rcenter",
        icon_button(app, utils.icon("controls_decrease"), "cancel", on_decrease, w=8),
        entry,
        icon_button(app, utils.icon("controls_increase"), "ok", on_increase, w=8),
        expand=True)


def increase_value(entry, kind, step, maximum=None):
    if kind == "amount":
        if maximum is None or int(entry.value) < maximum:
            entry.value = str(int(entry.value) + step)
    elif kind == "time":
        entry.value = utils.add_time(entry.value, maximum if maximum is not None else "12:00:00", step)


def decrease_value(entry, kind, step, minimum=0):
    if kind == "amount":
        if int(entry.value) > minimum:
            entry.value = str(int(entry.value) - step)
    elif kind == "time":
        entry.value = utils.remove_time(entry.value, minimum if minimum else "00:00:00", step)



# ---------- Dialog builders ----------

def achievements_dialog(app):
    def achievement_card(achievement, reached):
        text = tools.primary_text if reached else tools.secondary_text
        return ft.Container(
            content=app.alignment("cstart",
                text(app, achievement.message, 24),
                text(app, achievement.task.replace("{number}", str(achievement.number)), 18)),
            bgcolor=app.theme.entry if reached else app.theme.additional_color,
            border_radius=10,
            padding=10,
            width=tools.adapt_width(app, 50))

    cards = [achievement_card(achievement, reached) for achievement, reached in main.achievement_list()]
    return tools.dialog(app,
        title="Achievements",
        content=app.alignment("cstart", *cards, spacing=tools.adapt_width(app, 4), expand=True),
        actions=[text_button(app, "ok", "Okay", font_size=14, on_click=lambda: app.page.pop_dialog())],
        font_size=26,
        modal=True)



# ---------- Main pages ----------

def loading_ui(app):
    app.add_element(app.alignment("rcenter", tools.primary_text(app, "Build your life today!", 80), w=100, expand=True))
    app.add_element(app.alignment("rcenter", tools.secondary_text(app, "We are preparing everything to begin your adventure...", 18), w=100, expand=True))


def completement_ui(app):
    results = []
    for stat, change in main.last_completed.items():
        if change > 0:
            results.append(colored_text(app, f"{stat}: +{change}", app.theme.ok_button, 18))
        elif change < 0:
            results.append(colored_text(app, f"{stat}: {change}", app.theme.cancel_button, 18))

    app.add_element(app.alignment("rcenter", tools.primary_text(app, "Task completed", 32), w=100))
    app.add_element(app.alignment("cstart", *results, w=100, h=65, spacing=tools.adapt_width(app, 4)))
    app.add_element(wide_button(app, "ok", "Done", lambda: app.navigate("main_page")))


def main_ui(app):
    player = main.player

    def to_tasks():
        main.current_path = ""
        app.navigate("tasks_navigation_page")

    level_stat = app.alignment("rstart",
        ft.Button(
            content=tools.primary_text(app, str(player.level), 50),
            bgcolor=app.theme.additional_color,
            style=ft.ButtonStyle(shape=ft.CircleBorder(), side=ft.BorderSide(5, color=app.theme.ok_button), alignment=ft.Alignment.CENTER)),
        ft.Column(alignment=ft.MainAxisAlignment.END, horizontal_alignment=ft.CrossAxisAlignment.END, controls=[
            tools.progress_bar(app, w=35, h=6, value=player.experience / utils.get_required_exp(player.level + 1)),
            tools.primary_text(app, f"{round(player.experience)}/{utils.get_required_exp(player.level + 1)} exp", 12)]))

    health_stat = app.alignment("rstart",
        ft.Icon(utils.icon("health-stat"), color=app.theme.ok_button, size=tools.adapt_width(app, 6)),
        tools.progress_bar(app, w=25, h=5, value=player.health / 100),
        tools.primary_text(app, str(player.health), 28))

    player_card = ft.Container(
        content=app.alignment("cspace_evenly",
            app.alignment("rcenter", level_stat, health_stat, spacing=tools.adapt_width(app, 15)),
            app.alignment("rspace_between",
                stat_element(app, "creativity", player.creativity),
                stat_element(app, "intelligence", player.intelligence),
                stat_element(app, "social", player.social),
                stat_element(app, "strength", player.strength),
                w=85),
            app.alignment("rspace_between",
                stat_element(app, "energy", player.energy),
                stat_element(app, "mood", player.mood),
                stat_element(app, "stress", player.stress),
                w=85),
            h=25),
        bgcolor=app.theme.additional_color,
        border_radius=10,
        width=tools.adapt_width(app, 92),
        height=tools.adapt_height(app, 40))

    welcome_icon, welcome_text = utils.welcome_message(player.user)
    ui_state["goal_timers"].clear()

    app.add_element(page_column(app,
        app.alignment("rstart",
            ft.Icon(welcome_icon, color=app.theme.primary, size=tools.adapt_width(app, 5)),
            tools.primary_text(app, welcome_text, 40, bold=True)),
        player_card,
        tile_button(app, icon_tile_content(app, "tasks", "Proceed to tasks", 15, 40), "main", 92, 25, to_tasks),
        *[goal_card(app, period_goal) for period_goal in main.active_goals()],
        tile_button(app, icon_tile_content(app, "goals", "Goals configuration", 15, 40), "additional", 92, 25,
                    lambda: app.navigate("goals_configuration_page")),
        expand=True))

    if not ui_state["timers_running"]:
        ui_state["timers_running"] = True
        app.page.run_task(goal_timers_loop, app)


def stat_element(app, name, value):
    return app.alignment("rstart",
        ft.Icon(utils.icon(name + "-stat"), color=app.theme.primary, size=tools.adapt_width(app, 5)),
        tools.primary_text(app, name.capitalize() + ":", 18),
        tools.primary_text(app, str(round(value)), 24, bold=True, italic=True))


def icon_tile_content(app, icon_name, text, icon_size, font_size):
    return app.alignment("ccenter",
        ft.Icon(utils.icon(icon_name), color=app.theme.secondary, size=tools.adapt_width(app, icon_size)),
        tools.secondary_text(app, text, font_size, bold=True))


def goal_card(app, period_goal):
    goal = period_goal.goal

    def open_goal():
        main.open_goal = period_goal
        app.navigate("goal_page")

    time_left = tools.primary_text(app, time_left_text(period_goal), 35, bold=True)
    ui_state["goal_timers"].append((period_goal, time_left))

    if goal.status == GoalStatus.IN_PROGRESS or goal.is_system:
        control = text_button(app, "ok", "Proceed to goal", w=30, h=15, font_size=32, on_click=open_goal)
    else:
        control = colored_text(app, "Completed", app.theme.ok_button, 16)

    rows = [
        app.alignment("rspace_between", tools.primary_text(app, goal.title, 40), time_left, w=80),
        app.alignment("rstart", tools.secondary_text(app, goal.description, 20)),
    ]
    if isinstance(goal, ActionGoal):
        rows.append(app.alignment("rend", control, w=80))
    else:
        if isinstance(goal, AmountGoal):
            progress_text = tools.secondary_text(app, f"{goal.current_amount}/{goal.target_amount} {goal.unit}", 20)
        else:
            progress_text = tools.secondary_text(app, f"{goal.accumulated}/{goal.target_duration}", 30)
        rows.append(app.alignment("rspace_between",
            ft.Column(alignment=ft.MainAxisAlignment.START, horizontal_alignment=ft.CrossAxisAlignment.END, controls=[
                tools.progress_bar(app, w=50, h=7, value=goal.progress()),
                progress_text]),
            control))

    return card(app, app.alignment("cstart", *rows), w=90, h=40)


def time_left_text(period_goal):
    if isinstance(period_goal, DailyGoal):
        return utils.format_time_left_hours(period_goal.finish_time)
    return utils.format_time_left_days(period_goal.finish_time)


async def goal_timers_loop(app):
    while True:
        if app.current_page == "main_page":
            for period_goal, text in ui_state["goal_timers"]:
                text.value = time_left_text(period_goal)
                text.update()
        await asyncio.sleep(1)



# ---------- Register pages ----------

def register_page_1_ui(app):
    registration = main.registration

    def check():
        nickname_message.value = utils.nickname_error(nickname.value)
        date_message.value = f"Your birthday is: {date_picker.value.astimezone():%Y-%m-%d}" if date_picker.value else "Please select your birthday"
        set_enabled(app, next_step, not nickname_message.value and date_picker.value and role.value and status.value)

    def next_page():
        registration.set_personal_info(nickname.value, date_picker.value, role.value, status.value)
        app.navigate("register_2")

    nickname = tools.entry(app, "Nickname", font_size=14, hint_text="How can we call you?", value=registration.name, on_change=lambda: check())
    nickname_message = tools.secondary_text(app, "", 12)

    date_picker = ft.DatePicker(last_date=utils.get_latest(), first_date=utils.get_earliest(), value=registration.birthday, on_change=lambda: check())
    date_message = tools.secondary_text(app, "", 12)

    role = tools.dropdown(app, list(utils.get_roles()), label="Role", font_size=12, value=registration.role or None, on_select=lambda: check())
    status = tools.dropdown(app, list(utils.get_statuses()), label="Status", font_size=12, value=registration.status or None, on_select=lambda: check())

    next_step = text_button(app, "additional", "Continue", w=40, font_size=14, icon=utils.icon("continue_1"), disabled=True, on_click=next_page)

    app.add_element(app.alignment("cspace_between",
        app.alignment("rcenter", tools.primary_text(app, "Hi! To begin using this app\nwe need to meet you!", 24, text_align=ft.TextAlign.CENTER)),
        app.alignment("rcenter", app.alignment("ccenter", nickname, nickname_message)),
        app.alignment("rcenter", app.alignment("ccenter",
            text_button(app, "main", "Select your birthday", font_size=14, icon=utils.icon("birthday"), on_click=lambda: app.open_dialog(date_picker)),
            date_message)),
        app.alignment("rcenter", role),
        app.alignment("rcenter", status),
        app.alignment("rcenter", next_step),
        w=100))

    check()


def register_page_2_ui(app):
    registration = main.registration

    def on_weight_change():
        cleaned = utils.clean_weight_input(weight.value)
        if cleaned != weight.value:
            weight.value = cleaned
            weight.update()
        check()

    def check():
        height_value.value = f"{int(height.value)} cm"
        weight_message.value = utils.weight_error(weight.value)
        gender_message.value = "" if gender.value or weight_message.value else "Please select a gender"
        set_enabled(app, next_step, not weight_message.value and not gender_message.value)

    def next_page():
        registration.set_body_info(height.value, weight.value, gender.value)
        app.navigate("register_3")

    height_value = tools.secondary_text(app, "100 cm", 16, width=tools.adapt_width(app, 10), text_align=ft.TextAlign.END)
    height = tools.slider(app, min=100, max=200, divisions=100, value=100, label="Height", on_change=lambda: check())
    weight = tools.entry(app, "Your weight (in kg)", font_size=14, hint_text="50.0", suffix="kg",
                         input_filter=ft.InputFilter(allow=True, regex_string=r"^[0-9.]*$", replacement_string=""),
                         keyboard_type=ft.KeyboardType.NUMBER, on_change=lambda: on_weight_change())
    weight_message = tools.secondary_text(app, "", 12)
    gender = tools.radio_group(app,
        tools.radio(app, "Male", "male", w=10, font_size=12),
        tools.radio(app, "Female", "female", w=10, font_size=12),
        on_change=lambda: check())
    gender_message = tools.secondary_text(app, "", 12)
    next_step = text_button(app, "additional", "Continue", w=40, font_size=14, icon=utils.icon("continue_2"), disabled=True, on_click=next_page)

    if registration.has_body_info():
        height.value = registration.height
        weight.value = str(registration.weight)
        gender.value = registration.gender

    app.add_element(app.alignment("cspace_between",
        app.alignment("rcenter", tools.primary_text(app, "Nice! Now we need to get information for\nsetting up individual goals...", 24, text_align=ft.TextAlign.CENTER)),
        app.alignment("rcenter", tools.primary_text(app, "Your height (in cm)", 16)),
        app.alignment("rcenter", height_value, height),
        app.alignment("rcenter", app.alignment("ccenter", weight, weight_message)),
        app.alignment("rcenter", app.alignment("ccenter", gender, gender_message)),
        app.alignment("rcenter", next_step),
        app.alignment("rspace_between", icon_button(app, utils.icon("return"), "additional", lambda: app.navigate("register_1"), h=8)),
        w=100))

    check()


def register_page_3_ui(app):
    chosen_preferences = []
    chosen_skills = []

    def toggle(e, chosen, name):
        if name in chosen:
            chosen.remove(name)
            set_button_kind(app, e.control, "additional")
        else:
            chosen.append(name)
            set_button_kind(app, e.control, "main")
        check()

    def choice_list(names, chosen):
        buttons = [text_button(app, "additional", name, font_size=12, on_click=lambda e, n=name: toggle(e, chosen, n)) for name in names]
        return ft.Container(
            bgcolor=app.theme.additional_color,
            border_radius=10,
            width=tools.adapt_width(app, 60),
            height=tools.adapt_height(app, 20),
            padding=10,
            content=ft.Column(scroll=ft.ScrollMode.AUTO, spacing=10, controls=[ft.Row(controls=buttons, wrap=True, spacing=10, run_spacing=10)]))

    def check():
        activity_value.value = f"{int(activity.value)}%"
        set_enabled(app, next_step, len(chosen_preferences) >= 3 and len(chosen_skills) >= 3 and terms.value and data_agreement.value)

    def next_page():
        main.registration.set_lifestyle(int(activity.value), chosen_preferences, chosen_skills)
        app.page.run_task(main.finish_registration, app)

    activity_value = tools.secondary_text(app, "0%", 16, width=tools.adapt_width(app, 10), text_align=ft.TextAlign.END)
    activity = tools.slider(app, min=0, max=100, divisions=100, value=0, label="Activity", on_change=lambda: check())
    terms = tools.checkbox(app, "I agree to the terms and conditions", font_size=12, on_change=lambda: check())
    data_agreement = tools.checkbox(app, "I allow to use my data", font_size=12, on_change=lambda: check())
    next_step = text_button(app, "additional", "Finish", w=40, font_size=14, icon=utils.icon("finish"), disabled=True, on_click=next_page)

    app.add_element(app.alignment("cspace_between",
        app.alignment("rcenter", tools.primary_text(app, "The last, but not least...\n We also need to know more about your skills, preferences and so on...!", 24, text_align=ft.TextAlign.CENTER)),
        app.alignment("rcenter", tools.primary_text(app, "How can you evaluate your activeness during last month?", 16)),
        app.alignment("rcenter", activity_value, activity),
        app.alignment("rcenter", tools.primary_text(app, "Select your preferences (at least 3)", 16)),
        app.alignment("rcenter", choice_list(utils.get_available_preferences(), chosen_preferences)),
        app.alignment("rcenter", tools.primary_text(app, "Select your skills (at least 3)", 16)),
        app.alignment("rcenter", choice_list(utils.get_available_skills(), chosen_skills)),
        app.alignment("rcenter", terms),
        app.alignment("rcenter", data_agreement),
        app.alignment("rcenter", next_step),
        app.alignment("rspace_between", icon_button(app, utils.icon("return"), "additional", lambda: app.navigate("register_2"), h=8)),
        w=100))

    check()



# ---------- Goal pages ----------

def goal_ui(app):
    period_goal = main.open_goal
    goal = period_goal.goal

    def page_back():
        main.open_goal = None
        app.navigate("main_page")

    def complete():
        value = "" if isinstance(goal, ActionGoal) else entry.value
        if main.complete_goal(app, period_goal, value):
            app.navigate("completement_page")
        else:
            app.navigate("main_page")

    if isinstance(goal, ActionGoal):
        completion = wide_button(app, "ok", "Complete", complete)
    else:
        if isinstance(goal, AmountGoal):
            kind = "amount"
            entry = stepper_entry(app, 0, keyboard_type=ft.KeyboardType.NUMBER, suffix=goal.unit)
        elif isinstance(goal, TimeGoal):
            kind = "time"
            entry = stepper_entry(app, "00:00:00")
        else:
            raise ValueError("Invalid goal")
        completion = app.alignment("cstart",
            stepper_row(app, entry,
                lambda: decrease_value(entry, kind, goal.step),
                lambda: increase_value(entry, kind, goal.step)),
            wide_button(app, "ok", "Complete", complete))

    app.add_element(app.alignment("cstart", *detail_header(app, page_back, goal.title, goal.description), completion))


def goals_config_ui(app):
    templates = main.goal_templates()
    state = {
        "mode": None,           # "create" or "edit"
        "template": None,       # goal chosen in the create dropdown, or the edited goal
        "period_goal": None,    # edited period goal
        "period": None,         # "daily", "weekly" or "custom" when creating
        "target_value": None,   # amount target typed by the user
        "target_entry": None,   # time target entry
        "custom_finish": None,  # finish datetime of a custom goal
    }

    active_column = ft.Column()
    dialog_body = ft.Column()
    dialog = tools.dialog(app, title="Goal", content=dialog_body, font_size=14)

    def goal_period_label(period_goal):
        if isinstance(period_goal, DailyGoal):
            return "Daily"
        if isinstance(period_goal, WeeklyGoal):
            return "Weekly"
        return "Ends on " + period_goal.finish_time.strftime("%m-%d %H:%M:%S")

    def user_goal_card(period_goal):
        goal = period_goal.goal
        header = [tools.secondary_text(app, goal_period_label(period_goal), 18), tools.primary_text(app, goal.title, 36)]
        buttons = [text_button(app, "cancel", "Delete", font_size=22, on_click=lambda e, pg=period_goal: delete_goal(pg))]
        if not isinstance(goal, ActionGoal):
            target = goal.target_amount if isinstance(goal, AmountGoal) else goal.target_duration
            header.append(tools.secondary_text(app, str(target), 18))
            buttons.insert(0, text_button(app, "additional", "Edit", font_size=22, on_click=lambda e, pg=period_goal: open_edit_dialog(pg)))

        return card(app, app.alignment("cspace_between",
            app.alignment("rcenter", *header, w=80),
            app.alignment("rstart", tools.secondary_text(app, goal.description, 24), w=80),
            app.alignment("rspace_evenly", *buttons, w=80),
            w=80, h=40), w=90, h=40)

    def rebuild_active_column(push_update=True):
        active_column.controls = [user_goal_card(period_goal) for period_goal in main.user_goals()]
        if push_update:
            active_column.update()

    def delete_goal(period_goal):
        main.delete_goal(app, period_goal)
        rebuild_active_column()

    def select_period(period):
        state["period"] = period
        rebuild_dialog_body()

    def select_template(title):
        state.update(template=templates.get(title), period=None, target_value=None, target_entry=None, custom_finish=None)
        rebuild_dialog_body()

    def on_target_change(e):
        try:
            state["target_value"] = float(e.control.value)
        except ValueError:
            state["target_value"] = None

    def on_custom_date_change(e):
        state["custom_finish"] = datetime.combine(e.control.value.astimezone().date(), time.max)

    def change_target_time(change):
        entry = state["target_entry"]
        if change > 0:
            entry.value = utils.add_time(entry.value, "23:45:00", change)
        else:
            entry.value = utils.remove_time(entry.value, "00:00:00", -change)
        entry.update()

    def rebuild_dialog_body():
        controls = []
        goal = state["template"]

        if state["mode"] == "create":
            controls.append(tools.dropdown(app, list(templates), label="Select a goal", font_size=14,
                                           value=goal.title if goal else None, on_select=lambda e: select_template(e.control.value)))

        if goal is not None:
            if state["mode"] == "create":
                periods = [period for period in ("daily", "weekly", "custom") if goal.available_periods.get(period)]
                controls.append(app.alignment("rstart", *[
                    text_button(app, "main" if state["period"] == period else "additional", period.capitalize(), font_size=14,
                                on_click=lambda e, p=period: select_period(p))
                    for period in periods], w=100))
                period = state["period"]
            else:
                period = type(state["period_goal"]).__name__.replace("Goal", "").lower()

            if period == "custom":
                date_picker = ft.DatePicker(on_change=on_custom_date_change)
                controls.append(text_button(app, "main", "Pick finish date", font_size=14, on_click=lambda: app.open_dialog(date_picker)))

            if isinstance(goal, AmountGoal):
                controls.append(tools.entry(app, f"Target amount ({goal.unit})", font_size=14, value=str(goal.target_amount), on_change=on_target_change))

            elif isinstance(goal, TimeGoal) and goal.user_defined_target:
                if state["target_entry"] is None:
                    initial = str(goal.target_duration) if goal.target_duration else "00:00:00"
                    state["target_entry"] = tools.entry(app, w=20, font_size=14, value=initial)
                controls.append(app.alignment("rcenter",
                    icon_button(app, utils.icon("controls_decrease"), "cancel", lambda: change_target_time(-GOAL_TARGET_STEP), w=6),
                    state["target_entry"],
                    icon_button(app, utils.icon("controls_increase"), "ok", lambda: change_target_time(GOAL_TARGET_STEP), w=6)))

        dialog_body.controls = controls
        dialog.title = tools.primary_text(app, "Create goal" if state["mode"] == "create" else "Edit goal", 26, bold=True)
        dialog.actions = [
            text_button(app, "cancel", "Cancel", font_size=14, on_click=lambda: app.page.pop_dialog()),
            text_button(app, "ok", "Save", font_size=14, on_click=lambda: confirm_dialog())]
        try:
            dialog.update()
        except Exception:
            pass    # the dialog is not open yet, it is drawn when opened

    def open_create_dialog():
        state.update(mode="create", template=None, period_goal=None, period=None, target_value=None, target_entry=None, custom_finish=None)
        rebuild_dialog_body()
        app.open_dialog(dialog)

    def open_edit_dialog(period_goal):
        state.update(mode="edit", template=period_goal.goal, period_goal=period_goal, period=None, target_value=None, target_entry=None, custom_finish=None)
        rebuild_dialog_body()
        app.open_dialog(dialog)

    def confirm_dialog():
        goal = state["template"]
        if isinstance(goal, AmountGoal):
            target = state["target_value"]
        elif state["target_entry"] is not None:
            target = state["target_entry"].value
        else:
            target = None

        if state["mode"] == "create":
            main.add_goal(app, goal, state["period"], target, state["custom_finish"])
        else:
            main.edit_goal(app, state["period_goal"], target, state["custom_finish"])
        app.page.pop_dialog()
        rebuild_active_column()

    rebuild_active_column(push_update=False)
    app.add_element(app.alignment("cstart",
        back_button(app, lambda: app.navigate("main_page")),
        active_column,
        text_button(app, "ok", "Create goal", font_size=14, on_click=open_create_dialog),
        w=100))



# ---------- Task pages ----------

def task_ui(app):
    task = main.current_node()
    selected_options = []
    option_buttons = {}

    def page_back():
        main.close_node()
        app.navigate("tasks_navigation_page")

    def on_option_tap(key):
        if task.additional_options_select != "multiple":
            for previous in selected_options:
                set_button_kind(app, option_buttons[previous], "additional")
            selected_options.clear()
        if key in selected_options:
            selected_options.remove(key)
            set_button_kind(app, option_buttons[key], "additional")
        else:
            selected_options.append(key)
            set_button_kind(app, option_buttons[key], "main")

    def complete(value=None):
        main.complete_task(app, task, value, selected_options)
        app.navigate("completement_page")

    def preset_rows(keys, unit_for_key):
        buttons = []
        for key in keys:
            content = colored_text(app, f"{key.capitalize()} {unit_for_key(key)}".strip(), app.theme.background, 32)
            buttons.append(tile_button(app, content, "ok", 20, 20, lambda e, k=key: complete(k)))
        return app.alignment("cstart", *grid_rows(app, buttons), w=100, spacing=tools.adapt_width(app, 4), expand=True)

    for key in task.additional_options:
        option_buttons[key] = tile_button(app, tools.secondary_text(app, key.capitalize(), 50, bold=True), "additional", 30, 30,
                                          lambda e, k=key: on_option_tap(k))

    if isinstance(task, ActionTask):
        completion = wide_button(app, "ok", "Complete", lambda: complete())

    elif isinstance(task, AmountTask):
        if task.amount_input_mode == "preset":
            completion = preset_rows(list(task.amount_inputs_multipliers), lambda key: task_unit(task, plural=key != "1"))
        else:
            entry = stepper_entry(app, task.min, keyboard_type=ft.KeyboardType.NUMBER, suffix=task_unit(task, plural=True))
            completion = app.alignment("cstart",
                stepper_row(app, entry,
                    lambda: decrease_value(entry, "amount", task.step, minimum=task.min),
                    lambda: increase_value(entry, "amount", task.step, maximum=task.max)),
                wide_button(app, "ok", "Complete", lambda: complete(int(entry.value))))

    elif isinstance(task, TimeTask):
        if task.time_input == "preset":
            completion = preset_rows(list(task.time_inputs_multipliers), lambda key: "")
        else:
            entry = stepper_entry(app, task.min)
            completion = app.alignment("cstart",
                stepper_row(app, entry,
                    lambda: decrease_value(entry, "time", task.step, minimum=task.min),
                    lambda: increase_value(entry, "time", task.step, maximum=task.max)),
                wide_button(app, "ok", "Complete", lambda: complete(entry.value)))

    else:
        raise ValueError("Invalid task")

    app.add_element(app.alignment("cstart",
        *detail_header(app, page_back, task.title, task.description),
        app.alignment("cstart", *grid_rows(app, list(option_buttons.values())), w=100, spacing=tools.adapt_width(app, 4), expand=True),
        completion))


def task_unit(task, plural):
    # units are "singular/plural" or a single word
    forms = task.units.split("/")
    return forms[-1] if plural else forms[0]


def tasks_navigation_ui(app):
    node = main.current_node()

    def page_back():
        if main.current_path == "":
            app.navigate("main_page")
        else:
            main.close_node()
            app.navigate("tasks_navigation_page")

    def on_tap(key):
        main.open_node(key)
        app.navigate("task_page" if isinstance(node[key], Task) else "tasks_navigation_page")

    def make_button(key, width):
        label = tools.secondary_text(app, key.capitalize(), 50, bold=True)
        icon_key = f"{key}-task" if isinstance(node[key], Task) else key
        if icon_key in utils.ICONS:
            content = app.alignment("ccenter", ft.Icon(utils.icon(icon_key), color=app.theme.secondary, size=tools.adapt_width(app, 20)), label)
        else:
            content = app.alignment("ccenter", label)
        return tile_button(app, content, "additional", width, 46, lambda e, k=key: on_tap(k))

    keys = list(node)
    rows = []
    for i in range(0, len(keys), 2):
        pair = keys[i:i + 2]
        width = 46 if len(pair) > 1 else 92
        rows.append(app.alignment("rcenter", *[make_button(key, width) for key in pair], expand=True, spacing=tools.adapt_width(app, 4)))

    app.add_element(page_column(app, back_button(app, page_back), *rows, expand=True))



# ---------- App starting ----------

def build():
    app = App()

    app.set_size("1/4")
    app.set_version(info.VERSION)
    app.set_orientation("portrait")

    app.add_saved_keys("reg_data", "registered", "registered_version", "statistics", "daily_goals", "weekly_goals", "custom_goals",
                       "active_goals", "gained_achievements", "water_history", "sleep_history", "achievements_progress")
    app.allow_delete_saved()

    app.add_page("loading_page", loading_ui)
    app.add_page("main_page", main_ui)
    app.add_page("tasks_navigation_page", tasks_navigation_ui)
    app.add_page("task_page", task_ui)
    app.add_page("completement_page", completement_ui)
    app.add_page("goals_configuration_page", goals_config_ui)
    app.add_page("goal_page", goal_ui)
    app.add_page("register_1", register_page_1_ui)
    app.add_page("register_2", register_page_2_ui)
    app.add_page("register_3", register_page_3_ui)

    app.add_top_button(utils.icon("achievements"), achievements_dialog, "Achievements", icon_color=lambda theme: theme.cancel_button, pages=["main_page"])

    app.set_async_next(main.start)
    app.run(info.APP_NAME)
