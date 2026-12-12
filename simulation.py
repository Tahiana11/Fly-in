"""Visual simulation of the drone plans, drawn with raylib."""

from network import Network, Zone
from drone import Drone
from step import Step
import pyray as pr


class Simulation:
    """Animated window showing the network and the moving drones."""

    def __init__(self, network: Network, plans: list[list[Step]]) -> None:
        """Prepare the animation state and the drones.

        Args:
            network: Network to display.
            plans: plans[i] is the list of Step of drone i.
        """
        self.win_w, self.win_h = 1280, 750
        self.net = network

        self.scale: int = 150
        self.offset_y: int = 300
        self.offset_x: int = 100

        self.turn: int = 0
        self.anim: float = 0.0
        self.pause: bool = False
        self.turn_duration: float = 1
        self.playing: bool = False

        self.moves_by_turn: dict[int, list[tuple[int, Step]]] = {}
        for drone_id, path in enumerate(plans):
            for step in path:
                self.moves_by_turn.setdefault(step.turn, []).append(
                    (drone_id, step)
                )
        self.total_turns: int = max(self.moves_by_turn, default=0)

        self.drones: list[Drone] = []
        start = self.net.get_zone(self.net.start)
        start_x, start_y = self.get_position(start)
        for i in range(self.net.nb_drones):
            drone = Drone(i, start_x, start_y, start)
            self.drones.append(drone)

    def get_color(self, color: str | None) -> pr.Color:
        """Convert a color name of the map into a raylib color.

        Args:
            color: Color name, or None.

        Returns:
            The matching raylib color (brown by default).
        """
        colors: dict[str | None, pr.Color] = {
            "green": pr.GREEN,
            "red": pr.RED,
            "yellow": pr.YELLOW,
            "gray": pr.GRAY,
            "white": pr.WHITE,
            "blue": pr.BLUE,
            "crimson": pr.RED,
            "orange": pr.ORANGE,
            "gold": pr.GOLD,
            "maroon": pr.MAROON,
            "purple": pr.PURPLE,
            "cyan": pr.SKYBLUE,
            "magenta": pr.MAGENTA,
            "lime": pr.LIME,
            "black": pr.DARKGRAY,
            "brown": pr.BROWN,
            "cramoisie": pr.Color(220, 20, 60, 255),
            "darkred": pr.Color(139, 0, 0, 255),
            "rainbow": pr.Color(148, 0, 211, 255)
        }
        return colors.get(color, pr.BROWN)

    def get_position(self, zone: Zone) -> tuple[float, float]:
        """Convert the coordinates of a zone into screen pixels.

        Args:
            zone: Zone to locate.

        Returns:
            The (x, y) position in pixels.
        """
        x = self.offset_x + zone.x * self.scale
        y = self.offset_y + zone.y * self.scale
        return (x, y)

    def draw_drones(self) -> None:
        """Draw every drone."""
        for drone in self.drones:
            drone.draw_drones()

    def start_turn(self) -> None:
        """Tell every drone that moves this turn where to go."""
        next_turn = self.turn + 1
        for drone_id, step in self.moves_by_turn.get(next_turn, []):
            drone = self.drones[drone_id]
            src = self.net.get_zone(step.source)
            dst = self.net.get_zone(step.destination)
            if step.in_transit:
                sx, sy = self.get_position(src)
                dx, dy = self.get_position(dst)
                target_pos = ((sx + dx) / 2, (sy + dy) / 2)
            else:
                target_pos = self.get_position(dst)
            drone.start_move(dst, target_pos, step.in_transit)
        self.anim = 0.0
        self.playing = True

    def turn_finish(self) -> None:
        """Snap every moving drone on its destination, go to next turn."""
        for drone in self.drones:
            if drone.is_moving:
                drone.finish_move()
        self.turn += 1
        self.playing = False

    def update(self) -> None:
        """Advance the animation by one frame and handle the pause key."""
        for drone in self.drones:
            drone.update()

        if pr.is_key_pressed(pr.KeyboardKey.KEY_SPACE):
            self.pause = not self.pause
        if self.pause or self.turn >= self.total_turns:
            return

        if not self.playing:
            self.start_turn()

        self.anim += pr.get_frame_time() / self.turn_duration
        progress = min(self.anim, 1.0)
        smooth = progress * progress * (3 - 2 * progress)
        for drone in self.drones:
            if drone.is_moving:
                drone.set_progress(smooth)
        if self.anim >= 1.0:
            self.turn_finish()

    def draw_hubs(self) -> None:
        """Draw every zone with its name."""
        hub_size = 70
        half_size = hub_size / 2

        for zone in self.net.zones.values():
            cx, cy = self.get_position(zone)
            x = cx - half_size
            y = cy - half_size

            color = self.get_color(zone.color)
            square = pr.Rectangle(x, y, hub_size, hub_size)

            pr.draw_rectangle_rounded(square, 0.6, 16, color)
            pr.draw_rectangle_rounded_lines(square, 0.6, 16, pr.WHITE)

            pr.draw_text(
                zone.name,
                int(cx - 20),
                int(cy + half_size + 5),
                10,
                pr.WHITE
            )

    def draw_connection(self) -> None:
        """Draw every link between zones."""
        for link in self.net.links.values():
            zone_a = self.net.get_zone(link.a)
            zone_b = self.net.get_zone(link.b)
            x, y = self.get_position(zone_a)
            z, t = self.get_position(zone_b)
            pr.draw_line_ex(
                pr.Vector2(x, y),
                pr.Vector2(z, t),
                3.0,
                pr.GRAY
            )

    def draw_hud(self) -> None:
        """Draw the turn counter, the delivered count and the status."""
        status = "PAUSE" if self.pause else "SPACE: pause"
        done = sum(d.hub == self.net.end for d in self.drones)
        pr.draw_text(
            f"Turn {self.turn}/{self.total_turns}   "
            f"Delivered {done}/{self.net.nb_drones}   {status}",
            10, 10, 20, pr.RAYWHITE
        )

    def run(self) -> None:
        """Open the window and run the main loop until it is closed."""
        pr.set_trace_log_level(pr.TraceLogLevel.LOG_NONE)
        pr.init_window(self.win_w, self.win_h, "Fly-in")
        pr.set_target_fps(60)
        camera = pr.Camera2D(
            pr.Vector2(0, 0),
            pr.Vector2(0, 0),
            0.0, 1.0
        )

        while not pr.window_should_close():
            wheel_move = pr.get_mouse_wheel_move()
            if wheel_move != 0:
                camera.zoom += wheel_move * 0.1
                camera.zoom = max(0.7, min(camera.zoom, 1.5))

            if pr.is_mouse_button_down(pr.MouseButton.MOUSE_BUTTON_LEFT):
                delta = pr.get_mouse_delta()
                camera.target.x -= delta.x / camera.zoom
                camera.target.y -= delta.y / camera.zoom

            self.update()
            pr.begin_drawing()
            pr.clear_background(pr.BLACK)

            pr.begin_mode_2d(camera)

            self.draw_connection()
            self.draw_hubs()
            self.draw_drones()

            pr.end_mode_2d()
            self.draw_hud()
            pr.end_drawing()

        pr.close_window()
