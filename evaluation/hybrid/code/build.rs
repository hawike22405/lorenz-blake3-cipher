fn main() {
    if std::env::var_os("CARGO_FEATURE_CUDA").is_some() {
        let path = std::path::Path::new("../cuda").canonicalize().unwrap();
        println!("cargo:rerun-if-changed=../cuda/libperm.so");
        println!("cargo:rustc-link-search=native={}", path.display());
        println!("cargo:rustc-link-lib=dylib=perm");
        println!("cargo:rustc-link-arg=-Wl,-rpath,{}", path.display());
    }
}
