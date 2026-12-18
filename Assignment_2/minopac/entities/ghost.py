"""Ghost entity definitions (behavior to be implemented by students)."""

import pygame
import random

from ..constants import GHOST_FRIGHTENED_SPEED_SCALE, GHOST_MOVE_TIME, TILE_SIZE
from ..maze import Maze
from ..sprites import get_eaten_sprite, get_frightened_sprite, get_ghost_sprite
from ..vector import Vec2, vec_distance, vec_lerp


class Ghost:
    """Placeholder ghost entity; fill in movement, AI, and drawing behavior."""
    color = (255, 0, 0)
    def __init__(self, maze:Maze, spawn_tile:tuple)-> None:
        self.maze = maze
        self.spawn_tile = spawn_tile
        self.grid_pos: tuple[int, int] = self.spawn_tile
        self.target_grid_pos: tuple[int, int] | None = None
        self.pixel_pos: Vec2 = self.maze.grid_to_pixel(self.grid_pos)
        self.lives = 1
        self.movement_speed = GHOST_MOVE_TIME        
        self.current_direction = (1, 0)
        self.next_direction: tuple[int, int] | None = None
        self.movement_elapsed = 0.0
        self.frightened = False
        self.eaten = False


    def draw(self, surface: pygame.Surface) -> None:
        """Blit the player sprite centered on the current pixel position.
        Args:
            surface (pygame.Surface): Destination surface to draw onto.
        """
        if self.eaten:
            ghost_surface = get_eaten_sprite()
        elif self.frightened:
            ghost_surface = get_frightened_sprite()
        else:
            ghost_surface = get_ghost_sprite(self.color)

        ghost_pos =  self.pixel_pos
        ghost_rect = ghost_surface.get_rect(center=ghost_pos)
        surface.blit(ghost_surface, ghost_rect)



    def can_move(self, direction: tuple[int, int]) -> bool:
        """Check if a move in ``direction`` is possible.

        Args:
            direction (tuple[int, int]): Desired movement direction.

        Returns:
            bool: ``True`` if the move is possible, ``False`` otherwise.
        """        
        target = self.maze.get_cell_in_direction(self.grid_pos, direction)
        if target is None or self.maze.is_wall(target):
            return False
        
        return True

    def plan_next_move(self, player)->None:

        directions = [(1, 0), (0, 1), (-1, 0), (0, -1)]
        for direction in directions:
            if self.can_move(direction):
                self.current_direction = direction
                break
                
        else:
            return
        self.target_grid_pos = self.maze.get_cell_in_direction(self.grid_pos, self.current_direction)
        self.movement_elapsed = 0.0

    def flee(self, player) -> None:
        directions = [(1, 0), (0, 1), (-1, 0), (0, -1)]
        best_tile = None
        max_distance = -1
        for direction in directions:
            if self.can_move(direction):
                next_tile = self.maze.get_cell_in_direction(self.grid_pos, direction)
                path = self.maze.find_shortest_path(next_tile, player.grid_pos)
                if path and len(path) > max_distance:
                    max_distance = len(path)
                    best_tile = next_tile
        if best_tile is not None:
            self.target_grid_pos = best_tile
            self.movement_elapsed = 0.0

    def return_home(self) -> None:
        if self.grid_pos == self.spawn_tile:
            self.reset()
            return
        
        path = self.maze.find_shortest_path(self.grid_pos, self.spawn_tile)
        
        if path and len(path) > 1:
            self.target_grid_pos = path[1]
            self.movement_elapsed = 0.0

    def _update_interpolation(self, dt: float) -> None:
        """Update movement interpolation and pixel position.

        Args:
            dt (float): Delta time since the previous frame in seconds.
        """
        if self.target_grid_pos is None:
            #self.current_direction = (1, 0)
            return

        if self.eaten:
            dt *= 2
        elif self.frightened:
            dt /= GHOST_FRIGHTENED_SPEED_SCALE
        
        self.movement_elapsed = min(self.movement_elapsed + dt, self.movement_speed)
        
        progress = self.movement_elapsed / self.movement_speed
        self.pixel_pos = self.maze.interpolate_pixel_position(self.grid_pos, self.target_grid_pos, progress)
        
        if self.movement_elapsed >= self.movement_speed:
            self.grid_pos = self.target_grid_pos
            self.target_grid_pos = None
            self.movement_elapsed = 0.0

    def _try_start_move(self) -> None:
        """Attempt to start a queued or current direction move if ready."""
        if self.next_direction is not None and self.can_move(self.next_direction):
            self.current_direction = self.next_direction
            self.next_direction = None

        if self.current_direction is not None and self.can_move(self.current_direction):
            self.facing = self.current_direction
            self.movement_elapsed = 0.0
            self.target_grid_pos = self.maze.get_cell_in_direction(self.grid_pos, self.current_direction)

    def update(self, dt: float) -> None:
        """Advance movement interpolation and handle queued movement.
        Args:
            dt (float): Delta time since the previous frame in seconds.
        """
        self._update_interpolation(dt)

    def reset(self) -> None:
        """Return the ghost to the spawn tile and reset interpolation timers."""
        self.grid_pos = self.spawn_tile
        self.target_grid_pos = None
        self.pixel_pos = self.maze.grid_to_pixel(self.grid_pos)
        self.movement_elapsed = 0.0
        self.current_direction = None
        self.next_direction = None

        self.frightened = False
        self.eaten = False
        self.movement_speed = GHOST_MOVE_TIME

    def frighten(self) -> None:
        if not self.eaten:
            self.frightened = True

    def end_fright(self) -> None:
        self.frightened = False

    def _valid_options(self):
        directions = [(1, 0), (0, 1), (-1, 0), (0, -1)]
        options = []
        for direction in directions:
            if self.can_move(direction):
                options.append(direction)
        return options



# TODO: Implement the Ghost class
class ChaserGhost(Ghost):
    color = (255,0,0)
    def plan_next_move(self, player) -> None:
        path = self.maze.find_shortest_path(self.grid_pos, player.grid_pos)
        if path and len(path) > 1:
            self.target_grid_pos = path[1]
            self.movement_elapsed = 0.0

class AmbushGhost(Ghost):
    color = (255, 182, 193)
    def plan_next_move(self, player) -> None:
        direction = player.current_direction or player.facing
        target = player.grid_pos
        for i in range(3):
            next_tile = self.maze.get_cell_in_direction(target, direction)
            if next_tile is None or self.maze.is_wall(next_tile):
                break
            target = next_tile
        path = self.maze.find_shortest_path(self.grid_pos, target)
        if path and len(path) > 1:
            self.target_grid_pos = path[1]
            self.movement_elapsed = 0.0

class RandomGhost(Ghost):
    color = (0, 255, 255)
    def plan_next_move(self, player) -> None:
        options = self._valid_options()

        if not options:
            return
        
        if self.current_direction is not None:
            dx, dy = self.current_direction
            reverse = (-dx, -dy)

            if reverse in options and len(options) > 1:
                options.remove(reverse)

        self.current_direction = random.choice(options)
        self.target_grid_pos = self.maze.get_cell_in_direction(self.grid_pos, self.current_direction)
        self.movement_elapsed = 0.0

class SpeedUpGhost(ChaserGhost):
    color = (255, 165, 0)

    def __init__(self, maze: Maze, spawn_tile: tuple) -> None:
        super().__init__(maze, spawn_tile)
        self.time_elapsed = 0.0
        self.movement_speed = GHOST_MOVE_TIME * 2

    def update(self, dt: float) -> None:
        self.time_elapsed += dt
        progress = min(self.time_elapsed / 60, 1.0)
        self.movement_speed = GHOST_MOVE_TIME * (2 - progress)

        super().update(dt)

    def reset(self) -> None:
        super().reset()
        self.time_elapsed = 0.0
        self.movement_speed = GHOST_MOVE_TIME * 2

    def plan_next_move(self, player) -> None:
        path = self.maze.find_shortest_path(self.grid_pos, player.grid_pos)

        if path and len(path) > 1:
            self.target_grid_pos = path[1]
            self.movement_elapsed = 0.0

