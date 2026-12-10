//! Простой бинарный UDP-протокол для LAN.
//! Порт 7777 — игра. Порт 7778 — поиск хостов (broadcast-маячки).

use std::io;
use std::net::{Ipv4Addr, SocketAddr, UdpSocket};
use std::time::{Duration, Instant};

use crate::game::{Phase, World};

pub const GAME_PORT: u16 = 7777;
pub const DISCOVERY_PORT: u16 = 7778;
pub const TIMEOUT: Duration = Duration::from_secs(3);

const TAG_BEACON: u8 = b'B';
const TAG_JOIN: u8 = b'J';
const TAG_ACCEPT: u8 = b'A';
const TAG_INPUT: u8 = b'I';
const TAG_STATE: u8 = b'S';
const TAG_LEAVE: u8 = b'L';
const TAG_REMATCH: u8 = b'R';

/// Состояние матча, которое хост шлёт клиенту каждый кадр.
#[derive(Clone, Copy, Debug)]
pub struct Snap {
    pub ball: [f32; 2],
    pub host_x: f32,
    pub client_x: f32,
    pub host_score: u8,
    pub client_score: u8,
    pub phase: Phase,
}

impl Snap {
    pub fn from_world(w: &World) -> Snap {
        Snap {
            ball: w.ball,
            host_x: w.host_x,
            client_x: w.client_x,
            host_score: w.host_score,
            client_score: w.client_score,
            phase: w.phase,
        }
    }
}

pub struct Remote {
    pub addr: SocketAddr,
    pub name: String,
    pub seen: Instant,
}

pub enum Msg {
    Beacon(String),
    Join,
    Accept,
    Input(f32),
    State(Snap),
    Leave,
    Rematch,
}

pub struct Net {
    sock: UdpSocket,
}

impl Net {
    pub fn bind(port: u16) -> io::Result<Net> {
        let sock = UdpSocket::bind(("0.0.0.0", port))?;
        sock.set_nonblocking(true)?;
        sock.set_broadcast(true)?;
        Ok(Net { sock })
    }

    pub fn send(&self, to: SocketAddr, m: &Msg) {
        let _ = self.sock.send_to(&encode(m), to);
    }

    pub fn broadcast_beacon(&self, name: &str) {
        let mut v = vec![TAG_BEACON];
        v.extend_from_slice(name.as_bytes());
        let _ = self.sock.send_to(&v, (Ipv4Addr::BROADCAST, DISCOVERY_PORT));
    }

    /// Забирает все пришедшие пакеты (неблокирующе).
    pub fn poll(&self) -> Vec<(SocketAddr, Msg)> {
        let mut out = Vec::new();
        let mut buf = [0u8; 256];
        while let Ok((n, from)) = self.sock.recv_from(&mut buf) {
            if let Some(m) = decode(&buf[..n]) {
                out.push((from, m));
            }
        }
        out
    }
}

fn encode(m: &Msg) -> Vec<u8> {
    match m {
        Msg::Beacon(name) => {
            let mut v = vec![TAG_BEACON];
            v.extend_from_slice(name.as_bytes());
            v
        }
        Msg::Join => vec![TAG_JOIN],
        Msg::Accept => vec![TAG_ACCEPT],
        Msg::Input(x) => {
            let mut v = vec![TAG_INPUT];
            v.extend_from_slice(&x.to_le_bytes());
            v
        }
        Msg::State(s) => {
            let mut v = vec![TAG_STATE];
            v.extend_from_slice(&s.ball[0].to_le_bytes());
            v.extend_from_slice(&s.ball[1].to_le_bytes());
            v.extend_from_slice(&s.host_x.to_le_bytes());
            v.extend_from_slice(&s.client_x.to_le_bytes());
            v.push(s.host_score);
            v.push(s.client_score);
            v.push(s.phase as u8);
            v
        }
        Msg::Leave => vec![TAG_LEAVE],
        Msg::Rematch => vec![TAG_REMATCH],
    }
}

fn decode(b: &[u8]) -> Option<Msg> {
    let (&tag, rest) = b.split_first()?;
    match tag {
        TAG_BEACON => Some(Msg::Beacon(String::from_utf8_lossy(rest).into_owned())),
        TAG_JOIN => Some(Msg::Join),
        TAG_ACCEPT => Some(Msg::Accept),
        TAG_INPUT => Some(Msg::Input(f32_at(rest, 0)?)),
        TAG_STATE => {
            if rest.len() < 19 {
                return None;
            }
            Some(Msg::State(Snap {
                ball: [f32_at(rest, 0)?, f32_at(rest, 4)?],
                host_x: f32_at(rest, 8)?,
                client_x: f32_at(rest, 12)?,
                host_score: rest[16],
                client_score: rest[17],
                phase: Phase::from_u8(rest[18]),
            }))
        }
        TAG_LEAVE => Some(Msg::Leave),
        TAG_REMATCH => Some(Msg::Rematch),
        _ => None,
    }
}

fn f32_at(b: &[u8], i: usize) -> Option<f32> {
    let a: [u8; 4] = b.get(i..i + 4)?.try_into().ok()?;
    Some(f32::from_le_bytes(a))
}
