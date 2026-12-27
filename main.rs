//! sound-send — acoustic sender for arbitrary UTF-8 messages.
//!
//!   sound-send play [MESSAGE...]        play through the speakers
//!   sound-send wav <PATH> [MESSAGE...]  write a WAV instead
//!
//! MESSAGE is the rest of the line; if omitted, it is read from stdin.
//! Decode with:  python sound_recv.py --wav <PATH>   (or --listen N)

use std::io::Read;
use std::path::Path;

use ccl_protocol::{frame, send, ChannelError};
use ccl_transmitters::acoustic::AcousticChannel;

// Must match sound_recv.py / acoustic.rs.
const SAMPLE_RATE: u32 = 48_000;
const CARRIER_HZ: f64 = 18_000.0;
const SAMPLES_PER_SYMBOL: usize = 960;

fn main() {
    let args: Vec<String> = std::env::args().collect();
    let mut ch = AcousticChannel::new(SAMPLE_RATE, CARRIER_HZ, SAMPLES_PER_SYMBOL);

    let result = match args.get(1).map(String::as_str) {
        Some("play") => {
            let msg = message(&args, 2);
            send(&mut ch, msg.as_bytes()).map(|_| format!("Played {} bytes.", msg.len()))
        }
        Some("wav") => {
            let Some(path) = args.get(2).cloned() else { usage() };
            let msg = message(&args, 3);
            let framed = frame::encode(msg.as_bytes()).expect("message exceeds 65535 bytes");
            let samples = ch.modulate(&framed);
            ch.write_wav(Path::new(&path), &samples)
                .map(|_| format!("Wrote {path} ({} bytes).", msg.len()))
                .map_err(|e| ChannelError::Io(e.to_string()))
        }
        _ => usage(),
    };

    match result {
        Ok(msg) => println!("{msg}"),
        Err(e) => {
            eprintln!("failed: {e:?}");
            std::process::exit(1);
        }
    }
}

/// args[from..] joined by spaces, or stdin when none are given. Never empty.
fn message(args: &[String], from: usize) -> String {
    let msg = if args.len() > from {
        args[from..].join(" ")
    } else {
        let mut s = String::new();
        let _ = std::io::stdin().read_to_string(&mut s);
        s.trim_end_matches(['\n', '\r']).to_string()
    };
    if msg.is_empty() {
        usage();
    }
    msg
}

fn usage() -> ! {
    eprintln!("usage: sound-send play [MSG...] | wav <PATH> [MSG...]   (omit MSG to read stdin)");
    std::process::exit(2);
}
