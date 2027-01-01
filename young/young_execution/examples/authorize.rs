// One synthetic acquisition per invocation. No device I/O.
use young_execution::{allow, guard, Command, Live};

fn main() {
    let mut args = std::env::args().skip(1);
    let mut field = || args.next().expect("missing field");
    let cmd = Command {
        w: field().parse().unwrap(), l: field().parse().unwrap(),
        d: field().parse().unwrap(), a: field().parse().unwrap(),
        power: field().parse().unwrap(), divisor: field().parse().unwrap(),
        ms: field().parse().unwrap(),
    };
    let live = Live {
        online: field().parse().unwrap(), mounted: field().parse().unwrap(),
        tuned: field().parse().unwrap(), interlock: field().parse().unwrap(),
        settled: field().parse().unwrap(), dark: field().parse().unwrap(),
        remaining: field().parse().unwrap(), filter: field().parse().unwrap(),
        wavelength: field().parse().unwrap(),
    };
    let batch_ok = allow(live.online, live.mounted, live.tuned, live.dark,
        field().parse().unwrap(), field().parse().unwrap(),
        field().parse().unwrap(), field().parse().unwrap());
    assert!(args.next().is_none());
    let mask = guard(cmd, live);
    println!("{} {} {}", mask == 0 && batch_ok, mask, batch_ok);
}
