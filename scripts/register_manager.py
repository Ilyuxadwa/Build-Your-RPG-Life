from dataclasses import dataclass, field
from datetime import date, datetime



@dataclass
class Registration:

    # ---------- Personal info (page 1) ----------

    name: str = ""
    birthday: datetime | None = None    # value picked in the date picker
    role: str = ""
    status: str = ""


    # ---------- Body info (page 2) ----------

    height: float = 0
    weight: float = 0.0
    gender: str = ""


    # ---------- Lifestyle (page 3) ----------

    activeness: int = 0     # percent from the activity slider
    preferences: list = field(default_factory=list)
    skills: list = field(default_factory=list)


    # ---------- Setters ----------

    def set_personal_info(self, name, birthday, role, status):
        self.name = name
        self.birthday = birthday
        self.role = role
        self.status = status


    def set_body_info(self, height, weight, gender):
        self.height = float(height)
        self.weight = float(weight)
        self.gender = gender


    def set_lifestyle(self, activeness, preferences, skills):
        self.activeness = activeness
        self.preferences = preferences
        self.skills = skills


    def has_body_info(self):
        return self.height != 0 and self.weight != 0.0 and self.gender != ""


    # ---------- Result ----------

    def to_user_data(self):
        return {
            "name": self.name,
            "birthday": self.birthday.astimezone().date().isoformat(),
            "role": self.role,
            "status": self.status,
            "height": self.height,
            "weight": self.weight,
            "gender": self.gender,
            "lifestyle_activeness": self.activeness,
            "preferences": self.preferences,
            "skills": self.skills,
            "register_date": date.today().isoformat(),
        }
