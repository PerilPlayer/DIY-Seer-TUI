from dataclasses import dataclass

from .data import STRUGGLE
from .pet import Pet


def priority(pet, slot):
    level = 0 if slot is None else pet.moves[slot].get("priority", 0)
    return level, pet.effective("speed")


@dataclass
class Action:
    actor: Pet
    target: Pet
    slot: int | None
    second: bool = False
    hit: bool = False
    lost: int = 0

    @property
    def move(self):
        return STRUGGLE if self.slot is None else self.actor.moves[self.slot]

    @property
    def label(self):
        return f"{self.actor.name} · {self.move['name']}"
