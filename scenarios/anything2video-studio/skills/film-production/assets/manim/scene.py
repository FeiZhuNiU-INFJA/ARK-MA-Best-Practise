from manim import Circle, Dot, MoveAlongPath, Scene, linear


class Orbit(Scene):
    def construct(self):
        orbit = Circle(radius=2, color="#57C9DB")
        marker = Dot(orbit.get_start(), radius=0.18, color="#FFCA68")
        self.add(orbit, marker)
        self.play(MoveAlongPath(marker, orbit), run_time=2, rate_func=linear)
