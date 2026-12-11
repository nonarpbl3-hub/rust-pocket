//! Игровая логика Neon Pong. Не зависит от Android: хост ведёт симуляцию,
//! клиент лишь отображает присланное состояние.

pub const LW: f32 = 540.0;
pub const LH: f32 = 960.0;
pub const PADDLE_W: f32 = 150.0;
pub const PADDLE_H: f32 = 24.0;
pub const BALL_R: f32 = 13.0;
pub const HOST_Y: f32 = LH - 100.0;
pub const CLIENT_Y: f32 = 100.0;
pub const WIN_SCORE: u8 = 7;

const SERVE_DELAY: f32 = 1.0;
const START_SPEED: f32 = 560.0;
const MAX_SPEED: f32 = 1250.0;
const SPEEDUP: f32 = 1.05;
const SUBSTEPS: u32 = 4;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Phase {
    Serve = 0,
    Play = 1,
    Over = 2,
}

impl Phase {
    pub fn from_u8(v: u8) -> Phase {
        match v {
            1 => Phase::Play,
            2 => Phase::Over,
            _ => Phase::Serve,
        }
    }
}

pub fn clamp_paddle(x: f32) -> f32 {
    x.clamp(PADDLE_W / 2.0, LW - PADDLE_W / 2.0)
}

#[derive(Clone, Copy, Debug)]
pub struct World {
    pub ball: [f32; 2],
    pub vel: [f32; 2],
    pub host_x: f32,
    pub client_x: f32,
    pub host_score: u8,
    pub client_score: u8,
    pub phase: Phase,
    timer: f32,
    serve_to_host: bool,
}

impl World {
    pub fn new() -> Self {
        World {
            ball: [LW / 2.0, LH / 2.0],
            vel: [0.0, 0.0],
            host_x: LW / 2.0,
            client_x: LW / 2.0,
            host_score: 0,
            client_score: 0,
            phase: Phase::Serve,
            timer: SERVE_DELAY,
            serve_to_host: true,
        }
    }

    pub fn set_host_x(&mut self, x: f32) {
        self.host_x = clamp_paddle(x);
    }

    pub fn set_client_x(&mut self, x: f32) {
        self.client_x = clamp_paddle(x);
    }

    pub fn step(&mut self, dt: f32) {
        match self.phase {
            Phase::Serve => {
                self.timer -= dt;
                if self.timer <= 0.0 {
                    let side = if (self.host_score + self.client_score) % 2 == 0 { 1.0 } else { -1.0 };
                    let vy = if self.serve_to_host { START_SPEED } else { -START_SPEED };
                    self.vel = [side * 240.0, vy];
                    self.phase = Phase::Play;
                }
            }
            Phase::Play => {
                let h = dt / SUBSTEPS as f32;
                for _ in 0..SUBSTEPS {
                    self.sub_step(h);
                    if self.phase != Phase::Play {
                        break;
                    }
                }
            }
            Phase::Over => {}
        }
    }

    fn sub_step(&mut self, h: f32) {
        self.ball[0] += self.vel[0] * h;
        self.ball[1] += self.vel[1] * h;

        // Боковые стены.
        if self.ball[0] - BALL_R < 0.0 {
            self.ball[0] = BALL_R;
            self.vel[0] = self.vel[0].abs();
        }
        if self.ball[0] + BALL_R > LW {
            self.ball[0] = LW - BALL_R;
            self.vel[0] = -self.vel[0].abs();
        }

        // Нижняя ракетка (хост): мяч летит вниз.
        if self.vel[1] > 0.0 && hits(self.ball, self.host_x, HOST_Y) {
            self.bounce(self.host_x, HOST_Y - PADDLE_H / 2.0 - BALL_R, -1.0);
        }
        // Верхняя ракетка (клиент): мяч летит вверх.
        if self.vel[1] < 0.0 && hits(self.ball, self.client_x, CLIENT_Y) {
            self.bounce(self.client_x, CLIENT_Y + PADDLE_H / 2.0 + BALL_R, 1.0);
        }

        // Голы.
        if self.ball[1] > LH + BALL_R * 2.0 {
            self.score(false);
        } else if self.ball[1] < -BALL_R * 2.0 {
            self.score(true);
        }
    }

    /// Отскок от ракетки: угол зависит от точки удара, скорость растёт.
    fn bounce(&mut self, paddle_x: f32, new_y: f32, dir: f32) {
        let speed = (self.vel[0] * self.vel[0] + self.vel[1] * self.vel[1]).sqrt();
        let new_speed = (speed * SPEEDUP).min(MAX_SPEED);
        let offset = ((self.ball[0] - paddle_x) / (PADDLE_W / 2.0)).clamp(-1.0, 1.0);
        let vx = offset * new_speed * 0.75;
        let vy_mag = (new_speed * new_speed - vx * vx).max(new_speed * new_speed * 0.2).sqrt();
        self.vel = [vx, dir * vy_mag];
        self.ball[1] = new_y;
    }

    /// `host_scored` — кто забил. Подача идёт в сторону проигравшего.
    fn score(&mut self, host_scored: bool) {
        if host_scored {
            self.host_score += 1;
        } else {
            self.client_score += 1;
        }
        if self.host_score >= WIN_SCORE || self.client_score >= WIN_SCORE {
            self.phase = Phase::Over;
            self.vel = [0.0, 0.0];
            return;
        }
        self.reset_point(!host_scored);
    }

    fn reset_point(&mut self, serve_to_host: bool) {
        self.ball = [LW / 2.0, LH / 2.0];
        self.vel = [0.0, 0.0];
        self.phase = Phase::Serve;
        self.timer = SERVE_DELAY;
        self.serve_to_host = serve_to_host;
    }
}

fn hits(ball: [f32; 2], px: f32, py: f32) -> bool {
    (ball[0] - px).abs() <= PADDLE_W / 2.0 + BALL_R && (ball[1] - py).abs() <= PADDLE_H / 2.0 + BALL_R
}
