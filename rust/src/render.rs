//! Софт-рендер в буфер Android (RGBA_8888). Логические координаты 540x960,
//! масштабируются с сохранением пропорций (letterbox).

use crate::game::{Phase, BALL_R, CLIENT_Y, HOST_Y, LH, LW, PADDLE_H, PADDLE_W};

pub const fn rgb(r: u8, g: u8, b: u8) -> u32 {
    0xFF00_0000 | ((b as u32) << 16) | ((g as u32) << 8) | r as u32
}

pub const CYAN: u32 = rgb(0, 240, 255);
pub const MAGENTA: u32 = rgb(255, 50, 180);
pub const WHITE: u32 = rgb(255, 255, 255);
pub const YELLOW: u32 = rgb(255, 210, 60);
pub const DIM: u32 = rgb(110, 110, 160);
pub const DIM_CYAN: u32 = rgb(0, 150, 170);
pub const DIM_MAGENTA: u32 = rgb(170, 40, 120);

#[derive(Clone, Copy)]
pub struct Layout {
    pub scale: f32,
    pub ox: f32,
    pub oy: f32,
}

impl Layout {
    pub fn new(w: usize, h: usize) -> Self {
        let s = (w as f32 / LW).min(h as f32 / LH).max(0.0001);
        Layout {
            scale: s,
            ox: (w as f32 - LW * s) / 2.0,
            oy: (h as f32 - LH * s) / 2.0,
        }
    }

    pub fn to_logical(&self, x: f32, y: f32) -> (f32, f32) {
        ((x - self.ox) / self.scale, (y - self.oy) / self.scale)
    }
}

#[derive(Clone, Copy)]
pub struct Rect {
    pub x: f32,
    pub y: f32,
    pub w: f32,
    pub h: f32,
}

impl Rect {
    pub fn hit(&self, x: f32, y: f32) -> bool {
        x >= self.x && x <= self.x + self.w && y >= self.y && y <= self.y + self.h
    }
}

pub const BTN_HOST: Rect = Rect { x: 70.0, y: 380.0, w: 400.0, h: 110.0 };
pub const BTN_JOIN: Rect = Rect { x: 70.0, y: 530.0, w: 400.0, h: 110.0 };
pub const BTN_BACK: Rect = Rect { x: 70.0, y: 800.0, w: 400.0, h: 100.0 };
pub const BTN_MENU: Rect = Rect { x: 14.0, y: 14.0, w: 120.0, h: 52.0 };
const MAX_ROWS: usize = 5;

pub fn browse_row(i: usize) -> Rect {
    Rect { x: 50.0, y: 250.0 + i as f32 * 120.0, w: 440.0, h: 100.0 }
}

pub struct View {
    pub ball: [f32; 2],
    pub you_x: f32,
    pub opp_x: f32,
    pub you_score: u8,
    pub opp_score: u8,
    pub phase: Phase,
}

pub struct Canvas {
    pub w: usize,
    pub h: usize,
    pub px: Vec<u32>,
    bg: Vec<u32>,
    pub lay: Layout,
    pub flip: bool,
}

fn blend(dst: u32, src: u32, a: f32) -> u32 {
    let ch = |shift: u32| -> u32 {
        let d = ((dst >> shift) & 0xFF) as f32;
        let s = ((src >> shift) & 0xFF) as f32;
        (d + (s - d) * a) as u32
    };
    0xFF00_0000 | (ch(16) << 16) | (ch(8) << 8) | ch(0)
}

/// Фон: неоновая сетка, виньетка, тёмные поля за пределами логической области.
fn bg_color(lx: f32, ly: f32) -> u32 {
    if lx < 0.0 || lx > LW || ly < 0.0 || ly > LH {
        return rgb(3, 3, 8);
    }
    let t = ly / LH;
    let mut r = 12.0 + 16.0 * t;
    let mut g = 6.0 + 4.0 * t;
    let mut b = 30.0 + 28.0 * t;
    if lx.rem_euclid(60.0) < 1.2 || ly.rem_euclid(60.0) < 1.2 {
        r += 8.0;
        g += 34.0;
        b += 56.0;
    }
    let dx = (lx - LW / 2.0) / LW;
    let dy = (ly - LH / 2.0) / LH;
    let vig = (1.0 - (dx * dx + dy * dy) * 0.9).clamp(0.4, 1.0);
    rgb((r * vig) as u8, (g * vig) as u8, (b * vig) as u8)
}

impl Canvas {
    pub fn new(w: usize, h: usize) -> Self {
        let lay = Layout::new(w, h);
        let mut bg = vec![0u32; w * h];
        for y in 0..h {
            for x in 0..w {
                let (lx, ly) = lay.to_logical(x as f32 + 0.5, y as f32 + 0.5);
                bg[y * w + x] = bg_color(lx, ly);
            }
        }
        Canvas { w, h, px: bg.clone(), bg, lay, flip: false }
    }

    pub fn ensure(&mut self, w: usize, h: usize) {
        if self.w != w || self.h != h {
            *self = Canvas::new(w, h);
        }
    }

    pub fn begin(&mut self) {
        self.flip = false;
        self.px.copy_from_slice(&self.bg);
    }

    /// Логические координаты -> пиксели. При `flip` мир отражён по вертикали
    /// (клиент видит свою ракетку снизу).
    fn map(&self, x: f32, y: f32) -> (f32, f32) {
        let yy = if self.flip { LH - y } else { y };
        (self.lay.ox + x * self.lay.scale, self.lay.oy + yy * self.lay.scale)
    }

    fn put(&mut self, i: usize, c: u32, a: f32) {
        self.px[i] = if a >= 1.0 { c } else { blend(self.px[i], c, a) };
    }

    pub fn rect(&mut self, x: f32, y: f32, w: f32, h: f32, c: u32) {
        self.rect_alpha(x, y, w, h, c, 1.0);
    }

    pub fn rect_alpha(&mut self, x: f32, y: f32, w: f32, h: f32, c: u32, a: f32) {
        let (x0, y0) = self.map(x, y);
        let (x1, y1) = self.map(x + w, y + h);
        let xs = x0.min(x1).floor().max(0.0) as usize;
        let xe = (x0.max(x1).ceil().max(0.0) as usize).min(self.w);
        let ys = y0.min(y1).floor().max(0.0) as usize;
        let ye = (y0.max(y1).ceil().max(0.0) as usize).min(self.h);
        for yi in ys..ye {
            for xi in xs..xe {
                self.put(yi * self.w + xi, c, a);
            }
        }
    }

    pub fn circle(&mut self, cx: f32, cy: f32, r: f32, c: u32, a: f32) {
        let (mx, my) = self.map(cx, cy);
        let pr = r * self.lay.scale;
        let xs = (mx - pr).floor().max(0.0) as usize;
        let xe = ((mx + pr).ceil().max(0.0) as usize).min(self.w);
        let ys = (my - pr).floor().max(0.0) as usize;
        let ye = ((my + pr).ceil().max(0.0) as usize).min(self.h);
        for yi in ys..ye {
            for xi in xs..xe {
                let dx = xi as f32 + 0.5 - mx;
                let dy = yi as f32 + 0.5 - my;
                if dx * dx + dy * dy <= pr * pr {
                    self.put(yi * self.w + xi, c, a);
                }
            }
        }
    }

    pub fn glow_rect(&mut self, x: f32, y: f32, w: f32, h: f32, c: u32) {
        for k in 1..=4 {
            let d = k as f32 * 3.0;
            self.rect_alpha(x - d, y - d, w + 2.0 * d, h + 2.0 * d, c, 0.12);
        }
    }

    pub fn glow_circle(&mut self, cx: f32, cy: f32, r: f32, c: u32) {
        for k in (1..=4).rev() {
            self.circle(cx, cy, r + k as f32 * 4.0, c, 0.10);
        }
    }

    /// Текст шрифтом 3x5 пикселей на «ячейку». Координаты — экранные (без переворота).
    pub fn text(&mut self, s: &str, x: f32, y: f32, size: f32, c: u32, center: bool) {
        let saved = self.flip;
        self.flip = false;
        let total = s.chars().count() as f32 * 4.0 * size - size;
        let mut cx = if center { x - total / 2.0 } else { x };
        for ch in s.chars() {
            let g = glyph(ch.to_ascii_uppercase());
            for (row_i, row) in g.iter().enumerate() {
                for col in 0u8..3 {
                    if ((row >> (2 - col)) & 1) == 1 {
                        self.rect(cx + col as f32 * size, y + row_i as f32 * size, size, size, c);
                    }
                }
            }
            cx += 4.0 * size;
        }
        self.flip = saved;
    }
}

fn glyph(c: char) -> [u8; 5] {
    match c {
        'A' => [2, 5, 7, 5, 5],
        'B' => [6, 5, 6, 5, 6],
        'C' => [3, 4, 4, 4, 3],
        'D' => [6, 5, 5, 5, 6],
        'E' => [7, 4, 6, 4, 7],
        'F' => [7, 4, 6, 4, 4],
        'G' => [3, 4, 5, 5, 3],
        'H' => [5, 5, 7, 5, 5],
        'I' => [7, 2, 2, 2, 7],
        'J' => [1, 1, 1, 5, 2],
        'K' => [5, 5, 6, 5, 5],
        'L' => [4, 4, 4, 4, 7],
        'M' => [5, 7, 7, 5, 5],
        'N' => [5, 7, 7, 7, 5],
        'O' => [2, 5, 5, 5, 2],
        'P' => [6, 5, 6, 4, 4],
        'Q' => [2, 5, 5, 6, 3],
        'R' => [6, 5, 6, 5, 5],
        'S' => [3, 4, 2, 1, 6],
        'T' => [7, 2, 2, 2, 2],
        'U' => [5, 5, 5, 5, 7],
        'V' => [5, 5, 5, 5, 2],
        'W' => [5, 5, 7, 7, 5],
        'X' => [5, 5, 2, 5, 5],
        'Y' => [5, 5, 2, 2, 2],
        'Z' => [7, 1, 2, 4, 7],
        '0' => [7, 5, 5, 5, 7],
        '1' => [2, 6, 2, 2, 7],
        '2' => [6, 1, 2, 4, 7],
        '3' => [6, 1, 2, 1, 6],
        '4' => [5, 5, 7, 1, 1],
        '5' => [7, 4, 6, 1, 6],
        '6' => [3, 4, 6, 5, 2],
        '7' => [7, 1, 2, 2, 2],
        '8' => [2, 5, 2, 5, 2],
        '9' => [2, 5, 3, 1, 6],
        '-' => [0, 0, 7, 0, 0],
        ':' => [0, 2, 0, 2, 0],
        '!' => [2, 2, 2, 0, 2],
        '.' => [0, 0, 0, 0, 2],
        '/' => [1, 1, 2, 4, 4],
        '>' => [4, 2, 1, 2, 4],
        _ => [0; 5],
    }
}

fn button(cv: &mut Canvas, r: Rect, label: &str, accent: u32) {
    cv.glow_rect(r.x, r.y, r.w, r.h, accent);
    cv.rect(r.x, r.y, r.w, r.h, rgb(14, 12, 34));
    cv.rect(r.x, r.y, r.w, 3.0, accent);
    cv.rect(r.x, r.y + r.h - 3.0, r.w, 3.0, accent);
    cv.rect(r.x, r.y, 3.0, r.h, accent);
    cv.rect(r.x + r.w - 3.0, r.y, 3.0, r.h, accent);
    cv.text(label, r.x + r.w / 2.0, r.y + r.h / 2.0 - 15.0, 6.0, accent, true);
}

fn dots(t: f32) -> &'static str {
    match ((t * 2.0) as usize) % 4 {
        0 => "",
        1 => ".",
        2 => "..",
        _ => "...",
    }
}

pub fn draw_menu(cv: &mut Canvas, notice: &str) {
    cv.begin();
    cv.text("NEON PONG", LW / 2.0, 120.0, 9.0, CYAN, true);
    cv.text("LAN 1 VS 1", LW / 2.0, 262.0, 4.0, MAGENTA, true);
    button(cv, BTN_HOST, "HOST GAME", CYAN);
    button(cv, BTN_JOIN, "JOIN GAME", MAGENTA);
    if !notice.is_empty() {
        cv.text(notice, LW / 2.0, 680.0, 4.0, YELLOW, true);
    }
    cv.text("SAME WI-FI NETWORK", LW / 2.0, 900.0, 3.0, DIM, true);
}

pub fn draw_hosting(cv: &mut Canvas, t: f32, notice: &str) {
    cv.begin();
    cv.text("HOSTING", LW / 2.0, 180.0, 9.0, CYAN, true);
    let line = format!("WAITING FOR PLAYER{}", dots(t));
    cv.text(&line, LW / 2.0, 380.0, 4.0, WHITE, true);
    cv.text("ON THE OTHER PHONE TAP JOIN", LW / 2.0, 520.0, 3.0, DIM, true);
    if !notice.is_empty() {
        cv.text(notice, LW / 2.0, 640.0, 4.0, YELLOW, true);
    }
    button(cv, BTN_BACK, "BACK", MAGENTA);
}

pub fn draw_browse(cv: &mut Canvas, names: &[String], t: f32) {
    cv.begin();
    cv.text("FIND GAME", LW / 2.0, 110.0, 8.0, CYAN, true);
    if names.is_empty() {
        let line = format!("SEARCHING{}", dots(t));
        cv.text(&line, LW / 2.0, 400.0, 5.0, MAGENTA, true);
        cv.text("HOST MUST BE OPEN ON WI-FI", LW / 2.0, 480.0, 3.0, DIM, true);
    }
    for (i, name) in names.iter().take(MAX_ROWS).enumerate() {
        let r = browse_row(i);
        cv.glow_rect(r.x, r.y, r.w, r.h, CYAN);
        cv.rect(r.x, r.y, r.w, r.h, rgb(14, 12, 34));
        cv.rect(r.x, r.y, 3.0, r.h, CYAN);
        let label: String = name.chars().take(14).collect();
        cv.text(&label, r.x + 24.0, r.y + r.h / 2.0 - 12.5, 5.0, CYAN, false);
        cv.text("TAP", r.x + r.w - 24.0, r.y + r.h / 2.0 - 12.5, 5.0, WHITE, false);
    }
    button(cv, BTN_BACK, "BACK", MAGENTA);
}

pub fn draw_joining(cv: &mut Canvas, t: f32) {
    cv.begin();
    let line = format!("CONNECTING{}", dots(t));
    cv.text(&line, LW / 2.0, 400.0, 6.0, CYAN, true);
    button(cv, BTN_BACK, "BACK", MAGENTA);
}

fn paddle(cv: &mut Canvas, x: f32, y: f32, c: u32) {
    let (w, h) = (PADDLE_W, PADDLE_H);
    cv.glow_rect(x - w / 2.0, y - h / 2.0, w, h, c);
    cv.rect(x - w / 2.0, y - h / 2.0, w, h, c);
    cv.rect(x - w / 2.0 + 10.0, y - h / 2.0 + 5.0, w - 20.0, 3.0, WHITE);
}

pub fn draw_game(cv: &mut Canvas, v: &View, t: f32, is_host: bool) {
    cv.begin();
    // Мир: хост смотрит как есть, клиент — с переворотом по Y, чтобы его ракетка была снизу.
    cv.flip = !is_host;

    let mut x = 0.0;
    while x < LW {
        cv.rect(x, LH / 2.0 - 1.0, 18.0, 2.0, rgb(50, 40, 100));
        x += 36.0;
    }

    let (you_y, opp_y) = if is_host { (HOST_Y, CLIENT_Y) } else { (CLIENT_Y, HOST_Y) };
    paddle(cv, v.opp_x, opp_y, MAGENTA);
    paddle(cv, v.you_x, you_y, CYAN);

    let [bx, by] = v.ball;
    cv.glow_circle(bx, by, BALL_R, WHITE);
    cv.circle(bx, by, BALL_R, WHITE, 1.0);

    // Счёт и оверлеи рисуются в экранных координатах.
    cv.flip = false;
    cv.text(&v.opp_score.to_string(), LW / 2.0, 292.0, 12.0, DIM_MAGENTA, true);
    cv.text(&v.you_score.to_string(), LW / 2.0, 560.0, 12.0, DIM_CYAN, true);

    match v.phase {
        Phase::Serve => {
            if ((t * 4.0) as i32) % 2 == 0 {
                cv.text("GET READY", LW / 2.0, 660.0, 4.0, WHITE, true);
            }
        }
        Phase::Over => {
            cv.rect_alpha(0.0, 0.0, LW, LH, rgb(0, 0, 0), 0.6);
            let win = v.you_score > v.opp_score;
            let (label, color) = if win { ("YOU WIN", CYAN) } else { ("YOU LOSE", MAGENTA) };
            cv.text(label, LW / 2.0, 360.0, 14.0, color, true);
            cv.text("TAP TO PLAY AGAIN", LW / 2.0, 540.0, 5.0, WHITE, true);
        }
        Phase::Play => {}
    }

    button(cv, BTN_MENU, "MENU", DIM_CYAN);
}
