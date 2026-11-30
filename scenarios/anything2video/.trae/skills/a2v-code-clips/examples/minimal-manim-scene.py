"""Manim 0.19 Cairo完整接口模板；当前源总帧由正常捕获入口显式传入。"""
from fractions import Fraction
import os

from manim import Circle, Dot, Scene, ValueTracker, VGroup, config, linear
import numpy as np


class MinimalScene(Scene):
    def construct(self):
        count = int(os.environ.get("A2V_SCENE_COUNT", "360"))
        fps = Fraction(str(config.frame_rate))
        if count <= 0 or fps <= 0:
            raise ValueError("源帧数和帧率须为正数")
        duration = float(Fraction(count) / fps)
        clock = ValueTracker(0)
        starts = [np.array([-3.3, 1.2, 0]), np.array([0.4, -1.1, 0]),
                  np.array([3.1, 0.9, 0])]
        targets = [np.array([-1.7, 0, 0]), np.array([0, 0, 0]), np.array([1.7, 0, 0])]
        rings = VGroup(*(Circle(radius=0.42, color="#5ED8FF").move_to(p) for p in targets))
        self.add(rings)
        for start, target in zip(starts, targets):
            dot = Dot(start, radius=0.2, color="#5ED8FF")

            def update(mob, a=start.copy(), b=target.copy()):
                u = min(1.0, clock.get_value() / max(0.001, min(1.5, duration)))
                eased = u * u * (3 - 2 * u)
                mob.move_to(a + (b - a) * eased)

            dot.add_updater(update)
            self.add(dot)
        self.play(clock.animate.set_value(duration), run_time=duration, rate_func=linear)
