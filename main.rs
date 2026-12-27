mod crypto;

use std::io::Read;
use std::path::Path;

use ccl_protocol::{frame, send, ChannelError};
use ccl_transmitters::acoustic::AcousticChannel;

const SAMPLE_RATE: u32 = 48_000;
const CARRIER_HZ: f64 = 18_000.0;
const SAMPLES_PER_SYMBOL: usize = 960;

fn main() {
    let mut args: Vec<String> = std::env::args().collect();
    let key = take_flag(&mut args, "--key");
    let mut ch = AcousticChannel::new(SAMPLE_RATE, CARRIER_HZ, SAMPLES_PER_SYMBOL);

    let result = match args.get(1).map(String::as_str) {
        Some("play") => {
            let msg = message(&args, 2);
            send(&mut ch, &payload(&key, &msg)).map(|_| format!("Played {}.", summary(&msg, &key)))
        }
        Some("wav") => {
            let Some(path) = args.get(2).cloned() else { usage() };
            let msg = message(&args, 3);
            let framed = frame::encode(&payload(&key, &msg)).expect("message exceeds 65535 bytes");
            let samples = ch.modulate(&framed);
            ch.write_wav(Path::new(&path), &samples)
                .map(|_| format!("Wrote {path} ({}).", summary(&msg, &key)))
                .map_err(|e| ChannelError::Io(e.to_string()))
        }
        _ => usage(),
    };

    match result {
        Ok(line) => println!("{line}"),
        Err(e) => {
            eprintln!("failed: {e:?}");
            std::process::exit(1);
        }
    }
}

fn payload(key: &Option<String>, msg: &str) -> Vec<u8> {
    match key {
        Some(k) => crypto::encrypt(k, msg.as_bytes()),
        None => msg.as_bytes().to_vec(),
    }
}

fn summary(msg: &str, key: &Option<String>) -> String {
    format!("{} bytes{}", msg.len(), if key.is_some() { ", encrypted" } else { "" })
}

fn take_flag(args: &mut Vec<String>, name: &str) -> Option<String> {
    let i = args.iter().position(|a| a == name)?;
    let val = (i + 1 < args.len()).then(|| args.remove(i + 1));
    args.remove(i);
    val
}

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
    eprintln!("usage: sound-send play [--key PASS] [MSG...] | wav <PATH> [--key PASS] [MSG...]");
    std::process::exit(2);
}
