from dataclasses import dataclass


@dataclass(frozen=True)
class Event:
    turn: int
    phase: str
    side: str
    message: str

    def line(self):
        return f"{self.side}  {self.message}"
