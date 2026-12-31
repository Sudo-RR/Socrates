// Authoring model only. No execution authority or scientific validation.
export const VERSION = 1;
const id = /^[A-Za-z][A-Za-z0-9_-]{0,63}$/;
const kinds = new Set(["source","optic","detector","controller","scope"]);
const units = new Set(["m","mm","um","nm","s","ms","W","V","1"]);
const clone = x => JSON.parse(JSON.stringify(x));
function requireThat(ok, message) { if (!ok) throw new Error(message); }
function exact(x, keys) {
  requireThat(x && typeof x === "object" && !Array.isArray(x), "Expected object");
  requireThat(Object.keys(x).length === keys.length && keys.every(k => Object.hasOwn(x,k)), "Unknown or missing field");
}
export function validateProject(p) {
  exact(p,["version","name","entities","blocks","links","theory"]);
  requireThat(p.version===VERSION,"Unsupported schema version");
  requireThat(typeof p.name==="string" && p.name.trim().length>0 && p.name.length<=120,"Invalid name");
  for(const k of ["entities","blocks","links","theory"]) requireThat(Array.isArray(p[k]) && p[k].length<=1000,"Invalid collection");
  const ids=new Set();
  for(const e of p.entities) {
    exact(e,["id","kind","position","label"]);
    requireThat(id.test(e.id) && typeof e.id==="string" && !ids.has(e.id),"Duplicate or invalid ID");
    ids.add(e.id);
    requireThat(kinds.has(e.kind),"Unknown entity kind");
    requireThat(typeof e.label==="string" && e.label.length<=120,"Invalid label");
    requireThat(Array.isArray(e.position)&&e.position.length===3&&e.position.every(v=>Number.isFinite(v)&&Math.abs(v)<=1e6),"Invalid position in metres");
  }
  const ports=new Map();
  for(const b of p.blocks) {
    exact(b,["id","entity","inputs","outputs"]);
    requireThat(typeof b.id==="string"&&id.test(b.id)&&!ids.has(b.id),"Duplicate or invalid block ID");
    ids.add(b.id);
    requireThat(p.entities.some(e=>e.id===b.entity),"Missing entity");
    for(const direction of ["inputs","outputs"]) {
      requireThat(Array.isArray(b[direction])&&b[direction].length<=64,"Invalid ports");
      for(const port of b[direction]) {
        exact(port,["id","unit"]);
        const key=b.id+":"+port.id;
        requireThat(typeof port.id==="string"&&id.test(port.id)&&!ports.has(key)&&units.has(port.unit),"Invalid port");
        ports.set(key,{direction,unit:port.unit});
      }
    }
  }
  const occupied=new Set();
  for(const l of p.links) {
    exact(l,["from","to"]);
    const a=ports.get(l.from),b=ports.get(l.to);
    requireThat(a?.direction==="outputs"&&b?.direction==="inputs","Invalid connection");
    requireThat(a.unit===b.unit,"Incompatible units (explicit conversion required)");
    requireThat(!occupied.has(l.to),"Input already connected");
    occupied.add(l.to);
  }
  for(const t of p.theory) {
    exact(t,["declaration","source"]);
    requireThat(typeof t.declaration==="string"&&t.declaration.length>0&&t.declaration.length<=256&&typeof t.source==="string"&&t.source.length<=512,"Invalid theory reference");
  }
  return true;
}
export function serializeProject(p) { validateProject(p); return JSON.stringify(p,null,2); }
export function parseProject(raw) {
  requireThat(typeof raw==="string"&&raw.length<=1_000_000,"Project exceeds size limit");
  const p=JSON.parse(raw); validateProject(p); return p;
}
export function createStore(initial) {
  validateProject(initial);
  let current=clone(initial), past=[],future=[];
  const listeners=new Set();
  const notify=()=>{for(const f of listeners) f(clone(current));};
  return {
    get:()=>clone(current),
    edit(fn){const next=clone(current);fn(next);validateProject(next);past.push(current);if(past.length>100)past.shift();current=next;future=[];notify();},
    replace(p){validateProject(p);past.push(current);if(past.length>100)past.shift();current=clone(p);future=[];notify();},
    undo(){if(past.length){future.push(current);current=past.pop();notify();}},
    redo(){if(future.length){past.push(current);current=future.pop();notify();}},
    subscribe(fn){listeners.add(fn);return()=>listeners.delete(fn);}
  };
}
export const youngProject={
 version:1,name:"Young double slit — authoring model",
 entities:[{id:"laser",kind:"source",position:[0,0,0],label:"Laser"},{id:"slits",kind:"optic",position:[0.25,0,0],label:"Double slit"},{id:"ccd",kind:"detector",position:[1,0,0],label:"Detector"}],
 blocks:[{id:"source",entity:"laser",inputs:[],outputs:[{id:"wave",unit:"nm"}]},{id:"aperture",entity:"slits",inputs:[{id:"wave",unit:"nm"}],outputs:[{id:"wave",unit:"nm"}]},{id:"readout",entity:"ccd",inputs:[{id:"wave",unit:"nm"}],outputs:[]}],
 links:[{from:"source:wave",to:"aperture:wave"},{from:"aperture:wave",to:"readout:wave"}],
 theory:[{declaration:"Young.robust_design",source:"young/theory/Optics.lean"}]
};
