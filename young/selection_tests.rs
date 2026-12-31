#[test]
fn intent() {
    use young_protocol::select;
    for (w,p) in [(450,100),(532,100),(650,200)] {
        let plan=select(w,1600,500,5000).unwrap();
        let d=plan.design();
        assert_eq!((d.wave_nm.lo,d.wave_nm.hi),(w,w+2));
        assert_eq!((d.distance_mm.lo,d.distance_mm.hi),(750,770));
        assert_eq!((d.separation_um.lo,d.separation_um.hi),(248,252));
        assert_eq!((d.pitch_um.lo,d.pitch_um.hi),(p,p+6));
        assert_eq!(d.events,5000);
    }
    for (w,t,b,n) in [(532,500,0,1),(399,1600,500,1),(532,1600,500,100001),
        (532,u32::MAX,500,1),(532,1600,u32::MAX,1)] {
        assert!(select(w,t,b,n).is_none());
    }
}
