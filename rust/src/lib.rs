use jni::objects::{JClass, JString};
use jni::sys::jstring;
use jni::JNIEnv;

fn valid_package_name(value: &str) -> bool {
    if value.is_empty() || value.len() > 255 { return false; }
    let parts: Vec<&str> = value.split('.').collect();
    parts.len() >= 2 && parts.iter().all(|part| {
        let mut chars = part.chars();
        matches!(chars.next(), Some(c) if c.is_ascii_alphabetic())
            && chars.all(|c| c.is_ascii_alphanumeric() || c == '_')
    })
}

fn java_string(env: &mut JNIEnv, value: String) -> jstring {
    env.new_string(value).expect("JNI string allocation").into_raw()
}

#[no_mangle]
pub extern "system" fn Java_com_nonarpbl3_skyrimlauncher_MainActivity_nativeValidatePackage(
    mut env: JNIEnv,
    _class: JClass,
    package: JString,
) -> jstring {
    let value: String = match env.get_string(&package) {
        Ok(s) => s.into(),
        Err(_) => return java_string(&mut env, "Не удалось прочитать имя пакета".into()),
    };
    let message = if valid_package_name(&value) {
        format!("Имя пакета корректно: {value}")
    } else {
        "Некорректное имя пакета Android".to_string()
    };
    java_string(&mut env, message)
}

#[no_mangle]
pub extern "system" fn Java_com_nonarpbl3_skyrimlauncher_MainActivity_nativeCoreInfo(
    mut env: JNIEnv,
    _class: JClass,
) -> jstring {
    java_string(
        &mut env,
        format!("Rust core 0.1.0 • {}", std::env::consts::ARCH),
    )
}

#[cfg(test)]
mod tests {
    use super::valid_package_name;
    #[test] fn accepts_package() { assert!(valid_package_name("com.tj.skyrim")); }
    #[test] fn rejects_single_segment() { assert!(!valid_package_name("skyrim")); }
    #[test] fn rejects_invalid_chars() { assert!(!valid_package_name("com.bad-name.app")); }
}
