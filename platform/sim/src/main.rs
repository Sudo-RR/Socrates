use std::io::{self,Read};
fn main()->Result<(),Box<dyn std::error::Error>>{
    let r=lab_sim::standard();
    if std::env::args().nth(1).as_deref()==Some("--catalog"){
        serde_json::to_writer_pretty(io::stdout(),r.catalog())?;
    }else{
        let mut bytes=Vec::new();
        io::stdin().take(1048577).read_to_end(&mut bytes)?;
        if bytes.len()>1048576{return Err("project exceeds 1 MiB".into())}
        let trace=r.run(serde_json::from_slice(&bytes)?)?;
        serde_json::to_writer(io::stdout(),&trace)?;
    }
    Ok(())
}
