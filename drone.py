"""Drone sprite: position, animation state and drawing."""

from network import Zone
import math
import pyray as pr


class Drone:
    """A drone animated on the screen."""

    def __init__(
            self,
            drone_id: int,
            x: float,
            y: float,
            start: Zone
    ) -> None:
        """Create a drone sitting on the start zone.

        Args:
            drone_id: Zero-based identifier of the drone.
            x: Initial x position in pixels.
            y: Initial y position in pixels.
            start: Zone where the drone begins.
        """
        self.hub = start.name
        self.id = drone_id
        self.path: list[str] = []
        self.idx = 0
        self.target: str | None = None
        self.x = x
        self.y = y
        self.p0 = (x, y)
        self.p1 = (x, y)

        self.propeller_blades = 4
        self.propeller_angle = 180.0
        self.propeller_speed = 12.0
        self.propeller_radius = 7.0

        self.route_index = 0
        self.next_hub: str | None = None
        self.is_moving = False
        self.in_transit = False
        self.is_arrived = False

    def set_progress(self, t: float) -> None:
        """Place the drone between its start and end positions.

        Args:
            t: Progress of the move, clamped to [0, 1].
        """
        t = max(0.0, min(t, 1.0))

        self.x = self.p0[0] + (self.p1[0] - self.p0[0]) * t
        self.y = self.p0[1] + (self.p1[1] - self.p0[1]) * t

    def start_move(
            self,
            target: Zone,
            target_pos: tuple[float, float],
            in_transit: bool = False,
    ) -> None:
        """Begin a move toward a target.

        Args:
            target: Zone the drone is going to.
            target_pos: Screen position to reach at the end of the turn.
            in_transit: True to stop half-way (restricted zone).
        """
        self.p0 = (self.x, self.y)
        self.p1 = target_pos
        self.is_moving = True
        self.in_transit = in_transit
        self.target = target.name

    def finish_move(self) -> None:
        """Snap the drone on its destination and end the current move."""
        if self.target is not None and not self.in_transit:
            self.hub = self.target

        self.x, self.y = self.p1
        self.target = None
        self.is_moving = False

    def update(self) -> None:
        """Rotate the propellers by one frame."""
        self.propeller_angle = (
            self.propeller_angle + self.propeller_speed
        ) % 360.0

    def draw_drones(self) -> None:
        """Draw the drone (arms, propellers, body and label)."""
        bob = math.sin(pr.get_time() * 3.0 + self.id) * 3.0
        center = pr.Vector2(self.x, self.y + bob)
        scale = 1.5
        arm_length = 16.0 * scale
        body_radius = 9.0 * scale

        motor_positions: list[pr.Vector2] = []
        for arm_deg in [45.0, 135.0, 225.0, 315.0]:
            rad = math.radians(arm_deg)
            motor_pos = pr.Vector2(
                center.x + math.cos(rad) * arm_length,
                center.y + math.sin(rad) * arm_length,
            )
            motor_positions.append(motor_pos)
            pr.draw_line_ex(center, motor_pos, 2.5, pr.Color(70, 80, 95, 255))

        blade_color = pr.fade(pr.SKYBLUE, 1.0)
        prop_r = self.propeller_radius * scale
        angle_step = 360.0 / self.propeller_blades

        for motor_pos in motor_positions:
            pr.draw_circle_v(motor_pos, prop_r, pr.fade(pr.SKYBLUE, 0.15))
            pr.draw_circle_v(motor_pos, 3.0 * scale, pr.Color(40, 45, 55, 255))

            for blade_idx in range(self.propeller_blades):
                blade_rad = math.radians(
                    self.propeller_angle + blade_idx * angle_step
                )
                blade_end = pr.Vector2(
                    motor_pos.x + math.cos(blade_rad) * prop_r,
                    motor_pos.y + math.sin(blade_rad) * prop_r,
                )
                pr.draw_line_ex(motor_pos, blade_end, 1.5, blade_color)

        pr.draw_circle_v(center, body_radius, pr.Color(50, 60, 75, 255))
        pr.draw_ring(
            center,
            body_radius - 2.0,
            body_radius,
            0,
            360,
            24,
            pr.Color(20, 25, 35, 255)
        )

        pr.draw_circle_v(center, 3.0 * scale, pr.Color(0, 220, 130, 255))

        label = f"D{self.id + 1}"
        pr.draw_rectangle(
            int(center.x) - 14,
            int(center.y) - 43,
            28,
            16,
            pr.fade(pr.BLACK, 0.6)
        )
        pr.draw_text(
            str(label),
            int(center.x) - 10,
            int(center.y) - 41,
            12,
            pr.RAYWHITE
        )
