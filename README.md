<p align="center">
  <img src="https://ilyuxadwa.github.io/Pages-Design-Assets/repositories_assets/project/byrl/banner.svg" alt="Build Your RPG Life — turn real life into a role-playing game and level up" width="100%">
</p>

<p align="center">
  <img src="https://ilyuxadwa.github.io/Pages-Design-Assets/repositories_assets/section/divider.svg" alt="" width="100%">
</p>

<p align="center">
  <img src="https://ilyuxadwa.github.io/Pages-Design-Assets/repositories_assets/section/about.svg" alt="About" width="100%">
</p>

Build Your RPG Life turns your real life into a role-playing game. Complete real tasks like going to work, doing sports or learning new words, and earn experience to level up. Every task changes your stats (health, creativity, intelligence, social, strength, mood, energy and stress), daily goals keep you going, and achievements reward your progress. Tasks and goals are picked for you based on your role, status, skills and preferences.

<p align="center">
  <img src="https://ilyuxadwa.github.io/Pages-Design-Assets/repositories_assets/project/byrl/byrl_0.jpg" alt="Build Your RPG Life" width="48%">&nbsp;&nbsp;&nbsp;
  <img src="https://ilyuxadwa.github.io/Pages-Design-Assets/repositories_assets/project/byrl/byrl_1.jpg" alt="Real tasks, real XP" width="48%">
  <br><br>
  <img src="https://ilyuxadwa.github.io/Pages-Design-Assets/repositories_assets/project/byrl/byrl_2.jpg" alt="Daily goals" width="48%">&nbsp;&nbsp;&nbsp;
  <img src="https://ilyuxadwa.github.io/Pages-Design-Assets/repositories_assets/project/byrl/byrl_3.jpg" alt="Made just for you" width="48%">
</p>

<p align="center">
  <img src="https://ilyuxadwa.github.io/Pages-Design-Assets/repositories_assets/section/divider.svg" alt="" width="100%">
</p>

<p align="center">
  <img src="https://ilyuxadwa.github.io/Pages-Design-Assets/repositories_assets/section/features.svg" alt="Features" width="100%">
</p>

- **Levels and experience** — complete tasks and goals to earn XP and level up.
- **Character stats** — health, creativity, intelligence, social, strength, mood, energy and stress change with what you do.
- **Real tasks** — career, education, health, habits, finances, hobbies, relationships, travelling, challenges and more.
- **Goals** — daily, weekly or custom goals with actions, amounts or timers.
- **Achievements** — rewards for completing tasks again and again.
- **Personal setup** — your role, status, body info, activeness, skills and preferences shape what you get.
- **Healthy tips** — BMI, daily water and sleep recommendations from your profile.
- **Content as JSON** — every task, goal and achievement is a simple JSON file.
- **Unified look** — built with [UnifiedUI](https://github.com/Ilyuxadwa/UnifiedUI) and its themes.

<p align="center">
  <img src="https://ilyuxadwa.github.io/Pages-Design-Assets/repositories_assets/section/divider.svg" alt="" width="100%">
</p>

<p align="center">
  <img src="https://ilyuxadwa.github.io/Pages-Design-Assets/repositories_assets/section/installation.svg" alt="Installation" width="100%">
</p>

Requires **Python 3.14+**.

```bash
git clone https://github.com/Ilyuxadwa/Build-Your-RPG-Life.git
cd Build-Your-RPG-Life
pip install -r requirements.txt
```

This also installs [UnifiedUI](https://github.com/Ilyuxadwa/UnifiedUI) 1.0.0 from GitHub. To install it on its own:

```bash
pip install https://github.com/Ilyuxadwa/UnifiedUI/releases/download/v1.0.0/unified_ui-1.0.0-py3-none-any.whl
```

Run it from the project root:

```bash
python __init__.py
```

<p align="center">
  <img src="https://ilyuxadwa.github.io/Pages-Design-Assets/repositories_assets/section/divider.svg" alt="" width="100%">
</p>

<p align="center">
  <img src="https://ilyuxadwa.github.io/Pages-Design-Assets/repositories_assets/section/developers_guide.svg" alt="Developers Guide" width="100%">
</p>

### Setup

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
source .venv/bin/activate       # macOS / Linux
pip install -r requirements.txt
python __init__.py
```

Always run the app from the project root: all paths (`config/...`, `content/...`, `assets/...`) are relative to it.

### Repository layout

```
Build-Your-RPG-Life/
├── __init__.py                 # launcher, starts the app from scripts/
├── scripts/                    # all Python code
│   ├── application.py          # UI pages and dialogs
│   ├── main.py                 # app context, player state and main logic
│   ├── utils.py                # config loading and helpers
│   ├── info.py                 # app name and version
│   ├── player.py               # level, experience and stats
│   ├── user.py                 # user profile
│   ├── register_manager.py     # registration steps
│   ├── tasks.py                # action, amount and time tasks
│   ├── goals.py                # goals and their periods
│   ├── achievements.py         # achievements
│   ├── content.py              # loads tasks, goals and achievements from content/
│   └── healthy_calculations.py # BMI, water and sleep
├── config/                     # levels, roles, statuses, skills, preferences, icons, messages
├── content/
│   ├── tasks/                  # tasks, grouped in category folders
│   ├── goals/                  # goals by type: action, amount, time
│   ├── achievements/           # achievements
│   └── templates/              # templates for new content
├── assets/                     # icon
└── pyproject.toml              # Flet build settings
```

Dependencies go one way: `__init__.py` → `application.py` / `main.py` → feature modules → `utils.py`. Feature modules never import `main`.

### Adding features

- **New task** — copy a template from `content/templates/` (`task_action.json`, `task_amount.json` or `task_time.json`) into a category folder in `content/tasks/`. Folders can be nested to make subcategories. Set the `id`, the stats it gives, its cooldown and the roles and statuses it is `available_for` and `recommended_for`.
- **New goal** — copy one of the goal templates into `content/goals/action`, `amount` or `time` and choose the periods it can be used for (`is_daily`, `is_weekly`, `is_custom`).
- **New achievement** — copy `achievement.json` into `content/achievements/` and point `ref_task` to the task it counts.
- **New role, status, skill or preference** — add it to the matching file in `config/` (`roles.json`, `statuses.json`, `skills.json`, `preferences.json`).
- **Level curve** — change the experience needed for each level in `config/levels.json`.
- **New feature module** — create `scripts/<feature>.py`, put tunable values in `config/` and load them through `utils.py`, then wire it up in `main.py`.

All content is loaded automatically on start.

<p align="center">
  <img src="https://ilyuxadwa.github.io/Pages-Design-Assets/repositories_assets/section/divider.svg" alt="" width="100%">
</p>

<p align="center">
  <img src="https://ilyuxadwa.github.io/Pages-Design-Assets/repositories_assets/section/stay_with_us.svg" alt="Stay with us" width="100%">
</p>

<p align="center">
  <a href="https://discord.gg/AHPcRheFX9"><img src="https://ilyuxadwa.github.io/Pages-Design-Assets/repositories_assets/button/discord.svg" alt="Join the Discord" height="56"></a>&nbsp;&nbsp;&nbsp;&nbsp;
  <a href="https://ko-fi.com/IleafDevelopment"><img src="https://ilyuxadwa.github.io/Pages-Design-Assets/repositories_assets/button/kofi.svg" alt="Support me on Ko-fi" height="56"></a>&nbsp;&nbsp;&nbsp;&nbsp;
  <a href="https://github.com/Ilyuxadwa/Build-Your-RPG-Life"><img src="https://ilyuxadwa.github.io/Pages-Design-Assets/repositories_assets/button/github.svg" alt="Leave a star on GitHub" height="56"></a>
</p>

<p align="center">
  <img src="https://ilyuxadwa.github.io/Pages-Design-Assets/repositories_assets/section/divider.svg" alt="" width="100%">
</p>

<p align="center">
  <img src="https://ilyuxadwa.github.io/Pages-Design-Assets/repositories_assets/section/license.svg" alt="License" width="100%">
</p>

Build Your RPG Life is released under the [MIT License](LICENSE). © 2026 Ilyuxadwa
