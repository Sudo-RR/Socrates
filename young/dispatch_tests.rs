use young_dispatch::{dispatch,replacement};
#[test]
fn eligibility() {
    for bit in 0..32 {
        let b=1u32<<bit;
        assert!(dispatch(b,b,b,!b,b));
        assert!(!dispatch(b,!b,b,0,b));
        assert!(!dispatch(0,0,b,b,b));
        assert!(!dispatch(0,0,b,0,!b));
    }
    assert!(!dispatch(0,0,0,0,u32::MAX));
    assert!(dispatch(3,7,5,2,13));
    assert!(!dispatch(3,1,5,2,13));
}
#[test]
fn recovery() {
    assert_eq!(replacement(15000,1500,500,3,false),Some(13500));
    assert_eq!(replacement(200,0,100,2,false),Some(200));
    assert_eq!(replacement(100000,92000,1000,8,false),Some(8000));
    assert_eq!(replacement(15000,0,500,3,true),None);
    for (b,s,n,w) in [(200,1,100,2),(100001,0,500,3),(500,0,99,2),
      (5000,0,1001,2),(500,0,100,1),(5000,0,100,9),
      (500,u32::MAX,100,2),(500,0,u32::MAX,u32::MAX)] {
        assert_eq!(replacement(b,s,n,w,false),None);
    }
}

#[test]
fn sweep() {
    use young_dispatch::{advance,State};
    let mut s=State{index:0,phase:0,spent:0};
    for phase in [1,2,3] {
        s=advance(s,2,1000,500,true,false,false).unwrap();
        assert_eq!(s.phase,phase);
        assert_eq!(s.spent,0);
    }
    assert_eq!(advance(s,2,1000,500,true,false,false),None);
    assert_eq!(advance(s,2,1000,500,false,true,false),None);
    assert_eq!(advance(s,2,1000,u32::MAX,true,true,false),None);
    assert_eq!(advance(s,2,1000,500,true,true,false).unwrap().phase,0);
    s=advance(s,2,1000,500,true,true,true).unwrap();
    assert_eq!(s,State{index:1,phase:2,spent:500});
    s=advance(s,2,1000,500,true,true,false).unwrap();
    assert_eq!(advance(s,2,1000,501,true,true,false),None);
    s=advance(s,2,1000,500,true,true,false).unwrap();
    assert_eq!(s,State{index:2,phase:4,spent:1000});
    assert_eq!(advance(s,2,1000,1,true,true,false),None);
}
