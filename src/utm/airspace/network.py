"""SectorNetwork: partitions a Grid into Sectors and tracks their adjacency."""

from __future__ import annotations

from dataclasses import dataclass, field

from utm.airspace.grid import Cell, Grid
from utm.airspace.sector import Sector


@dataclass
class SectorNetwork:
    grid: Grid
    sectors: dict[str, Sector]
    adjacency: dict[str, set[str]] = field(default_factory=dict)
    _xy_lookup: dict[tuple[int, int], str] = field(default_factory=dict, repr=False)

    def __post_init__(self) -> None:
        if not self._xy_lookup:
            for sector in self.sectors.values():
                for x in range(sector.x_min, sector.x_max):
                    for y in range(sector.y_min, sector.y_max):
                        self._xy_lookup[(x, y)] = sector.sector_id

    def sector_for_cell(self, cell: Cell) -> str | None:
        x, y, _z = cell
        return self._xy_lookup.get((x, y))

    def neighbors_of(self, sector_id: str) -> set[str]:
        return self.adjacency.get(sector_id, set())

    @classmethod
    def tile(cls, grid: Grid, rows: int, cols: int) -> SectorNetwork:
        if grid.width % cols != 0 or grid.height % rows != 0:
            raise ValueError(
                f"grid {grid.width}x{grid.height} not evenly divisible into {rows}x{cols} sectors"
            )
        tile_w = grid.width // cols
        tile_h = grid.height // rows

        sectors: dict[str, Sector] = {}
        grid_ids: list[list[str]] = [[""] * cols for _ in range(rows)]
        for r in range(rows):
            for c in range(cols):
                sector_id = f"r{r}c{c}"
                sectors[sector_id] = Sector(
                    sector_id=sector_id,
                    x_min=c * tile_w,
                    x_max=(c + 1) * tile_w,
                    y_min=r * tile_h,
                    y_max=(r + 1) * tile_h,
                )
                grid_ids[r][c] = sector_id

        adjacency: dict[str, set[str]] = {sid: set() for sid in sectors}
        for r in range(rows):
            for c in range(cols):
                sid = grid_ids[r][c]
                if r > 0:
                    adjacency[sid].add(grid_ids[r - 1][c])
                if r < rows - 1:
                    adjacency[sid].add(grid_ids[r + 1][c])
                if c > 0:
                    adjacency[sid].add(grid_ids[r][c - 1])
                if c < cols - 1:
                    adjacency[sid].add(grid_ids[r][c + 1])

        return cls(grid=grid, sectors=sectors, adjacency=adjacency)
