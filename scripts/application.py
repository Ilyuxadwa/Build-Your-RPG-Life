import asyncio

import flet as ft
from unified_ui import App, tools

import info
import main
import utils
from goals import ActionGoal, AmountGoal, TimeGoal, DailyGoal, GoalStatus, period_name, days_left
from tasks import Task, ActionTask, AmountTask, TimeTask



GOAL_TARGET_STEP = 900      # seconds added or removed by the time target buttons in the goal editor
DEFAULT_TIME_TARGET = "00:30:00"    # time target offered for a goal whose target the user sets
DEFAULT_CUSTOM_DAYS = 7     # duration offered for a new custom goal
BAR_HEIGHT = 1.2            # progress bar thickness, percent of the work area height
CONTENT_W = 86              # width of rows inside a full width card, percent of the work area width
FORM_W = 35                 # width of the registration fields and buttons, percent of the work area width

ui_state = {
    "goal_timers": [],          # (period goal, Text) on the main page, refreshed every second
    "timers_running": False,    # the refresh loop is started only once
    "goal_draft": None,         # goal being created or edited on the goal editor page
}



# ---------- Shared helpers ----------

def button_colors(app, kind):
    return {
        "main": (app.theme.button, app.theme.primary),
        "additional": (app.theme.button_additional, app.theme.secondary),
        "ok": (app.theme.ok_button, app.theme.background),
        "cancel": (app.theme.cancel_button, app.theme.background),
    }[kind]


def text_button(app, kind, text, w=None, font_size=16, icon=None, on_click=None, **kwargs):
    builders = {"main": tools.main_button, "additional": tools.additional_button, "ok": tools.ok_button, "cancel": tools.cancel_button}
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
    # w is a percent of the work area width, h of its height
    return ft.Button(
        content=content,
        bgcolor=button_colors(app, kind)[0],
        style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=tools.radius(app, 1.5)), padding=tools.adapt_px(app, 16)),
        width=tools.adapt_width(app, w),
        height=tools.adapt_height(app, h),
        on_click=on_click)


def wide_button(app, kind, text, on_click):
    return app.alignment("rcenter", text_button(app, kind, text, w=40, h=9, font_size=24, on_click=on_click), w=100)


def icon_button(app, icon, kind, on_click, w=None, h=None, side=None):
    # side (pixels) overrides w and h, e.g. to match the height of a text field
    button = tools.icon_button(app, icon, kind, on_click, w=w, h=h)
    if side is not None:
        button.width = button.height = side
        button.icon_size = side * 0.45
        button.style = ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=side * 0.3))
    return button


def back_button(app, on_click):
    return app.alignment("rstart", icon_button(app, ft.Icons.ARROW_BACK_ROUNDED, "main", on_click, h=9))


def colored_text(app, value, color, font_size, bold=False):
    return ft.Text(value, color=color, size=tools.adapt_font(app, font_size), font_family=app.theme.font_family,
                   weight=ft.FontWeight.W_700 if bold else None)


def left_column(app, *controls, spacing=4):
    # tools.column centers its children, text blocks in cards are left aligned
    return ft.Column(list(controls), horizontal_alignment=ft.CrossAxisAlignment.START, spacing=tools.adapt_px(app, spacing), tight=True)


def page_column(app, *controls, **kwargs):
    return app.alignment("cstart", *controls, w=100, spacing=tools.adapt_height(app, 3), **kwargs)


def grid_rows(app, buttons, per_row=4):
    return [app.alignment("rcenter", *buttons[i:i + per_row], w=100, spacing=tools.adapt_width(app, 2))
            for i in range(0, len(buttons), per_row)]


def detail_header(app, on_back, title, description):
    return [
        back_button(app, on_back),
        app.alignment("rcenter", tools.heading(app, title, 40)),
        app.alignment("rcenter", tools.card(app, tools.secondary_text(app, description, 20), w=80, bgcolor=app.theme.entry)),
    ]



# ---------- Steppers ----------

def stepper_entry(app, value, **kwargs):
    return tools.entry(app, w=20, font_size=22, value=str(value), text_align=ft.TextAlign.CENTER, **kwargs)


def stepper_row(app, entry, on_decrease, on_increase):
    side = tools.field_height(app) * 0.85       # a one-line entry draws a bit lower than field_height, the buttons match it
    return app.alignment("rcenter",
        icon_button(app, utils.icon("controls_decrease"), "cancel", on_decrease, side=side),
        entry,
        icon_button(app, utils.icon("controls_increase"), "ok", on_increase, side=side),
        w=100)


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
        return tools.card(app,
            left_column(app,
                text(app, achievement.message, 22, bold=reached),
                tools.secondary_text(app, achievement.task.replace("{number}", str(achievement.number)), 16)),
            w=50,
            padding=tools.adapt_px(app, 20),
            bgcolor=app.theme.entry if reached else app.theme.additional_color)

    cards = [achievement_card(achievement, reached) for achievement, reached in main.achievement_list()]
    return tools.dialog(app,
        title="Achievements",
        content=ft.Column(cards, spacing=tools.adapt_px(app, 12), scroll=ft.ScrollMode.AUTO, tight=True),
        actions=[text_button(app, "ok", "Okay", font_size=16, on_click=lambda: app.page.pop_dialog())],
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

    required_exp = utils.get_required_exp(player.level + 1)
    level_side = tools.adapt_height(app, 12)
    level_badge = ft.Container(
        content=tools.heading(app, str(player.level), 36),
        width=level_side,
        height=level_side,
        alignment=ft.Alignment.CENTER,
        shape=ft.BoxShape.CIRCLE,
        bgcolor=app.theme.entry,
        border=ft.Border.all(tools.adapt_px(app, 6), app.theme.ok_button))

    level_stat = app.alignment("rstart",
        level_badge,
        left_column(app,
            tools.secondary_text(app, "Level", 16, bold=True),
            tools.progress_bar(app, w=30, h=BAR_HEIGHT, value=player.experience / required_exp),
            tools.secondary_text(app, f"{round(player.experience)}/{required_exp} exp", 14)),
        spacing=tools.adapt_px(app, 24))

    health_stat = app.alignment("rend",
        ft.Icon(utils.icon("health-stat"), color=app.theme.ok_button, size=tools.adapt_height(app, 7)),
        left_column(app,
            tools.secondary_text(app, "Health", 16, bold=True),
            tools.progress_bar(app, w=22, h=BAR_HEIGHT, value=player.health / 100, color=app.theme.ok_button),
            tools.secondary_text(app, f"{player.health}/100", 14)),
        spacing=tools.adapt_px(app, 16))

    # both stat rows start at the left, so their columns line up
    player_card = tools.card(app,
        ft.Column([
            app.alignment("rspace_between", level_stat, health_stat, w=CONTENT_W),
            tools.divider(app, w=CONTENT_W),
            app.alignment("rstart",
                stat_element(app, "creativity", player.creativity),
                stat_element(app, "intelligence", player.intelligence),
                stat_element(app, "social", player.social),
                stat_element(app, "strength", player.strength),
                w=CONTENT_W, spacing=0),
            app.alignment("rstart",
                stat_element(app, "energy", player.energy),
                stat_element(app, "mood", player.mood),
                stat_element(app, "stress", player.stress),
                w=CONTENT_W, spacing=0)],
            spacing=tools.adapt_height(app, 3), tight=True),
        w=92)

    welcome_icon, welcome_text = utils.welcome_message(player.user)
    ui_state["goal_timers"].clear()

    app.add_element(page_column(app,
        app.alignment("rstart",
            ft.Icon(welcome_icon, color=app.theme.primary, size=tools.adapt_height(app, 8)),
            tools.heading(app, welcome_text, 36),
            w=92),
        player_card,
        tile_button(app, icon_tile_content(app, "tasks", "Proceed to tasks"), "main", 92, 16, to_tasks),
        *[goal_card(app, period_goal) for period_goal in main.active_goals()],
        tile_button(app, icon_tile_content(app, "goals", "Goals configuration"), "additional", 92, 16,
                    lambda: app.navigate("goals_configuration_page")),
        expand=True))

    if not ui_state["timers_running"]:
        ui_state["timers_running"] = True
        app.page.run_task(goal_timers_loop, app)


def stat_element(app, name, value):
    # fixed width, so stats in different rows form columns
    return ft.Container(
        width=tools.adapt_width(app, CONTENT_W / 4),
        content=app.alignment("rstart",
            ft.Icon(utils.icon(name + "-stat"), color=app.theme.primary, size=tools.adapt_height(app, 5)),
            tools.secondary_text(app, name.capitalize(), 16),
            tools.primary_text(app, str(round(value)), 20, bold=True),
            spacing=tools.adapt_px(app, 12)))


def icon_tile_content(app, icon_name, text):
    return app.alignment("rcenter",
        ft.Icon(utils.icon(icon_name), color=app.theme.secondary, size=tools.adapt_height(app, 8)),
        tools.secondary_text(app, text, 28, bold=True),
        spacing=tools.adapt_px(app, 24))


def goal_card(app, period_goal):
    goal = period_goal.goal

    def open_goal():
        main.open_goal = period_goal
        app.navigate("goal_page")

    time_left = tools.secondary_text(app, time_left_text(period_goal), 18, bold=True)
    ui_state["goal_timers"].append((period_goal, time_left))

    if goal.status == GoalStatus.IN_PROGRESS or goal.is_system:
        control = text_button(app, "ok", "Proceed to goal", font_size=18, on_click=open_goal)
    else:
        control = colored_text(app, "Completed", app.theme.ok_button, 18, bold=True)

    rows = [
        app.alignment("rspace_between", tools.heading(app, goal.title, 28), time_left, w=CONTENT_W),
        app.alignment("rstart", tools.secondary_text(app, goal.description, 18), w=CONTENT_W),
    ]
    if isinstance(goal, ActionGoal):
        rows.append(app.alignment("rend", control, w=CONTENT_W))
    else:
        if isinstance(goal, AmountGoal):
            progress_text = f"{goal.current_amount}/{goal.target_amount} {goal.unit}"
        else:
            progress_text = f"{goal.accumulated}/{goal.target_duration}"
        rows.append(app.alignment("rspace_between",
            left_column(app,
                tools.progress_bar(app, w=50, h=BAR_HEIGHT, value=goal.progress()),
                tools.secondary_text(app, progress_text, 16)),
            control,
            w=CONTENT_W))

    return tools.card(app, ft.Column(rows, spacing=tools.adapt_height(app, 2), tight=True), w=92)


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

    nickname = tools.entry(app, "Nickname", w=FORM_W, font_size=14, hint_text="How can we call you?", value=registration.name, on_change=lambda: check())
    nickname_message = tools.secondary_text(app, "", 12)

    date_picker = ft.DatePicker(last_date=utils.get_latest(), first_date=utils.get_earliest(), value=registration.birthday, on_change=lambda: check())
    date_message = tools.secondary_text(app, "", 12)

    role = tools.dropdown(app, list(utils.get_roles()), label="Role", w=FORM_W, font_size=14, value=registration.role or None, on_select=lambda: check())
    status = tools.dropdown(app, list(utils.get_statuses()), label="Status", w=FORM_W, font_size=14, value=registration.status or None, on_select=lambda: check())

    next_step = text_button(app, "additional", "Continue", w=FORM_W, font_size=16, icon=utils.icon("continue_1"), disabled=True, on_click=next_page)

    app.add_element(app.alignment("cspace_between",
        app.alignment("rcenter", tools.primary_text(app, "Hi! To begin using this app\nwe need to meet you!", 24, text_align=ft.TextAlign.CENTER)),
        app.alignment("rcenter", app.alignment("ccenter", nickname, nickname_message)),
        app.alignment("rcenter", app.alignment("ccenter",
            text_button(app, "main", "Select your birthday", w=FORM_W, font_size=16, icon=utils.icon("birthday"), on_click=lambda: app.open_dialog(date_picker)),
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
    height = tools.slider(app, w=FORM_W - 10, min=100, max=200, divisions=100, value=100, label="Height", on_change=lambda: check())
    weight = tools.entry(app, "Your weight (in kg)", w=FORM_W, font_size=14, hint_text="50.0", suffix="kg",
                         input_filter=ft.InputFilter(allow=True, regex_string=r"^[0-9.]*$", replacement_string=""),
                         keyboard_type=ft.KeyboardType.NUMBER, on_change=lambda: on_weight_change())
    weight_message = tools.secondary_text(app, "", 12)
    gender = tools.radio_group(app,
        tools.radio(app, "Male", "male", w=10, font_size=12),
        tools.radio(app, "Female", "female", w=10, font_size=12),
        on_change=lambda: check())
    gender_message = tools.secondary_text(app, "", 12)
    next_step = text_button(app, "additional", "Continue", w=FORM_W, font_size=16, icon=utils.icon("continue_2"), disabled=True, on_click=next_page)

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
        buttons = [text_button(app, "additional", name, font_size=14, on_click=lambda e, n=name: toggle(e, chosen, n)) for name in names]
        gap = tools.adapt_px(app, 12)
        return tools.card(app, ft.Row(controls=buttons, wrap=True, spacing=gap, run_spacing=gap, alignment=ft.MainAxisAlignment.CENTER),
                          w=70, padding=tools.adapt_px(app, 20))

    def check():
        activity_value.value = f"{int(activity.value)}%"
        set_enabled(app, next_step, len(chosen_preferences) >= 3 and len(chosen_skills) >= 3 and terms.value and data_agreement.value)

    def next_page():
        main.registration.set_lifestyle(int(activity.value), chosen_preferences, chosen_skills)
        app.page.run_task(main.finish_registration, app)

    activity_value = tools.secondary_text(app, "0%", 16, width=tools.adapt_width(app, 10), text_align=ft.TextAlign.END)
    activity = tools.slider(app, w=FORM_W - 10, min=0, max=100, divisions=100, value=0, label="Activity", on_change=lambda: check())
    terms = tools.checkbox(app, "I agree to the terms and conditions", font_size=12, on_change=lambda: check())
    data_agreement = tools.checkbox(app, "I allow to use my data", font_size=12, on_change=lambda: check())
    next_step = text_button(app, "additional", "Finish", w=FORM_W, font_size=16, icon=utils.icon("finish"), disabled=True, on_click=next_page)

    app.add_element(app.alignment("cspace_between",
        app.alignment("rcenter", tools.primary_text(app, "The last, but not least...\nWe also need to know more about your skills, preferences and so on...!", 24, w=90, text_align=ft.TextAlign.CENTER)),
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
        if isinstance(goal, AmountGoal) and utils.amount_error(value) or isinstance(goal, TimeGoal) and utils.duration_error(value):
            return
        if main.complete_goal(app, period_goal, value):
            app.navigate("completement_page")
        else:
            app.navigate("main_page")

    if isinstance(goal, ActionGoal):
        completion = wide_button(app, "ok", "Complete", complete)
    else:
        if isinstance(goal, AmountGoal):
            kind = "amount"
            entry = stepper_entry(app, 0, keyboard_type=ft.KeyboardType.NUMBER, suffix=goal.unit, input_filter=ft.NumbersOnlyInputFilter())
        elif isinstance(goal, TimeGoal):
            kind = "time"
            entry = stepper_entry(app, "00:00:00")
        else:
            raise ValueError("Invalid goal")
        completion = app.alignment("cstart",
            stepper_row(app, entry,
                lambda: decrease_value(entry, kind, goal.step),
                lambda: increase_value(entry, kind, goal.step)),
            wide_button(app, "ok", "Complete", complete),
            w=100, spacing=tools.adapt_height(app, 3))

    app.add_element(page_column(app, *detail_header(app, page_back, goal.title, goal.description), completion))


def goals_config_ui(app):
    def open_editor(period_goal=None):
        ui_state["goal_draft"] = goal_draft(period_goal)
        app.navigate("goal_editor_page")

    def delete_goal(period_goal):
        main.delete_goal(app, period_goal)
        app.navigate("goals_configuration_page")

    def user_goal_card(period_goal):
        goal = period_goal.goal
        tags = [tools.pill(app, period_label(period_goal), font_size=14)]
        if not isinstance(goal, ActionGoal):
            tags.append(tools.pill(app, "Target: " + target_label(goal), color=app.theme.secondary, font_size=14))

        buttons = [text_button(app, "cancel", "Delete", font_size=18, on_click=lambda e, pg=period_goal: delete_goal(pg))]
        if is_editable(period_goal):
            buttons.insert(0, text_button(app, "main", "Edit", font_size=18, on_click=lambda e, pg=period_goal: open_editor(pg)))

        return tools.card(app, app.alignment("rspace_between",
            left_column(app,
                app.alignment("rstart", tools.heading(app, goal.title, 28), *tags, spacing=tools.adapt_px(app, 12)),
                tools.secondary_text(app, goal.description, 18),
                spacing=8),
            app.alignment("rend", *buttons, spacing=tools.adapt_px(app, 12)),
            w=CONTENT_W), w=92)

    cards = [user_goal_card(period_goal) for period_goal in main.user_goals()]
    if not cards:
        cards = [tools.secondary_text(app, "You have no goals yet. Create one to start!", 20)]

    app.add_element(page_column(app,
        back_button(app, lambda: app.navigate("main_page")),
        *cards,
        text_button(app, "ok", "Create goal", w=30, font_size=18, icon=ft.Icons.ADD_ROUNDED, on_click=lambda: open_editor())))


def period_label(period_goal):
    period = period_name(period_goal)
    if period == "custom":
        return period_goal.finish_time.strftime("Until %d %b")
    return period.capitalize()


def target_label(goal):
    if isinstance(goal, AmountGoal):
        return f"{goal.target_amount} {goal.unit}"
    return utils.format_duration(goal.target_duration)


def is_editable(period_goal):
    goal = period_goal.goal
    return (isinstance(goal, AmountGoal) or (isinstance(goal, TimeGoal) and goal.user_defined_target)
            or period_name(period_goal) == "custom")


def default_target(goal):
    if isinstance(goal, AmountGoal):
        return str(goal.target_amount)
    if isinstance(goal, TimeGoal) and goal.user_defined_target:
        return utils.format_duration(goal.target_duration) if goal.target_duration else DEFAULT_TIME_TARGET
    return None


def goal_draft(period_goal=None):
    if period_goal is None:
        return {"period_goal": None, "template": None, "period": None, "target": None, "days": str(DEFAULT_CUSTOM_DAYS)}
    custom = period_name(period_goal) == "custom"
    return {"period_goal": period_goal, "template": period_goal.goal, "period": period_name(period_goal),
            "target": default_target(period_goal.goal), "days": str(days_left(period_goal)) if custom else None}


def goal_draft_error(draft):
    goal = draft["template"]
    if goal is None:
        return "Choose a goal"
    if draft["period"] is None:
        return "Choose a period"
    if isinstance(goal, AmountGoal) and utils.amount_error(draft["target"]):
        return "Target: " + utils.amount_error(draft["target"])
    if isinstance(goal, TimeGoal) and goal.user_defined_target and utils.duration_error(draft["target"]):
        return "Target: " + utils.duration_error(draft["target"])
    if draft["period"] == "custom" and utils.days_error(draft["days"]):
        return "Duration: " + utils.days_error(draft["days"])
    return ""


def goal_editor_ui(app):
    draft = ui_state["goal_draft"]
    editing = draft["period_goal"] is not None
    goal = draft["template"]
    entries = {}

    def sync():
        for key, entry in entries.items():
            draft[key] = entry.value

    def redraw():
        sync()
        app.navigate("goal_editor_page")

    def select_template(template):
        draft.update(template=template, period=None, target=default_target(template))
        redraw()

    def select_period(period):
        draft["period"] = period
        redraw()

    def save():
        sync()
        error.value = goal_draft_error(draft)
        if error.value:
            error.update()
            return
        if editing:
            main.edit_goal(app, draft["period_goal"], draft["target"], draft["days"])
        else:
            main.add_goal(app, goal, draft["period"], draft["target"], draft["days"])
        app.navigate("goals_configuration_page")

    def section(title, *controls):
        return app.alignment("cstart", app.alignment("rstart", tools.secondary_text(app, title, 20, bold=True), w=CONTENT_W), *controls,
                             w=100, spacing=tools.adapt_height(app, 1.5))

    def choice_tile(text, selected, on_click):
        kind = "main" if selected else "additional"
        label = colored_text(app, text, button_colors(app, kind)[1], 20, bold=True)
        return tile_button(app, app.alignment("ccenter", label), kind, 22.5, 10, on_click)

    controls = [back_button(app, lambda: app.navigate("goals_configuration_page")),
                app.alignment("rcenter", tools.heading(app, "Edit goal" if editing else "Create goal", 40))]

    if not editing:
        tiles = [choice_tile(template.title, goal is not None and template.title == goal.title, lambda e, t=template: select_template(t))
                 for template in main.goal_templates().values()]
        controls.append(section("Goal", *grid_rows(app, tiles) or [tools.secondary_text(app, "No goals available for you yet", 18)]))

    if goal is not None:
        controls.append(app.alignment("rcenter", tools.card(app, tools.secondary_text(app, goal.description, 20), w=CONTENT_W, bgcolor=app.theme.entry)))

        if editing:
            controls.append(section("Period", app.alignment("rstart", tools.pill(app, period_label(draft["period_goal"]), font_size=16), w=CONTENT_W)))
        else:
            periods = main.free_periods(goal)
            buttons = [text_button(app, "main" if draft["period"] == period else "additional", period.capitalize(), font_size=18,
                                   on_click=lambda e, p=period: select_period(p)) for period in periods]
            controls.append(section("Period", app.alignment("rstart", *buttons, w=CONTENT_W, spacing=tools.adapt_px(app, 12)) if buttons
                                    else tools.secondary_text(app, "This goal is already active for every period", 18)))

        if isinstance(goal, AmountGoal):
            target_entry = entries["target"] = stepper_entry(app, draft["target"], keyboard_type=ft.KeyboardType.NUMBER, suffix=goal.unit,
                                                             input_filter=ft.NumbersOnlyInputFilter())
            controls.append(section("Target", stepper_row(app, target_entry,
                lambda: decrease_value(target_entry, "amount", goal.step, minimum=goal.step),
                lambda: increase_value(target_entry, "amount", goal.step))))
        elif isinstance(goal, TimeGoal) and goal.user_defined_target:
            target_entry = entries["target"] = stepper_entry(app, draft["target"])
            controls.append(section("Target", stepper_row(app, target_entry,
                lambda: decrease_value(target_entry, "time", GOAL_TARGET_STEP, minimum="00:15:00"),
                lambda: increase_value(target_entry, "time", GOAL_TARGET_STEP, maximum="23:45:00"))))

        if draft["period"] == "custom":
            days_entry = entries["days"] = stepper_entry(app, draft["days"], keyboard_type=ft.KeyboardType.NUMBER, suffix="days",
                                                         input_filter=ft.NumbersOnlyInputFilter())
            controls.append(section("Duration", stepper_row(app, days_entry,
                lambda: decrease_value(days_entry, "amount", 1, minimum=1),
                lambda: increase_value(days_entry, "amount", 1, maximum=utils.CUSTOM_DAYS_MAX))))

    error = colored_text(app, "", app.theme.cancel_button, 18)
    controls += [app.alignment("rcenter", error, w=100), wide_button(app, "ok", "Save", save)]
    app.add_element(page_column(app, *controls))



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
            content = colored_text(app, f"{key.capitalize()} {unit_for_key(key)}".strip(), app.theme.background, 24, bold=True)
            buttons.append(tile_button(app, content, "ok", 20, 14, lambda e, k=key: complete(k)))
        return app.alignment("cstart", *grid_rows(app, buttons), w=100, spacing=tools.adapt_width(app, 2))

    for key in task.additional_options:
        option_buttons[key] = tile_button(app, tools.secondary_text(app, key.capitalize(), 24, bold=True), "additional", 20, 14,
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
                wide_button(app, "ok", "Complete", lambda: complete(int(entry.value))),
                w=100, spacing=tools.adapt_height(app, 3))

    elif isinstance(task, TimeTask):
        if task.time_input == "preset":
            completion = preset_rows(list(task.time_inputs_multipliers), lambda key: "")
        else:
            entry = stepper_entry(app, task.min)
            completion = app.alignment("cstart",
                stepper_row(app, entry,
                    lambda: decrease_value(entry, "time", task.step, minimum=task.min),
                    lambda: increase_value(entry, "time", task.step, maximum=task.max)),
                wide_button(app, "ok", "Complete", lambda: complete(entry.value)),
                w=100, spacing=tools.adapt_height(app, 3))

    else:
        raise ValueError("Invalid task")

    options = [app.alignment("cstart", *grid_rows(app, list(option_buttons.values())), w=100, spacing=tools.adapt_width(app, 2))] if option_buttons else []
    app.add_element(page_column(app, *detail_header(app, page_back, task.title, task.description), *options, completion))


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
        title = node[key].title if isinstance(node[key], Task) else key.capitalize()
        label = tools.secondary_text(app, title, 22, bold=True, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS)
        icon_key = f"{key}-task" if isinstance(node[key], Task) else key
        if icon_key in utils.ICONS:
            content = app.alignment("ccenter", ft.Icon(utils.icon(icon_key), color=app.theme.secondary, size=tools.adapt_height(app, 12)), label,
                                    spacing=tools.adapt_px(app, 16))
        else:
            content = app.alignment("ccenter", label)
        return tile_button(app, content, "additional", width, 28, lambda e, k=key: on_tap(k))

    tiles = [make_button(key, 22.5) for key in node]
    app.add_element(page_column(app, back_button(app, page_back), *grid_rows(app, tiles)))



# ---------- App starting ----------

def build():
    app = App()

    app.set_size("1/4")
    app.set_theme("Amethyst")
    app.set_logo("assets/icon.png")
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
    app.add_page("goal_editor_page", goal_editor_ui)
    app.add_page("goal_page", goal_ui)
    app.add_page("register_1", register_page_1_ui)
    app.add_page("register_2", register_page_2_ui)
    app.add_page("register_3", register_page_3_ui)

    app.add_top_button(utils.icon("achievements"), achievements_dialog, "Achievements", icon_color=lambda theme: theme.cancel_button, pages=["main_page"])

    app.set_async_next(main.start)
    app.run(info.APP_NAME)
