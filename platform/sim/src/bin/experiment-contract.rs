use serde::{Deserialize, Serialize};
use std::collections::{BTreeMap, BTreeSet};
use std::io::{self, Read};

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize)]
struct Port { quantity: &'static str, unit: &'static str }
#[derive(Serialize)]
struct Component { engine: &'static str, inputs: BTreeMap<&'static str, Port>, outputs: BTreeMap<&'static str, Port> }
fn port(quantity: &'static str, unit: &'static str) -> Port { Port { quantity, unit } }
fn catalog() -> BTreeMap<&'static str, Component> {
    let mut c = BTreeMap::new();
    for (name, engine, input, output) in [
        ("voltage_source","reference",None,Some(("voltage",port("electric_potential","V")))),
        ("rc_response","ngspice",Some(("drive",port("electric_potential","V"))),Some(("voltage",port("electric_potential","V")))),
        ("resistive_heater","reference",Some(("voltage",port("electric_potential","V"))),Some(("power",port("power","W")))),
        ("rms_heater","reference",Some(("drive",port("electric_potential","V"))),Some(("power",port("power_schedule","W")))),
        ("expanding_mirror","reference",Some(("rise",port("temperature_difference","K"))),Some(("motion",port("displacement","m")))),
        ("fringe_detector","reference",Some(("motion",port("displacement","m"))),Some(("fraction",port("normalized_intensity","1")))),
        ("voltage_schedule","reference",None,Some(("voltage",port("voltage_schedule","V")))),
        ("scheduled_heater","reference",Some(("voltage",port("voltage_schedule","V"))),Some(("power",port("power_schedule","W")))),
        ("scheduled_body","precice",Some(("power",port("power_schedule","W"))),Some(("rise",port("temperature_difference","K")))),
        ("heater","reference",None,Some(("power",port("power","W")))),
        ("thermal_body","precice",Some(("power",port("power","W"))),Some(("rise",port("temperature_difference","K")))),
        ("temperature_probe","reference",Some(("rise",port("temperature_difference","K"))),None),
    ] {
        c.insert(name, Component { engine, inputs: input.into_iter().collect(), outputs: output.into_iter().collect() });
    }
    c
}
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Node { component: String }
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Edge { from: String, output: String, to: String, input: String }
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Experiment { format: String, nodes: BTreeMap<String, Node>, edges: Vec<Edge> }
fn validate(e: &Experiment) -> Result<Vec<String>, String> {
    if e.format != "lab.experiment/1" || e.nodes.is_empty() || e.nodes.len()>256 || e.edges.len()>1024 {
        return Err("Invalid format or graph size".into());
    }
    let c = catalog();
    let mut incoming = BTreeSet::new();
    let mut dependencies: BTreeMap<&str,BTreeSet<&str>> = BTreeMap::new();
    for (id,n) in &e.nodes {
        if id.is_empty() || id.len()>64 || !id.bytes().all(|b| b.is_ascii_alphanumeric() || b"_-.".contains(&b)) || !c.contains_key(n.component.as_str()) {
            return Err(format!("Invalid node {id}"));
        }
        dependencies.insert(id,BTreeSet::new());
    }
    for edge in &e.edges {
        let a = e.nodes.get(&edge.from).ok_or("Unknown source")?;
        let b = e.nodes.get(&edge.to).ok_or("Unknown destination")?;
        let output = c[a.component.as_str()].outputs.get(edge.output.as_str()).ok_or("Unknown output")?;
        let input = c[b.component.as_str()].inputs.get(edge.input.as_str()).ok_or("Unknown input")?;
        if output != input { return Err("Incompatible physical quantities or units".into()); }
        if !incoming.insert((edge.to.as_str(),edge.input.as_str())) { return Err("Multiple drivers".into()); }
        dependencies.get_mut(edge.to.as_str()).unwrap().insert(edge.from.as_str());
    }
    for (id,n) in &e.nodes {
        for input in c[n.component.as_str()].inputs.keys() {
            if !incoming.contains(&(id.as_str(),*input)) { return Err(format!("Unconnected input {id}.{input}")); }
        }
    }
    let mut order = Vec::new();
    while !dependencies.is_empty() {
        let next = dependencies.iter().find(|(_,d)| d.is_empty()).map(|(id,_)| *id).ok_or("Cycle requires explicit coupling semantics")?;
        dependencies.remove(next);
        for d in dependencies.values_mut() { d.remove(next); }
        order.push(next.to_owned());
    }
    Ok(order)
}
fn main() -> Result<(), Box<dyn std::error::Error>> {
    if std::env::args().nth(1).as_deref()==Some("--catalog") {
        println!("{}",serde_json::to_string(&catalog())?);
        return Ok(());
    }
    let mut raw=String::new();
    io::stdin().take(1_048_577).read_to_string(&mut raw)?;
    if raw.len()>1_048_576 { return Err("Input too large".into()); }
    let e: Experiment=serde_json::from_str(&raw)?;
    let order=validate(&e)?;
    println!("{}",serde_json::json!({"order":order,"verification":"unverified","execution":"not_implemented"}));
    Ok(())
}
#[cfg(test)]
mod tests {
    use super::*;
    fn graph() -> Experiment {
        serde_json::from_str(r#"{"format":"lab.experiment/1","nodes":{"h":{"component":"heater"},"b":{"component":"thermal_body"},"p":{"component":"temperature_probe"}},"edges":[{"from":"h","output":"power","to":"b","input":"power"},{"from":"b","output":"rise","to":"p","input":"rise"}]}"#).unwrap()
    }
    #[test] fn ordered() { assert_eq!(validate(&graph()).unwrap(),vec!["h","b","p"]); }
    #[test] fn incompatible() { let mut e=graph(); e.nodes.get_mut("h").unwrap().component="voltage_source".into(); e.edges[0].output="voltage".into(); assert!(validate(&e).is_err()); }
    #[test] fn missing() { let mut e=graph(); e.edges.pop(); assert!(validate(&e).is_err()); }
    #[test] fn duplicate() { let mut e=graph(); e.edges.push(Edge{from:"h".into(),output:"power".into(),to:"b".into(),input:"power".into()}); assert!(validate(&e).is_err()); }
    #[test] fn cycle() { let mut e:Experiment=serde_json::from_str(r#"{"format":"lab.experiment/1","nodes":{"a":{"component":"rc_response"}},"edges":[{"from":"a","output":"voltage","to":"a","input":"drive"}]}"#).unwrap(); assert!(validate(&e).is_err()); e.edges.clear(); assert!(validate(&e).is_err()); }
}
