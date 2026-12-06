from dataclasses import dataclass

import utils
from tasks import AmountTask, TimeTask



@dataclass
class Achievement:
    message: str
    task: str
    number: int
    reference_task: str



# ---------- Progress ----------

def progress_increment(task, value):
    if isinstance(task, AmountTask):
        return int(value)
    if isinstance(task, TimeTask):
        return utils.to_seconds(value) / 60
    return 1
