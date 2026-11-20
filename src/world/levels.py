from dataclasses import dataclass


@dataclass(frozen=True)
class Level:
    name: str
    width: int
    terraces: tuple[tuple[int, int, int], ...]
    platforms: tuple[tuple[int, int, int], ...]
    gaps: tuple[tuple[int, int], ...]
    enemies: tuple[tuple[int, str], ...]
    crystals: tuple[tuple[int, str], ...]
    pillars: tuple[int, ...] = ()
    boss_column: int | None = None
    theme: str = 'forest'
    boss_kind: str = 'golem'


LEVELS = (
    Level("Lisière des fougères", 56,
          ((12, 16, 1), (35, 40, 1)), ((35, 43, 3),),
          ((24, 26), (45, 47)), ((19, "skeleton"), (30, "crawler"), (43, "bat")), ((8, "double_jump"),)),
    Level("Ruines de la forêt", 72,
          ((13, 21, 1), (16, 19, 2), (44, 51, 1), (47, 49, 2)),
          ((20, 27, 3), (49, 56, 3)), ((31, 34), (60, 63)),
          ((10, "crawler"), (27, "bat"), (39, "skeleton"), (56, "bat"), (67, "crawler")), ((7, "dash"),), (12, 22, 43, 52)),
    Level("Sanctuaire du golem", 84,
          ((17, 22, 1), (39, 46, 1), (42, 44, 2)),
          ((22, 28, 2), (44, 50, 3)), ((29, 32), (54, 57)),
          ((12, "skeleton"), (31, "bat"), (36, "crawler"), (52, "bat"), (61, "skeleton")), ((8, "wall_jump"),), (65, 68, 78, 81), 76, "ruins"),
    Level("Marais des lueurs", 62,
          ((13, 17, 1), (33, 38, 1)), ((17, 23, 2), (45, 52, 2)),
          ((25, 28), (39, 42)), ((10, "wisp"), (30, "crawler"), (31, "bat"), (54, "wisp")),
          (), (32, 44), theme="marsh"),
    Level("Grottes de givre", 72,
          ((15, 20, 1), (18, 20, 2), (32, 36, 1)), ((20, 28, 3), (36, 46, 2)),
          ((25, 28), (49, 52)), ((11, "wisp"), (30, "hopper"), (47, "bat"), (56, "skeleton")),
          (), (59, 68), 63, "frost", "moth"),
    Level("Citadelle des braises", 82,
          ((14, 20, 1), (17, 19, 2), (41, 47, 1)), ((20, 28, 3), (44, 52, 2)),
          ((30, 33), (54, 57)), ((10, "hopper"), (35, "crawler"), (38, "skeleton"),
                               (53, "wisp"), (61, "hopper")),
          (), (65, 77), 73, "ember", "sentinel"),
)
