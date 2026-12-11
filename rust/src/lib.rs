//! Neon Pong: игра на двоих по локальной сети.
//! Нативное Android-приложение (NativeActivity). Весь цикл, отрисовка и сеть — в Rust.
//! Хост ведёт физику мяча, клиент получает состояние и присылает позицию своей ракетки.

mod game;
mod net;
mod render;

use std::net::SocketAddr;
use std::thread;
use std::time::{Duration, Instant};

use android_activity::input::{InputEvent, MotionAction};
use android_activity::{AndroidApp, InputStatus, MainEvent, PollEvent};
use ndk_sys::{
    ANativeWindow, ANativeWindow_Buffer, ANativeWindow_lock, ANativeWindow_setBuffersGeometry,
    ANativeWindow_unlockAndPost,
};

use game::{clamp_paddle, Phase, World, LH, LW};
use net::{Msg, Net, Remote, Snap, DISCOVERY_PORT, GAME_PORT, TIMEOUT};
use render::{Canvas, Layout, View, BTN_BACK, BTN_HOST, BTN_JOIN, BTN_MENU};

const WINDOW_FORMAT_RGBA_8888: i32 = 1;
const FRAME: Duration = Duration::from_micros(16_666);
const BEACON_EVERY: Duration = Duration::from_millis(1000);
const JOIN_EVERY: Duration = Duration::from_millis(300);
const JOIN_TIMEOUT: Duration = Duration::from_secs(6);
const BROWSE_TTL: Duration = Duration::from_secs(3);

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
enum Screen {
    Menu,
    Hosting,
    Browse,
    Joining,
    Playing,
}

struct State {
    screen: Screen,
    is_host: bool,
    net: Option<Net>,
    world: World,
    snap: Snap,
    peer: Option<SocketAddr>,
    peer_seen: Instant,
    host_addr: Option<SocketAddr>,
    last_seen: Instant,
    last_send: Instant,
    last_beacon: Instant,
    remotes: Vec<Remote>,
    my_x: f32,
    notice: String,
    host_name: String,
    t: f32,
    cv: Canvas,
    lay: Layout,
}

impl State {
    fn new() -> Self {
        let now = Instant::now();
        State {
            screen: Screen::Menu,
            is_host: false,
            net: None,
            world: World::new(),
            snap: Snap::from_world(&World::new()),
            peer: None,
            peer_seen: now,
            host_addr: None,
            last_seen: now,
            last_send: now,
            last_beacon: now,
            remotes: Vec::new(),
            my_x: game::LW / 2.0,
            notice: String::new(),
            host_name: format!("ROOM {:02}", std::process::id() % 100),
            t: 0.0,
            cv: Canvas::new(540, 960),
            lay: Layout::new(540, 960),
        }
    }

    // ---------- сеть / сервис ----------

    fn poll(&self) -> Vec<(SocketAddr, Msg)> {
        self.net.as_ref().map(|n| n.poll()).unwrap_or_default()
    }

    fn send(&self, to: SocketAddr, m: &Msg) {
        if let Some(n) = &self.net {
            n.send(to, m);
        }
    }

    fn to_menu(&mut self, notice: &str) {
        self.net = None;
        self.screen = Screen::Menu;
        self.is_host = false;
        self.peer = None;
        self.host_addr = None;
        self.remotes.clear();
        self.notice = notice.to_string();
    }

    fn start_host(&mut self) {
        match Net::bind(GAME_PORT) {
            Ok(n) => {
                self.net = Some(n);
                self.is_host = true;
                self.screen = Screen::Hosting;
                self.peer = None;
                self.world = World::new();
                self.notice.clear();
                self.last_beacon = Instant::now() - BEACON_EVERY;
            }
            Err(e) => {
                log::error!("bind game port failed: {e}");
                self.notice = "PORT 7777 BUSY".to_string();
            }
        }
    }

    fn start_browse(&mut self) {
        match Net::bind(DISCOVERY_PORT) {
            Ok(n) => {
                self.net = Some(n);
                self.is_host = false;
                self.screen = Screen::Browse;
                self.remotes.clear();
                self.notice.clear();
            }
            Err(e) => {
                log::error!("bind discovery port failed: {e}");
                self.notice = "NETWORK ERROR".to_string();
            }
        }
    }

    fn join(&mut self, addr: SocketAddr, now: Instant) {
        self.host_addr = Some(addr);
        self.screen = Screen::Joining;
        self.last_seen = now;
        self.last_send = now - JOIN_EVERY;
    }

    /// Хост: принять клиента (если слот свободен).
    fn accept(&mut self, from: SocketAddr, now: Instant) {
        match self.peer {
            Some(p) if p != from => return,
            _ => {}
        }
        let fresh = self.peer.is_none();
        self.peer = Some(from);
        self.peer_seen = now;
        self.send(from, &Msg::Accept);
        if fresh {
            self.world = World::new();
            self.screen = Screen::Playing;
            self.notice.clear();
        }
    }

    /// Хост: клиент отключился, возвращаемся в режим ожидания.
    fn drop_peer(&mut self, why: &str) {
        self.peer = None;
        self.world = World::new();
        self.screen = Screen::Hosting;
        self.notice = why.to_string();
        self.last_beacon = Instant::now() - BEACON_EVERY;
    }

    // ---------- логика кадра ----------

    fn update(&mut self, dt: f32, tap: Option<(f32, f32)>, drag: Option<(f32, f32)>, now: Instant) {
        self.t += dt;
        let hit = |r: render::Rect| tap.map_or(false, |(x, y)| r.hit(x, y));

        match self.screen {
            Screen::Menu => {
                if hit(BTN_HOST) {
                    self.start_host();
                } else if hit(BTN_JOIN) {
                    self.start_browse();
                }
            }
            Screen::Hosting => {
                if hit(BTN_BACK) {
                    self.to_menu("");
                    return;
                }
                for (from, m) in self.poll() {
                    if let Msg::Join = m {
                        self.accept(from, now);
                    }
                }
                if self.screen == Screen::Hosting && now.duration_since(self.last_beacon) >= BEACON_EVERY {
                    self.last_beacon = now;
                    if let Some(n) = &self.net {
                        n.broadcast_beacon(&self.host_name);
                    }
                }
            }
            Screen::Browse => {
                if hit(BTN_BACK) {
                    self.to_menu("");
                    return;
                }
                for (from, m) in self.poll() {
                    if let Msg::Beacon(name) = m {
                        match self.remotes.iter_mut().find(|r| r.addr == from) {
                            Some(r) => {
                                r.name = name;
                                r.seen = now;
                            }
                            None => self.remotes.push(Remote { addr: from, name, seen: now }),
                        }
                    }
                }
                self.remotes.retain(|r| now.duration_since(r.seen) < BROWSE_TTL);
                let target = tap.and_then(|(x, y)| {
                    self.remotes
                        .iter()
                        .enumerate()
                        .find(|(i, _)| render::browse_row(*i).hit(x, y))
                        .map(|(_, r)| r.addr)
                });
                if let Some(addr) = target {
                    self.join(addr, now);
                }
            }
            Screen::Joining => {
                if hit(BTN_BACK) {
                    self.to_menu("");
                    return;
                }
                let host = match self.host_addr {
                    Some(h) => h,
                    None => {
                        self.to_menu("");
                        return;
                    }
                };
                for (from, m) in self.poll() {
                    if from != host {
                        continue;
                    }
                    match m {
                        Msg::Accept => {
                            self.screen = Screen::Playing;
                            self.last_seen = now;
                        }
                        Msg::State(s) => {
                            self.snap = s;
                            self.screen = Screen::Playing;
                            self.last_seen = now;
                        }
                        Msg::Leave => {
                            self.to_menu("HOST REFUSED");
                            return;
                        }
                        _ => {}
                    }
                }
                if self.screen == Screen::Joining {
                    if now.duration_since(self.last_send) >= JOIN_EVERY {
                        self.last_send = now;
                        self.send(host, &Msg::Join);
                    }
                    if now.duration_since(self.last_seen) > JOIN_TIMEOUT {
                        self.to_menu("NO ANSWER FROM HOST");
                    }
                }
            }
            Screen::Playing => self.play(dt, tap, drag, now),
        }
    }

    fn play(&mut self, dt: f32, tap: Option<(f32, f32)>, drag: Option<(f32, f32)>, now: Instant) {
        // Кнопка «МЕНЮ» выходит из матча.
        if tap.map_or(false, |(x, y)| BTN_MENU.hit(x, y)) {
            let peer = if self.is_host { self.peer } else { self.host_addr };
            if let Some(p) = peer {
                self.send(p, &Msg::Leave);
            }
            self.to_menu("");
            return;
        }
        // Управление своей ракеткой: палец двигает ракетку по X.
        if let Some((x, y)) = drag {
            if y > 70.0 {
                self.my_x = clamp_paddle(x);
            }
        }
        if self.is_host {
            self.host_play(dt, tap, now);
        } else {
            self.client_play(tap, now);
        }
    }

    fn host_play(&mut self, dt: f32, tap: Option<(f32, f32)>, now: Instant) {
        for (from, m) in self.poll() {
            match m {
                Msg::Join => self.accept(from, now),
                Msg::Input(x) if Some(from) == self.peer => {
                    self.world.set_client_x(x);
                    self.peer_seen = now;
                }
                Msg::Rematch if Some(from) == self.peer => {
                    if self.world.phase == Phase::Over {
                        self.world = World::new();
                    }
                }
                Msg::Leave if Some(from) == self.peer => {
                    self.drop_peer("PLAYER LEFT");
                    return;
                }
                _ => {}
            }
        }
        if self.peer.is_some() && now.duration_since(self.peer_seen) > TIMEOUT {
            self.drop_peer("CONNECTION LOST");
            return;
        }
        if tap.is_some() && self.world.phase == Phase::Over {
            self.world = World::new();
        }
        self.world.set_host_x(self.my_x);
        self.world.step(dt);
        if let Some(p) = self.peer {
            self.send(p, &Msg::State(Snap::from_world(&self.world)));
        }
    }

    fn client_play(&mut self, tap: Option<(f32, f32)>, now: Instant) {
        let host = self.host_addr;
        if let Some(h) = host {
            self.send(h, &Msg::Input(self.my_x));
        }
        for (from, m) in self.poll() {
            if Some(from) != host {
                continue;
            }
            match m {
                Msg::State(s) => {
                    self.snap = s;
                    self.last_seen = now;
                }
                Msg::Accept => self.last_seen = now,
                Msg::Leave => {
                    self.to_menu("HOST LEFT");
                    return;
                }
                _ => {}
            }
        }
        if now.duration_since(self.last_seen) > TIMEOUT {
            self.to_menu("CONNECTION LOST");
            return;
        }
        if tap.is_some() && self.snap.phase == Phase::Over {
            if let Some(h) = host {
                self.send(h, &Msg::Rematch);
            }
        }
    }

    // ---------- отрисовка ----------

    fn view(&self) -> View {
        if self.is_host {
            View {
                ball: self.world.ball,
                you_x: self.my_x,
                opp_x: self.world.client_x,
                you_score: self.world.host_score,
                opp_score: self.world.client_score,
                phase: self.world.phase,
            }
        } else {
            View {
                ball: self.snap.ball,
                you_x: self.my_x,
                opp_x: self.snap.host_x,
                you_score: self.snap.client_score,
                opp_score: self.snap.host_score,
                phase: self.snap.phase,
            }
        }
    }

    fn draw(&mut self) {
        let view = self.view();
        let names: Vec<String> = self.remotes.iter().map(|r| r.name.clone()).collect();
        let cv = &mut self.cv;
        match self.screen {
            Screen::Menu => render::draw_menu(cv, &self.notice),
            Screen::Hosting => render::draw_hosting(cv, self.t, &self.notice),
            Screen::Browse => render::draw_browse(cv, &names, self.t),
            Screen::Joining => render::draw_joining(cv, self.t),
            Screen::Playing => render::draw_game(cv, &view, self.t, self.is_host),
        }
    }

    fn render(&mut self, win: *mut ANativeWindow) {
        let mut buf: ANativeWindow_Buffer = unsafe { std::mem::zeroed() };
        if unsafe { ANativeWindow_lock(win, &mut buf, std::ptr::null_mut()) } != 0 {
            return;
        }
        let w = buf.width.max(0) as usize;
        let h = buf.height.max(0) as usize;
        let stride = buf.stride.max(0) as usize;
        if w > 0 && h > 0 && !buf.bits.is_null() {
            self.cv.ensure(w, h);
            self.lay = self.cv.lay;
            self.draw();
            let base = buf.bits as *mut u32;
            for y in 0..h {
                unsafe {
                    let dst = std::slice::from_raw_parts_mut(base.add(y * stride), w);
                    dst.copy_from_slice(&self.cv.px[y * w..(y + 1) * w]);
                }
            }
        }
        unsafe { ANativeWindow_unlockAndPost(win) };
    }
}

#[no_mangle]
fn android_main(app: AndroidApp) {
    android_logger::init_once(
        android_logger::Config::default()
            .with_max_level(log::LevelFilter::Info)
            .with_tag("NeonPong"),
    );

    let mut st = State::new();
    let mut window = None;
    let mut running = true;
    let mut touch_px: Option<(f32, f32)> = None;
    let mut last = Instant::now();

    while running {
        let t0 = Instant::now();

        app.poll_events(Some(Duration::ZERO), |event| {
            if let PollEvent::Main(main_event) = event {
                match main_event {
                    MainEvent::InitWindow { .. } => {
                        window = app.native_window();
                        if let Some(w) = window.as_ref() {
                            unsafe {
                                ANativeWindow_setBuffersGeometry(w.ptr().as_ptr(), 0, 0, WINDOW_FORMAT_RGBA_8888);
                            }
                        }
                    }
                    MainEvent::TerminateWindow { .. } => window = None,
                    MainEvent::Destroy => running = false,
                    _ => {}
                }
            }
        });

        let mut tap_px: Option<(f32, f32)> = None;
        if let Ok(mut iter) = app.input_events_iter() {
            while iter.next(|event| {
                if let InputEvent::MotionEvent(m) = event {
                    let p = m.pointer_at_index(m.pointer_index());
                    let pos = (p.x(), p.y());
                    match m.action() {
                        MotionAction::Down | MotionAction::PointerDown => {
                            tap_px = Some(pos);
                            touch_px = Some(pos);
                        }
                        MotionAction::Move => touch_px = Some(pos),
                        MotionAction::Up | MotionAction::PointerUp | MotionAction::Cancel => {
                            touch_px = None
                        }
                        _ => {}
                    }
                }
                InputStatus::Unhandled
            }) {}
        }

        let now = Instant::now();
        let dt = (now - last).as_secs_f32().min(0.05);
        last = now;

        let tap = tap_px.map(|(x, y)| st.lay.to_logical(x, y));
        let drag = touch_px.map(|(x, y)| st.lay.to_logical(x, y));
        st.update(dt, tap, drag, now);

        if let Some(w) = window.as_ref() {
            st.render(w.ptr().as_ptr());
        }

        let spent = t0.elapsed();
        if spent < FRAME {
            thread::sleep(FRAME - spent);
        }
    }
}
