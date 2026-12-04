mod aether;

use jni::objects::{JByteArray, JObject};
use jni::sys::{jbyteArray, jstring};
use jni::JNIEnv;
use std::ptr;

fn bytes_result(mut env: JNIEnv, result: Result<Vec<u8>, String>) -> jbyteArray {
    match result {
        Ok(bytes) => match env.byte_array_from_slice(&bytes) {
            Ok(array) => array.into_raw(),
            Err(error) => {
                let _ = env.throw_new("java/lang/IllegalStateException", error.to_string());
                ptr::null_mut()
            }
        },
        Err(message) => {
            let _ = env.throw_new("java/lang/IllegalArgumentException", message);
            ptr::null_mut()
        }
    }
}

fn process_bytes(mut env: JNIEnv, input: JByteArray, decompress: bool) -> jbyteArray {
    let data = match env.convert_byte_array(&input) {
        Ok(data) => data,
        Err(error) => {
            let _ = env.throw_new("java/lang/IllegalArgumentException", error.to_string());
            return ptr::null_mut();
        }
    };

    let result = if decompress {
        aether::decompress(&data)
    } else {
        aether::compress(&data)
    };
    bytes_result(env, result)
}

fn to_jstring(mut env: JNIEnv, value: String) -> jstring {
    match env.new_string(value) {
        Ok(java_string) => java_string.into_raw(),
        Err(_) => ptr::null_mut(),
    }
}

#[no_mangle]
pub extern "system" fn Java_com_nonarpbl3_aether_MainActivity_nativeCompress(
    env: JNIEnv,
    _this: JObject,
    input: JByteArray,
) -> jbyteArray {
    process_bytes(env, input, false)
}

#[no_mangle]
pub extern "system" fn Java_com_nonarpbl3_aether_MainActivity_nativeDecompress(
    env: JNIEnv,
    _this: JObject,
    input: JByteArray,
) -> jbyteArray {
    process_bytes(env, input, true)
}

#[no_mangle]
pub extern "system" fn Java_com_nonarpbl3_aether_MainActivity_nativeRuntimeInfo(
    env: JNIEnv,
    _this: JObject,
) -> jstring {
    let threads = std::thread::available_parallelism()
        .map(|value| value.get())
        .unwrap_or(1);
    to_jstring(
        env,
        format!(
            "AETHER CM v{} • Rust {} • {} threads • 8 context tables + Match • adaptive mixer/APM",
            env!("CARGO_PKG_VERSION"),
            std::env::consts::ARCH,
            threads
        ),
    )
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn native_engine_roundtrips_multiple_sizes() {
        for size in [0usize, 1, 2, 7, 8, 31, 256, 4096] {
            let input: Vec<u8> = (0..size).map(|n| (n.wrapping_mul(37) & 255) as u8).collect();
            let archive = aether::compress(&input).unwrap();
            assert_eq!(aether::decompress(&archive).unwrap(), input);
        }
    }
}
