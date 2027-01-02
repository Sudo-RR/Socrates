//! Line protocol: one manifest and snapshot per input line, one verdict per
//! output line: `admitted spec protocol execution batch`, or `malformed`.
use std::io::{self, BufRead, Write};
use young_manifest::{check, parse};

fn main() {
    let stdin = io::stdin();
    let mut out = io::stdout().lock();
    for line in stdin.lock().lines() {
        let Ok(line) = line else { break };
        let reply = match parse(&line) {
            Some((m, s)) => {
                let v = check(&m, &s);
                format!("{} {} {} {} {}", v.admitted() as u8, v.specification, v.protocol,
                        v.execution, v.batch as u8)
            }
            None => "malformed".to_string(),
        };
        if writeln!(out, "{reply}").and_then(|_| out.flush()).is_err() {
            break;
        }
    }
}
