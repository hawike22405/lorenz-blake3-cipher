use lorenz_blake3_cipher::{cipher as reference, fast};
use rand::{rngs::StdRng, SeedableRng};
use std::{
    env,
    io::{self, Read},
    time::Instant,
};
fn main() {
    let a: Vec<_> = env::args().collect();
    if a[1] == "probe" {
        #[cfg(feature = "cuda")]
        {
            extern "C" {
                fn check_device() -> i32;
            }
            std::process::exit(unsafe { check_device() });
        }
        #[cfg(not(feature = "cuda"))]
        panic!("CPU-only build");
    }
    let w = a[2].parse::<u32>().unwrap();
    let h = a[3].parse::<u32>().unwrap();
    let c = a[4].parse::<u8>().unwrap();
    let n = reference::payload_len(w, h, c).expect("invalid input shape");
    let mut data = Vec::new();
    io::stdin()
        .take(n as u64 + 1)
        .read_to_end(&mut data)
        .unwrap();
    assert_eq!(data.len(), n);
    // Public deterministic fixtures exclusively for regression testing. Never emit ciphertext.
    let mut rng = StdRng::seed_from_u64(a[5].parse().unwrap());
    let key = [42u8; 32];
    macro_rules! bench {
        ($m:ident) => {{
            let t = Instant::now();
            let mut blob = $m::encrypt(&key, &data, w, h, c, &mut rng).unwrap();
            let enc = t.elapsed().as_secs_f64();
            let t = Instant::now();
            let recovered = $m::decrypt(&key, &blob).unwrap();
            let dec = t.elapsed().as_secs_f64();
            assert_eq!(recovered.len(), data.len());
            assert!(data == recovered);
            drop(recovered);
            assert!($m::decrypt(&[43; 32], &blob).is_none());
            blob.payload[0] ^= 1;
            assert!($m::decrypt(&key, &blob).is_none());
            blob.payload[0] ^= 1;
            blob.tag[0] ^= 1;
            assert!($m::decrypt(&key, &blob).is_none());
            blob.tag[0] ^= 1;
            blob.header.iv[0] ^= 1;
            assert!($m::decrypt(&key, &blob).is_none());
            blob.header.iv[0] ^= 1;
            let digest = blake3::hash(&blob.serialize());
            println!("{} {} {}", digest, enc, dec);
        }};
    }
    if a[1] == "baseline" {
        bench!(reference)
    } else {
        bench!(fast)
    }
}
