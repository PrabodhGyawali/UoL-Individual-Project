"""Pygame playback of planned multi-agent paths on a grid.

Decoupled from benchmarking: call run_playback(grid, requests, plans).
Nothing here imports the benchmark script.
"""

from __future__ import annotations

import colorsys

from utm.airspace.grid import Cell, Grid
from utm.solvers.base import AgentRequest
from utm.solvers.spacetime_astar import Path

PlansByPlanner = dict[str, dict[str, Path]]

FPS = 2
CELL_PX = 36


def agent_color(i: int, n: int) -> tuple[int, int, int]:
    h = (i / max(n, 1)) % 1.0
    r, g, b = colorsys.hsv_to_rgb(h, 0.75, 0.95)
    return int(r * 255), int(g * 255), int(b * 255)


def cell_at_draw(path: Path, t: int, hide_done: bool) -> Cell | None:
    """Cell to draw at time t. If hide_done, finished agents (t >= end) vanish."""
    if t < path.start_time:
        return None
    if hide_done and t >= path.end_time:
        return None
    cell = path.cell_at(t)
    if cell is not None:
        return cell
    if path.cells:
        return path.cells[-1]
    return None


def run_playback(
    grid: Grid,
    requests: list[AgentRequest],
    plans: PlansByPlanner,
) -> None:
    """Animate planned paths.

    Keys: SPACE pause, ←/→ step, N next planner, H toggle hide-done,
    R reset, ESC quit.
    """
    try:
        import pygame
    except ImportError as exc:
        raise SystemExit(
            "pygame is required for playback. Install with: pip install pygame"
        ) from exc

    planner_names = list(plans.keys())
    if not planner_names:
        print("nothing to play back")
        return

    n_agents = len(requests)
    colors = {
        r.agent_id: agent_color(i, n_agents) for i, r in enumerate(requests)
    }

    margin = 8
    panel_w = 200
    grid_w = grid.width * CELL_PX + 2 * margin
    grid_h = grid.height * CELL_PX + 2 * margin
    w = grid_w + panel_w
    h = max(grid_h, 280)

    pygame.init()
    screen = pygame.display.set_mode((w, h))
    pygame.display.set_caption("MAPF path playback")
    clock = pygame.time.Clock()
    font = pygame.font.SysFont("dejavusans", 15)
    font_small = pygame.font.SysFont("dejavusans", 13)

    planner_idx = 0
    t = 0
    paused = False
    running = True
    hide_done = True

    def max_t_for(path_map: dict[str, Path]) -> int:
        if not path_map:
            return 0
        return max(p.end_time for p in path_map.values())

    def draw_panel(lines: list[str]) -> None:
        panel_x = grid_w
        pygame.draw.rect(screen, (18, 18, 22), (panel_x, 0, panel_w, h))
        pygame.draw.line(screen, (50, 50, 58), (panel_x, 0), (panel_x, h), 1)
        y = margin
        for text in lines:
            small = text.startswith(" ") or text.startswith("·")
            use_font = font_small if small else font
            col = (140, 140, 150) if small else (220, 220, 220)
            screen.blit(use_font.render(text, True, col), (panel_x + 10, y))
            y += 17 if small else 20

    while running:
        name = planner_names[planner_idx]
        path_map = plans[name]
        t_max = max_t_for(path_map)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == pygame.K_SPACE:
                    paused = not paused
                elif event.key == pygame.K_RIGHT:
                    t = min(t + 1, t_max)
                    paused = True
                elif event.key == pygame.K_LEFT:
                    t = max(t - 1, 0)
                    paused = True
                elif event.key == pygame.K_n:
                    planner_idx = (planner_idx + 1) % len(planner_names)
                    t = 0
                    paused = False
                elif event.key == pygame.K_h:
                    hide_done = not hide_done
                elif event.key == pygame.K_r:
                    t = 0

        screen.fill((24, 24, 28))

        origin_x = margin
        origin_y = margin
        for x in range(grid.width):
            for y in range(grid.height):
                for z in range(grid.layers):
                    cell = (x, y, z)
                    if not grid.is_free(cell):
                        color = (50, 30, 30)
                    else:
                        base = 40 + z * 12
                        color = (base, base, base + 8)
                    rect = pygame.Rect(
                        origin_x + x * CELL_PX,
                        origin_y + (grid.height - 1 - y) * CELL_PX,
                        CELL_PX - 1,
                        CELL_PX - 1,
                    )
                    pygame.draw.rect(screen, color, rect)

        for req in requests:
            gx, gy, _gz = req.goal
            cx = origin_x + gx * CELL_PX + CELL_PX // 2
            cy = origin_y + (grid.height - 1 - gy) * CELL_PX + CELL_PX // 2
            pygame.draw.circle(
                screen, (80, 80, 90), (cx, cy), max(3, CELL_PX // 6), 1
            )

            if req.agent_id not in path_map:
                sx, sy, _sz = req.start
                cx = origin_x + sx * CELL_PX + CELL_PX // 2
                cy = origin_y + (grid.height - 1 - sy) * CELL_PX + CELL_PX // 2
                pygame.draw.circle(
                    screen, (90, 90, 90), (cx, cy), max(4, CELL_PX // 4)
                )

        active = 0
        for aid, path in path_map.items():
            cell = cell_at_draw(path, t, hide_done)
            if cell is None:
                continue
            active += 1
            x, y, z = cell
            cx = origin_x + x * CELL_PX + CELL_PX // 2
            cy = origin_y + (grid.height - 1 - y) * CELL_PX + CELL_PX // 2
            radius = max(5, CELL_PX // 3 - (z if grid.layers > 1 else 0))
            pygame.draw.circle(screen, colors[aid], (cx, cy), radius)
            if not hide_done and t >= path.end_time:
                pygame.draw.circle(screen, (255, 255, 255), (cx, cy), radius, 1)

        success = len(path_map)
        status = "paused" if paused else "play"
        done_mode = "hide-done" if hide_done else "hold-done"
        draw_panel(
            [
                "Planner",
                f"  {name}",
                "",
                f"t = {t} / {t_max}",
                f"on-grid = {active}",
                f"planned = {success}/{n_agents}",
                f"[{status}]",
                f"[{done_mode}]",
                "",
                "Controls",
                "· SPACE  pause",
                "· ← / →  step",
                "· N  next planner",
                "· H  hide/hold done",
                "· R  reset t",
                "· ESC  quit",
            ]
        )

        pygame.display.flip()

        if not paused and t < t_max:
            t += 1
        clock.tick(FPS)

    pygame.quit()
