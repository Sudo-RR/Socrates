use super::*;
enum Block { Fringe, Photodrive, Supply, Heater, LowPass, Thermal, Expansion, Thermostat, Gain }
use Block::*;
impl Solver for Block {
    fn validate(&self,p:&Values)->Result<()> {
        let positive=match self {
            Fringe=>p["wavelength_m"]>0.,
            Photodrive=>p["max_V"]>=0.,
            Heater=>p["ohm"]>0.,
            LowPass=>(p["ohm"]*p["farad"]).is_finite() && p["ohm"]>0. && p["farad"]>0. && p["ohm"]*p["farad"]>0.,
            Thermal=>p["J_per_K"]>0. && p["W_per_K"]>0.,
            Expansion=>p["length_m"]>0.,
            Thermostat=>p["on_V"]>=0.,
            _=>true
        };
        check(positive,"invalid physical parameter")
    }
    fn initial(&self,p:&Values)->Result<f64>{Ok(p["initial"])}
    fn solve(&self,p:&Values,x:&Values,old:Option<f64>,dt:f64)->Result<f64>{
        let relax=|target:f64,rate:f64|old.unwrap()+(target-old.unwrap())*(-(-rate*dt).exp_m1());
        Ok(match self {
            Fringe=>(std::f64::consts::TAU*x["motion"]/p["wavelength_m"]+p["bias_rad"]).cos().powi(2),
            Photodrive=>p["max_V"]*x["fraction"],
            Supply=>p["V"],
            Heater=>x["drive"].powi(2)/p["ohm"],
            LowPass=>relax(x["drive"],1./(p["ohm"]*p["farad"])),
            Thermal=>relax(x["heat"]/p["W_per_K"],p["W_per_K"]/p["J_per_K"]),
            Expansion=>p["length_m"]*p["per_K"]*x["rise"],
            Thermostat=>if x["rise"]<p["target_K"] {p["on_V"]} else {0.},
            Gain=>p["factor"]*x["drive"],
        })
    }
}
pub fn standard()->Registry{
    let mut r=Registry::default();
    let mut add=|name:&str,b:Block,input:&str,output:&str,params:&str,stateful:bool|{
        let inputs=input.split_whitespace().map(|pair|{
            let (k,v)=pair.split_once(':').unwrap(); (k.into(),v.into())
        }).collect();
        let solver=if stateful {"linear-zoh-v1"}else{"algebraic-v1"};
        r.register(name,Model{inputs,output:output.into(),parameters:params.split_whitespace().map(String::from).collect(),solver:solver.into(),stateful},b).unwrap();
    };
    add("supply",Supply,"","V","V",false);
    add("resistor",Heater,"drive:V","W","ohm",false);
    add("rc",LowPass,"drive:V","V","ohm farad initial",true);
    add("thermal",Thermal,"heat:W","delta_K","J_per_K W_per_K initial",true);
    add("expansion",Expansion,"rise:delta_K","m","length_m per_K",false);
    add("thermostat",Thermostat,"rise:delta_K","V","target_K on_V",false);
    add("gain",Gain,"drive:V","V","factor",false);
    add("fringe",Fringe,"motion:m","fraction","wavelength_m bias_rad",false);
    add("photodrive",Photodrive,"fraction:fraction","V","max_V",false);
    r
}
