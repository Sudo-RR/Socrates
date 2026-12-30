use young_execution::allow;
#[test]
fn interlocks() {
    assert!(allow(true,true,true,2,500,400,500,100));
    for i in 0..3 {
        assert!(!allow(i!=0,i!=1,i!=2,0,500,0,500,100));
    }
    for (dark,life,spent,budget,batch) in [
        (3,500,0,500,100),(0,499,400,500,100),(0,500,400,499,100),
        (0,500,0,500,0),(0,0,0,500,1),(0,100001,0,500,1),
        (0,500,0,100001,1),(0,500,u32::MAX,500,1),(0,500,2,500,u32::MAX)
    ] { assert!(!allow(true,true,true,dark,life,spent,budget,batch)); }
    assert!(allow(true,true,true,0,100000,99999,100000,1));
}
