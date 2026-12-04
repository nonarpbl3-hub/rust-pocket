use std::sync::atomic::{AtomicI32, Ordering};

static COUNT: AtomicI32 = AtomicI32::new(0);

#[no_mangle]
pub extern "system" fn Java_com_example_rustpocket_MainActivity_nativeGetCount(
    _env: *mut std::ffi::c_void,
    _this: *mut std::ffi::c_void,
) -> i32 {
    COUNT.load(Ordering::Relaxed)
}

#[no_mangle]
pub extern "system" fn Java_com_example_rustpocket_MainActivity_nativeIncrement(
    _env: *mut std::ffi::c_void,
    _this: *mut std::ffi::c_void,
) -> i32 {
    COUNT.fetch_add(1, Ordering::Relaxed) + 1
}
