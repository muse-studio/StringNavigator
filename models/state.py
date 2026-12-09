"""単音および複数音の運指状態を定義する。"""

from dataclasses import dataclass


@dataclass(frozen=True)
class State:
    """1音に対する運指状態。"""

    sp: int    # 使用する弦
    fn: int    # 指番号
    hp: int    # 左手の位置
    fi: tuple  # 指間の間隔


@dataclass(frozen=True)
class MusicState:
    """同時に演奏する1〜4音の運指状態。"""

    states: tuple

    def is_single(self):
        return len(self.states) == 1

    def is_double(self):
        return len(self.states) == 2

    def is_triple(self):
        return len(self.states) == 3

    def is_quadruple(self):
        return len(self.states) == 4

    def note_count(self):
        return len(self.states)