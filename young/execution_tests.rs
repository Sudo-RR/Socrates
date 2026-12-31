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

#[test]
fn exposure_policy() {
    use young_execution::{Command, Live, guard};
    let c = Command { w:532,l:750,d:248,a:40,power:100,divisor:100,ms:10 };
    let s = Live { online:true,mounted:true,tuned:true,interlock:true,settled:true,
        dark:1,remaining:500,filter:100,wavelength:532 };
    assert_eq!(guard(c,s),0);
    assert_eq!(guard(c,Live{ interlock:false,filter:1,remaining:9,..s }),28);
    assert_eq!(guard(Command{ l:u32::MAX,..c },s),2);
    assert_eq!(guard(Command{ power:u32::MAX,..c },s),1);
    let bare = Live{filter:1,..s};
    for (power,ms,expected) in [(1000,500,224),(250,15,128),(500,1,32),(250,14,0)] {
        assert_eq!(guard(Command{power,ms,divisor:1,..c},bare),expected);
    }
}
