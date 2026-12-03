"""Tunable rules parameters. Defaults follow the 2002 rulebook where known."""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Rules:
    quarters: int = 4
    starting_hand: int = 7
    draw_per_quarter: int = 3  # after Q1-Q3 only
    hot_cold_markers: bool = True
    hot_naturals: tuple[int, ...] = (19, 20)
    cold_naturals: tuple[int, ...] = (1, 2)
    marker_value: int = 4
    markers_on_shot_checks: bool = True  # rulebook is ambiguous; see rules-spec
    use_assists: bool = True
    assist_track_max: int = 10  # UNKNOWN: playmat value
    use_rebounds: bool = True
    # UNKNOWN: points shown on each Rebound Track space, indexed by distance
    # from center. Distances past the end clamp to the last value.
    rebound_track: tuple[int, ...] = field(default=(0, 1, 2, 3, 4, 5, 6))
    double_teams: bool = True
    double_team_helped_bonus: int = 2
    double_team_helper_penalty: int = 4
    substitutions: bool = True
    max_overtimes: int = 10  # safety valve; ties after this are recorded as ties

    def rebound_points(self, distance: int) -> int:
        distance = abs(distance)
        return self.rebound_track[min(distance, len(self.rebound_track) - 1)]


BASIC = Rules(
    hot_cold_markers=False,
    use_assists=False,
    use_rebounds=False,
    double_teams=False,
    substitutions=False,
)
