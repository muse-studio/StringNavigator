
"""
旧プログラムとの互換性を維持するためのモジュール

コスト計算処理は以下に移動済み。
・algorithms/cost_double_stop.py
・algorithms/cost_music_state.py

旧プログラムの整理後に削除を検討する。
"""

from algorithms.cost_double_stop import (
    double_finger_shape_cost,
    multiple_finger_shape_cost,
    multiple_pressing_cost,
)

from algorithms.cost_music_state import (
    music_state_pressing_cost,
    music_state_transition_cost,
)
