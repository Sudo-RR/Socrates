//! Synthetic scalar signal graphs only. This crate cannot authorise equipment.
use petgraph::{algo::toposort, graphmap::DiGraphMap};
use serde::{Deserialize, Serialize};
use std::collections::BTreeMap as Map;

type Result<T> = std::result::Result<T,String>;
pub type Values = Map<String,f64>;
#[derive(Deserialize,Serialize,Clone)]
#[serde(deny_unknown_fields)]
pub struct Project {
    pub format:String,
    pub dt_s:f64,
    pub steps:usize,
    pub nodes:Map<String,Node>,
}
#[derive(Deserialize,Serialize,Clone)]
#[serde(deny_unknown_fields)]
pub struct Node {
    pub model:String,
    pub parameters:Values,
    pub inputs:Map<String,String>,
}

#[derive(Serialize,Clone)]
pub struct Model {
    pub inputs:Map<String,String>,
    pub output:String,
    pub parameters:Vec<String>,
    pub solver:String,
    pub stateful:bool,
}
pub trait Solver {
    fn validate(&self,p:&Values)->Result<()>;
    // Stateful solvers publish their initial value at t=0 and advance synchronously.
    fn initial(&self,_p:&Values)->Result<f64>{Err("missing initial state".into())}
    fn solve(&self,p:&Values,inputs:&Values,previous:Option<f64>,dt:f64)->Result<f64>;
}
#[derive(Default)]
pub struct Registry {
    models:Map<String,Model>,
    plugins:Map<String,Box<dyn Solver>>,
}
fn id(s:&str)->bool {
    !s.is_empty() && s.len()<=64 && s.bytes().all(|c|c.is_ascii_alphanumeric() || b"_-.".contains(&c))
}
fn check(ok:bool,msg:impl Into<String>)->Result<()> {
    if ok {Ok(())} else {Err(msg.into())}
}
#[derive(Serialize)]
pub struct Trace {
    pub origin:&'static str,
    pub verification:&'static str,
    pub version:&'static str,
    pub project:Project,
    pub bindings:Map<String,Model>,
    pub samples:Map<String,Vec<f64>>,
}
impl Registry {
    pub fn register(&mut self,name:&str,m:Model,plugin:impl Solver+'static)->Result<()> {
        check(id(name) && !self.models.contains_key(name) && id(&m.solver)
              && id(&m.output) && m.inputs.iter().all(|(k,v)|id(k)&&id(v))
              && m.parameters.iter().enumerate().all(|(i,k)|id(k)&&!m.parameters[..i].contains(k)),
              "invalid or duplicate model")?;
        self.models.insert(name.into(),m);
        self.plugins.insert(name.into(),Box::new(plugin));
        Ok(())
    }
    pub fn catalog(&self)->&Map<String,Model>{&self.models}
    pub fn run(&self,p:Project)->Result<Trace>{
        check(p.format=="lab.sim/1" && p.dt_s>0. && (p.dt_s*p.steps as f64).is_finite()
          && (1..=100000).contains(&p.steps) && (1..=256).contains(&p.nodes.len())
          && p.nodes.len()*(p.steps+1)<=1_000_000,"invalid format or simulation budget")?;
        let mut graph: DiGraphMap<&str, ()> = DiGraphMap::new();
        let mut bindings=Map::new();
        for (k,n) in &p.nodes {
            let m=self.models.get(&n.model).ok_or_else(||format!("{k}: unknown model"))?;
            check(id(k) && n.inputs.keys().eq(m.inputs.keys())
              && n.parameters.len()==m.parameters.len()
              && m.parameters.iter().all(|x|n.parameters.get(x).is_some_and(|v|v.is_finite())),
              format!("{k}: invalid id, ports or parameters"))?;
            self.plugins[&n.model].validate(&n.parameters).map_err(|e|format!("{k}: {e}"))?;
            graph.add_node(k.as_str());
            bindings.insert(k.clone(),m.clone());
        }
        for (k,n) in &p.nodes {
            for (port,src) in &n.inputs {
                let source=bindings.get(src).ok_or_else(||format!("{k}: missing source {src}"))?;
                check(source.output==bindings[k].inputs[port],format!("{k}.{port}: incompatible unit"))?;
                if !bindings[k].stateful {graph.add_edge(src.as_str(),k.as_str(),());}
            }
        }
        let order=toposort(&graph,None).map_err(|_|"instantaneous feedback loop")?;
        let mut samples:Map<_,_>=p.nodes.keys().map(|k|(k.clone(),Vec::with_capacity(p.steps+1))).collect();
        for t in 0..=p.steps {
            for &k in &order {
                let n=&p.nodes[k];
                let plugin=&self.plugins[&n.model];
                let delayed=bindings[k].stateful;
                let v=if delayed && t==0 {plugin.initial(&n.parameters)} else {
                    let j=if delayed {t-1} else {t};
                    let inputs=n.inputs.iter().map(|(port,src)|(port.clone(),samples[src][j])).collect();
                    let prev=if delayed {Some(samples[k][j])} else {None};
                    plugin.solve(&n.parameters,&inputs,prev,p.dt_s)
                }.map_err(|e|format!("{k} at sample {t}: {e}"))?;
                check(v.is_finite(),format!("{k} at sample {t}: nonfinite result"))?;
                samples.get_mut(k).unwrap().push(v);
            }
        }
        Ok(Trace{origin:"synthetic",verification:"unverified",version:env!("CARGO_PKG_VERSION"),project:p,bindings,samples})
    }
}
mod models;
pub use models::standard;
