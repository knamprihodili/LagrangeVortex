import unittest
import numpy as np
import src.config as cfg
from src.engine import LagrangePhysics


class PhysicsTests(unittest.TestCase):
    def setUp(self):
        np.random.seed(42)
        self.engine = LagrangePhysics(64)

    def test_force_matches_potential(self):
        engine = self.engine
        x = np.array([-engine.mu, -engine.mu + 0.01, 1.0 - engine.mu + 0.02, 0.4, -0.8])
        y = np.array([0.0, 0.005, -0.01, 0.7, -0.3])
        h = 1e-6
        ax, ay = engine.accel(x, y, 0.0, 0.0)
        dx = (engine.potential(x + h, y) - engine.potential(x - h, y)) / (2.0 * h)
        dy = (engine.potential(x, y + h) - engine.potential(x, y - h)) / (2.0 * h)
        np.testing.assert_allclose(ax, -dx, rtol=1e-6, atol=1e-7)
        np.testing.assert_allclose(ay, -dy, rtol=1e-6, atol=1e-7)

    def test_lagrange_points_are_equilibria(self):
        for mu in [0.0005, 0.00095, 0.01215, 0.03852, 0.1085, 0.28, 0.3]:
            with self.subTest(mu=mu):
                self.engine.set_mu(mu)
                for x, y in self.engine.get_lagrange_points().values():
                    ax, ay = self.engine.accel(x, y, 0.0, 0.0)
                    self.assertLess(np.hypot(ax, ay), 1e-8)

    def test_jacobi_is_conserved_near_l4_l5(self):
        self.engine.spawn_trojans(spread=0.001)
        for _ in range(round(40 / cfg.DT)):
            self.engine.step()
        self.assertLess(self.engine.jacobi_error().max(), 1e-10)

    def test_smaller_step_reduces_error(self):
        errors = []
        for dt in (0.008, cfg.DT):
            np.random.seed(42)
            self.engine.spawn_l1_stream()
            for _ in range(round(8 / dt)):
                self.engine.step(dt)
            errors.append(self.engine.jacobi_error())
        self.assertLess(errors[1].max(), errors[0].max())
        self.assertLess(np.median(errors[1]), np.median(errors[0]) / 10)

    def test_new_distribution_resets_jacobi(self):
        for spawn in (self.engine.spawn_trojans, self.engine.spawn_l1_stream, self.engine.spawn_horseshoe):
            self.engine.vx += 1.0
            spawn()
            np.testing.assert_array_equal(self.engine.jacobi_error(), 0.0)

    def test_mass_change_resets_jacobi(self):
        self.engine.spawn_trojans()
        self.engine.vx += 1.0
        self.engine.set_mu(0.1)
        np.testing.assert_array_equal(self.engine.jacobi_error(), 0.0)

    def test_spawn_preserves_other_references(self):
        self.engine.spawn_trojans()
        self.engine.vx += 1.0
        before = self.engine.jacobi_error().copy()
        self.engine.cursor = 60
        self.engine.spawn_at(0.1, 0.2, count=8)
        error = self.engine.jacobi_error()
        np.testing.assert_array_equal(error[np.r_[60:64, 0:4]], 0.0)
        np.testing.assert_array_equal(error[4:60], before[4:60])


if __name__ == '__main__':
    unittest.main()
