//! Hands Tauri its configuration, and the feature one-file the content key of the packed .NET process.
use std::hash::{DefaultHasher, Hash, Hasher};

fn main() {
    if let Ok(path) = std::env::var("APP_PROCESS") {
        let mut hasher = DefaultHasher::new();
        std::fs::read(&path).expect("APP_PROCESS names no file").hash(&mut hasher);
        println!("cargo:rustc-env=APP_KEY={:x}", hasher.finish());
        println!("cargo:rerun-if-changed={path}");
    }

    println!("cargo:rerun-if-env-changed=APP_PROCESS");
    tauri_build::build();
}
