import numpy as np


class LagrangePhysics:
    def __init__(self, num_particles, mu=0.01215):
        self.N = num_particles
        self.mu = mu
        self.k_cor = 1.0

        self.x = np.zeros(self.N)
        self.y = np.zeros(self.N)
        self.vx = np.zeros(self.N)
        self.vy = np.zeros(self.N)

        self.cursor = 0

    def accel(self, x, y, vx, vy):
        mu = self.mu
        dx1 = x + mu
        dx2 = x - 1.0 + mu

        # небольшое сглаживание, чтобы частицы не улетали в бесконечность у центров масс
        r1_3 = np.maximum(dx1**2 + y**2, 1e-3) ** 1.5
        r2_3 = np.maximum(dx2**2 + y**2, 1e-3) ** 1.5

        ax = 2.0 * self.k_cor * vy + x - (1.0 - mu) * dx1 / r1_3 - mu * dx2 / r2_3
        ay = -2.0 * self.k_cor * vx + y - (1.0 - mu) * y / r1_3 - mu * y / r2_3
        return ax, ay

    def step(self, dt=0.008):
        x, y, vx, vy = self.x, self.y, self.vx, self.vy

        ax1, ay1 = self.accel(x, y, vx, vy)

        vx2 = vx + 0.5 * dt * ax1
        vy2 = vy + 0.5 * dt * ay1
        ax2, ay2 = self.accel(x + 0.5 * dt * vx, y + 0.5 * dt * vy, vx2, vy2)

        vx3 = vx + 0.5 * dt * ax2
        vy3 = vy + 0.5 * dt * ay2
        ax3, ay3 = self.accel(x + 0.5 * dt * vx2, y + 0.5 * dt * vy2, vx3, vy3)

        vx4 = vx + dt * ax3
        vy4 = vy + dt * ay3
        ax4, ay4 = self.accel(x + dt * vx3, y + dt * vy3, vx4, vy4)

        self.x += (dt / 6.0) * (vx + 2 * vx2 + 2 * vx3 + vx4)
        self.y += (dt / 6.0) * (vy + 2 * vy2 + 2 * vy3 + vy4)
        self.vx += (dt / 6.0) * (ax1 + 2 * ax2 + 2 * ax3 + ax4)
        self.vy += (dt / 6.0) * (ay1 + 2 * ay2 + 2 * ay3 + ay4)

    def get_lagrange_points(self):
        mu = self.mu

        # dU/dx = 0 на оси y = 0
        def f(x):
            d1 = x + mu
            d2 = x - 1.0 + mu
            return x - (1.0 - mu) * np.sign(d1) / (d1**2) - mu * np.sign(d2) / (d2**2)

        def solve_bisect(a, b):
            for _ in range(35):
                m = 0.5 * (a + b)
                if f(a) * f(m) <= 0:
                    b = m
                else:
                    a = m
            return 0.5 * (a + b)

        x_l3 = solve_bisect(-1.5, -mu - 1e-4)
        x_l1 = solve_bisect(-mu + 1e-4, 1.0 - mu - 1e-4)
        x_l2 = solve_bisect(1.0 - mu + 1e-4, 2.0)

        h = np.sqrt(3.0) / 2.0
        return {
            "L1": (x_l1, 0.0),
            "L2": (x_l2, 0.0),
            "L3": (x_l3, 0.0),
            "L4": (0.5 - mu, h),
            "L5": (0.5 - mu, -h)
        }

    def spawn_trojans(self, spread=0.055):
        half = self.N // 2
        x0 = 0.5 - self.mu
        y0 = np.sqrt(3.0) / 2.0

        self.x[:half] = np.random.normal(x0, spread, half)
        self.y[:half] = np.random.normal(y0, spread, half)

        self.x[half:] = np.random.normal(x0, spread, self.N - half)
        self.y[half:] = np.random.normal(-y0, spread, self.N - half)

        self.vx.fill(0.0)
        self.vy.fill(0.0)

    def spawn_l1_stream(self):
        x_l1, _ = self.get_lagrange_points()["L1"]
        self.x = np.random.normal(x_l1, 0.08, self.N)
        self.y = np.random.normal(0.0, 0.08, self.N)
        self.vx = np.random.normal(0.0, 0.05, self.N)
        self.vy = np.random.normal(0.0, 0.05, self.N)

    def spawn_horseshoe(self):
        phi = np.random.uniform(0.15, 2 * np.pi - 0.15, self.N)
        r = np.random.normal(1.0, 0.025, self.N)

        self.x = r * np.cos(phi) - self.mu
        self.y = r * np.sin(phi)
        self.vx.fill(0.0)
        self.vy.fill(0.0)

    def spawn_at(self, cx, cy, count=500, spread=0.035):
        idx = np.arange(self.cursor, self.cursor + count) % self.N
        self.x[idx] = np.random.normal(cx, spread, count)
        self.y[idx] = np.random.normal(cy, spread, count)
        self.vx[idx] = 0.0
        self.vy[idx] = 0.0
        self.cursor = (self.cursor + count) % self.N