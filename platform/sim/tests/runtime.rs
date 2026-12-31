use lab_sim::*;
use serde_json::{json,Value};
fn rc()->Project {serde_json::from_str(include_str!("../examples/rc.json")).unwrap()}
#[test]
fn time_constant(){
    let t=standard().run(rc()).unwrap();
    assert_eq!(t.samples["filter"].len(),101);
    assert!((t.samples["filter"][100]-5.*(1.-(-1f64).exp())).abs()<1e-12);
}
#[test]
fn closed_loop(){
    let p=serde_json::from_str(include_str!("../examples/feedback.json")).unwrap();
    let t=standard().run(p).unwrap();
    assert_eq!(t.samples["heater"][0],10.);
    assert!(t.samples["heater"].contains(&0.));
    for i in 0..=300 {
        let rise=t.samples["body"][i];
        assert!((t.samples["motion"][i]-2.3e-6*rise).abs()<1e-16);
        if i>60 {assert!((rise-4.).abs()<0.1);}
    }
}
#[test]
fn malformed(){
    let r=standard();
    let mut v=serde_json::to_value(rc()).unwrap();
    v["nodes"]["filter"]["inputs"]["drive"]=json!("absent");
    assert!(r.run(serde_json::from_value(v.clone()).unwrap()).is_err());
    v["nodes"]["filter"]["inputs"]["drive"]=json!("source");
    for bad in [json!(0),json!(-1)] {
        v["nodes"]["filter"]["parameters"]["ohm"]=bad;
        assert!(r.run(serde_json::from_value(v.clone()).unwrap()).is_err());
    }
    v["execute"]=Value::Bool(true);
    assert!(serde_json::from_value::<Project>(v).is_err());
    let mut p=rc();p.steps=usize::MAX;
    assert!(r.run(p).is_err());
}
#[test]
fn instantaneous_cycle_and_unit_mismatch(){
    let mut p=rc();
    p.nodes.insert("source".into(),serde_json::from_value(json!({"model":"gain","inputs":{"drive":"source"},"parameters":{"factor":1}})).unwrap());
    assert!(standard().run(p.clone()).err().unwrap().contains("loop"));
    p.nodes.insert("source".into(),serde_json::from_value(json!({"model":"resistor","inputs":{"drive":"filter"},"parameters":{"ohm":1}})).unwrap());
    assert!(standard().run(p).err().unwrap().contains("unit"));
}
struct Custom(f64);
impl Solver for Custom{
    fn validate(&self,_:&Values)->Result<(),String>{Ok(())}
    fn solve(&self,_:&Values,_:&Values,_:Option<f64>,_:f64)->Result<f64,String>{Ok(self.0)}
}
#[test]
fn plugin(){
    for v in [2.,f64::NAN]{
        let mut r=standard();
        let mut m=r.catalog()["supply"].clone();
        m.solver="test-v1".into();
        r.register("custom",m.clone(),Custom(v)).unwrap();
        assert!(r.register("custom",m,Custom(v)).is_err());
        let mut p=rc(); p.nodes.get_mut("source").unwrap().model="custom".into();
        let result=r.run(p);
        if v.is_finite(){assert_eq!(result.unwrap().samples["source"][0],v)}
        else{assert!(result.is_err())}
    }
}
