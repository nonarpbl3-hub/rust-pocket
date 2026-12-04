use jni::objects::JObject;
use jni::sys::jstring;
use jni::JNIEnv;
use std::hint::black_box;
use std::time::Instant;

fn runtime_report() -> String {
    let threads = std::thread::available_parallelism()
        .map(|count| count.get())
        .unwrap_or(1);

    format!(
        "Rust core v{} • {} • {} worker threads",
        env!("CARGO_PKG_VERSION"),
        std::env::consts::ARCH,
        threads
    )
}

fn run_cpu_benchmark() -> String {
    const ITERATIONS: u64 = 4_000_000;
    let started = Instant::now();
    let mut value = 0x9E37_79B9_7F4A_7C15_u64;

    for index in 0..ITERATIONS {
        value = value
            .wrapping_add(index ^ 0xA076_1D64_78BD_642F)
            .rotate_left(11)
            .wrapping_mul(0xE703_7ED1_A0B4_28DB);
        value ^= value >> 23;
    }

    let elapsed_ms = started.elapsed().as_secs_f64() * 1_000.0;
    let checksum = black_box(value);

    format!(
        "{:.1} ms for {} operations • checksum {:016X}",
        elapsed_ms, ITERATIONS, checksum
    )
}

fn to_jstring(mut env: JNIEnv, value: String) -> jstring {
    match env.new_string(value) {
        Ok(java_string) => java_string.into_raw(),
        Err(_) => std::ptr::null_mut(),
    }
}

#[no_mangle]
pub extern "system" fn Java_com_nonarpbl3_cyberdeck_MainActivity_nativeRuntimeInfo(
    env: JNIEnv,
    _this: JObject,
) -> jstring {
    to_jstring(env, runtime_report())
}

#[no_mangle]
pub extern "system" fn Java_com_nonarpbl3_cyberdeck_MainActivity_nativeRunBenchmark(
    env: JNIEnv,
    _this: JObject,
) -> jstring {
    to_jstring(env, run_cpu_benchmark())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn runtime_report_contains_rust_and_architecture() {
        let report = runtime_report();
        assert!(report.contains("Rust core"));
        assert!(report.contains(std::env::consts::ARCH));
    }

    #[test]
    fn benchmark_returns_operation_count_and_checksum() {
        let result = run_cpu_benchmark();
        assert!(result.contains("4000000 operations"));
        assert!(result.contains("checksum"));
    }
}
