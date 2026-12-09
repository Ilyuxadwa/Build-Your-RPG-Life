<p align="center">
  <a><img src="https://ilyuxadwa.github.io/Pages-Design-Assets/repositories_assets/project/byrl/banner.svg" alt="Build Your RPG Life — turn real life into a role-playing game and level up" width="100%"></a>
</p>

<p align="center">
  <a><img src="https://ilyuxadwa.github.io/Pages-Design-Assets/repositories_assets/section/divider.svg" alt="" width="100%"></a>
</p>

<p align="center">
  <a><img src="https://ilyuxadwa.github.io/Pages-Design-Assets/repositories_assets/section/about.svg" alt="About" width="100%"></a>
</p>

Build Your RPG Life turns your real life into a role-playing game. Complete real tasks like going to work, doing sports or learning new words, and earn experience to level up. Every task changes your stats (health, creativity, intelligence, social, strength, mood, energy and stress), daily goals keep you going, and achievements reward your progress. Tasks and goals are picked for you based on your role, status, skills and preferences.

<p align="center">
  <a><img src="https://ilyuxadwa.github.io/Pages-Design-Assets/repositories_assets/project/byrl/byrl_1.jpg" alt="Real tasks, real XP" width="32%"></a>&nbsp;
  <a><img src="https://ilyuxadwa.github.io/Pages-Design-Assets/repositories_assets/project/byrl/byrl_2.jpg" alt="Daily goals" width="32%"></a>&nbsp;
  <a><img src="https://ilyuxadwa.github.io/Pages-Design-Assets/repositories_assets/project/byrl/byrl_3.jpg" alt="Made just for you" width="32%"></a>
</p>

<p align="center">
  <a><img src="https://ilyuxadwa.github.io/Pages-Design-Assets/repositories_assets/section/divider.svg" alt="" width="100%"></a>
</p>

<p align="center">
  <a><img src="https://ilyuxadwa.github.io/Pages-Design-Assets/repositories_assets/section/features.svg" alt="Features" width="100%"></a>
</p>

- **Levels and experience** — complete tasks and goals to earn XP and level up.
- **Character stats** — health, creativity, intelligence, social, strength, mood, energy and stress change with what you do.
- **Real tasks** — career, education, health, habits, finances, hobbies, relationships, travelling, challenges and more.
- **Goals** — daily, weekly or custom goals with actions, amounts or timers.
- **Achievements** — rewards for completing tasks again and again.
- **Personal setup** — your role, status, body info, activeness, skills and preferences shape what you get.
- **Healthy tips** — BMI, daily water and sleep recommendations from your profile.
- **Content as JSON** — every task, goal and achievement is a simple JSON file, easy to add or change.
- **Windows and Android** — the same app on your PC and your phone.
- **Unified look** — built with [UnifiedUI](https://github.com/Ilyuxadwa/UnifiedUI) and its themes.

<p align="center">
  <a><img src="https://ilyuxadwa.github.io/Pages-Design-Assets/repositories_assets/section/divider.svg" alt="" width="100%"></a>
</p>

<p align="center">
  <a><img src="https://ilyuxadwa.github.io/Pages-Design-Assets/repositories_assets/section/installation.svg" alt="Installation" width="100%"></a>
</p>

Download the app from the **[latest release](https://github.com/Ilyuxadwa/Build-Your-RPG-Life/releases/latest)**. Nothing else needs to be installed.

**Windows**

1. Download `Build Your RPG Life <version>.exe` from the release's **Assets**.
2. Run it. The app is portable: no setup, it starts right away.
3. If Windows SmartScreen says it protected your PC, click **More info** → **Run anyway**. The app is not signed with a paid certificate, so Windows does not know it yet.

**Android**

1. Download `Build Your RPG Life <version>.apk` on your phone from the release's **Assets**.
2. Open the file and tap **Install**. If Android asks, allow your browser or file manager to install unknown apps.

On the first start the app asks a few questions about you (role, status, skills and preferences) to pick tasks and goals that fit you.

<p align="center">
  <a><img src="https://ilyuxadwa.github.io/Pages-Design-Assets/repositories_assets/section/divider.svg" alt="" width="100%"></a>
</p>

<p align="center">
  <a><img src="https://ilyuxadwa.github.io/Pages-Design-Assets/repositories_assets/section/developers_guide.svg" alt="Developers Guide" width="100%"></a>
</p>

Want to add tasks, fix a bug or build a new feature? Contributions are welcome.

### Setup

Requires **Python 3.14+** and **Git**.

1. **Fork** this repository on GitHub (the **Fork** button at the top right).
2. Clone your fork and install the dependencies:

```bash
git clone https://github.com/<your-username>/Build-Your-RPG-Life.git
cd Build-Your-RPG-Life
pip install -r requirements.txt
```

This also installs [UnifiedUI](https://github.com/Ilyuxadwa/UnifiedUI) from its GitHub release.

3. Run the app:

```bash
python __init__.py
```

### Making a change

1. Create a branch for your change:

```bash
git checkout -b my-change
```

2. Make your changes and check them in the app.
3. Commit and push them to your fork:

```bash
git add .
git commit -m "Add swimming tasks"
git push origin my-change
```

4. On GitHub, open a **pull request** from your branch to `main` of [Ilyuxadwa/Build-Your-RPG-Life](https://github.com/Ilyuxadwa/Build-Your-RPG-Life). Describe what you changed and why, and add a screenshot if the UI changed.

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
├── assets/                     # app icon
└── pyproject.toml              # project info and Flet build settings
```

All paths (`config/...`, `content/...`, `assets/...`) are relative to the project root; the launcher switches to it, so `python __init__.py` works from any folder. Dependencies go one way: `__init__.py` → `application.py` / `main.py` → feature modules → `utils.py`. Feature modules never import `main`.

### Adding features

- **New task** — copy a template from `content/templates/` (`task_action.json`, `task_amount.json` or `task_time.json`) into a category folder in `content/tasks/`. Folders can be nested to make subcategories. Set the `id`, the stats it gives, its cooldown and the roles and statuses it is `available_for` and `recommended_for`.
- **New goal** — copy one of the goal templates into `content/goals/action`, `amount` or `time` and choose the periods it can be used for (`is_daily`, `is_weekly`, `is_custom`).
- **New achievement** — copy `achievement.json` into `content/achievements/` and point `ref_task` to the task it counts.
- **New role, status, skill or preference** — add it to the matching file in `config/` (`roles.json`, `statuses.json`, `skills.json`, `preferences.json`).
- **Level curve** — change the experience needed for each level in `config/levels.json`.
- **New feature module** — create `scripts/<feature>.py`, put tunable values in `config/` and load them through `utils.py`, then wire it up in `main.py`.

All content is loaded automatically on start.

<p align="center">
  <a><img src="https://ilyuxadwa.github.io/Pages-Design-Assets/repositories_assets/section/divider.svg" alt="" width="100%"></a>
</p>

<p align="center">
  <a><img src="https://ilyuxadwa.github.io/Pages-Design-Assets/repositories_assets/section/stay_with_us.svg" alt="Stay with us" width="100%"></a>
</p>

<p align="center">
  <a href="https://discord.gg/AHPcRheFX9"><img src="https://ilyuxadwa.github.io/Pages-Design-Assets/repositories_assets/button/discord.svg" alt="Join the Discord" height="56"></a>&nbsp;&nbsp;&nbsp;&nbsp;
  <a href="https://ko-fi.com/IleafDevelopment"><img src="https://ilyuxadwa.github.io/Pages-Design-Assets/repositories_assets/button/kofi.svg" alt="Support me on Ko-fi" height="56"></a>&nbsp;&nbsp;&nbsp;&nbsp;
  <a href="https://github.com/Ilyuxadwa/Build-Your-RPG-Life"><img src="https://ilyuxadwa.github.io/Pages-Design-Assets/repositories_assets/button/github.svg" alt="Leave a star on GitHub" height="56"></a>
</p>

<p align="center">
  <a><img src="https://ilyuxadwa.github.io/Pages-Design-Assets/repositories_assets/section/divider.svg" alt="" width="100%"></a>
</p>

<p align="center">
  <a><img src="https://ilyuxadwa.github.io/Pages-Design-Assets/repositories_assets/section/license.svg" alt="License" width="100%"></a>
</p>

Build Your RPG Life is released under the [MIT License](LICENSE). © 2026 Ilyuxadwa
