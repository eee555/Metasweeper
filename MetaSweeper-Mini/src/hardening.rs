//! Process mitigations applied from the CRT TLS callback, before Rust starts.
//!
//! Only raw Win32 calls live here: the callback runs before the CRT and before
//! any allocation or formatting is available. `platform` re-applies and
//! verifies every policy later, where logging is safe.

pub const DEP_EARLY: u32 = 1 << 0;
pub const STRICT_HANDLE_EARLY: u32 = 1 << 1;
pub const EXTENSION_POINT_EARLY: u32 = 1 << 2;
pub const IMAGE_LOAD_EARLY: u32 = 1 << 3;

/// Bits of the policies the TLS callback successfully applied.
pub fn early_applied() -> u32 {
    imp::EARLY_APPLIED.load(std::sync::atomic::Ordering::Relaxed)
}

#[cfg(windows)]
mod imp {
    use std::{
        ffi::c_void,
        mem::size_of,
        sync::atomic::{AtomicBool, AtomicU32, Ordering},
    };
    use windows_sys::Win32::System::{
        SystemServices::{
            PROCESS_MITIGATION_DEP_POLICY, PROCESS_MITIGATION_EXTENSION_POINT_DISABLE_POLICY,
            PROCESS_MITIGATION_IMAGE_LOAD_POLICY, PROCESS_MITIGATION_STRICT_HANDLE_CHECK_POLICY,
        },
        Threading::{
            GetCurrentProcess, GetProcessMitigationPolicy, ProcessDEPPolicy,
            ProcessExtensionPointDisablePolicy, ProcessImageLoadPolicy,
            ProcessStrictHandleCheckPolicy, SetProcessMitigationPolicy, PROCESS_MITIGATION_POLICY,
        },
    };

    pub static EARLY_APPLIED: AtomicU32 = AtomicU32::new(0);
    static STARTED: AtomicBool = AtomicBool::new(false);

    fn apply<T: Default + Copy>(
        policy: PROCESS_MITIGATION_POLICY,
        value: &T,
        verified: impl Fn(&T) -> bool,
        bit: u32,
    ) {
        unsafe {
            SetProcessMitigationPolicy(policy, value as *const T as *const c_void, size_of::<T>());
        }
        let Ok(actual) = read::<T>(policy) else {
            return;
        };
        if verified(&actual) {
            EARLY_APPLIED.fetch_or(bit, Ordering::Relaxed);
        }
    }

    fn read<T: Default + Copy>(policy: PROCESS_MITIGATION_POLICY) -> Result<T, ()> {
        let mut actual = T::default();
        let ok = unsafe {
            GetProcessMitigationPolicy(
                GetCurrentProcess(),
                policy,
                (&mut actual as *mut T).cast(),
                size_of::<T>(),
            )
        } != 0;
        ok.then_some(actual).ok_or(())
    }

    pub(super) fn apply_early() {
        if STARTED.swap(true, Ordering::SeqCst) {
            return;
        }
        let mut dep = PROCESS_MITIGATION_DEP_POLICY::default();
        dep.Anonymous.Flags = 0b11;
        dep.Permanent = true;
        let mut strict = PROCESS_MITIGATION_STRICT_HANDLE_CHECK_POLICY::default();
        // Permanent enforcement is only accepted together with exception raising.
        strict.Anonymous.Flags = 0b11;
        let mut extension = PROCESS_MITIGATION_EXTENSION_POINT_DISABLE_POLICY::default();
        extension.Anonymous.Flags = 1;
        let mut image = PROCESS_MITIGATION_IMAGE_LOAD_POLICY::default();
        // Keep low-integrity image blocking for later: the watchdog child is
        // launched from this executable, and a low-integrity install must still
        // be able to start it.
        image.Anonymous.Flags = 0b101;
        apply(
            ProcessDEPPolicy,
            &dep,
            |actual| unsafe { actual.Anonymous.Flags } & 0b1 == 0b1 && actual.Permanent,
            super::DEP_EARLY,
        );
        apply(
            ProcessStrictHandleCheckPolicy,
            &strict,
            |actual| unsafe { actual.Anonymous.Flags } & 0b11 == 0b11,
            super::STRICT_HANDLE_EARLY,
        );
        apply(
            ProcessExtensionPointDisablePolicy,
            &extension,
            |actual| unsafe { actual.Anonymous.Flags } & 0b1 == 0b1,
            super::EXTENSION_POINT_EARLY,
        );
        apply(
            ProcessImageLoadPolicy,
            &image,
            |actual| unsafe { actual.Anonymous.Flags } & 0b101 == 0b101,
            super::IMAGE_LOAD_EARLY,
        );
        // The Microsoft-signed-only policy is applied later, after the game
        // has spawned its unsigned watchdog child. Applying it here would make
        // CreateProcess of our own executable fail with access denied.
    }

    const DLL_PROCESS_ATTACH: u32 = 1;

    unsafe extern "system" fn tls_callback(_: *mut c_void, reason: u32, _: *mut c_void) {
        if reason == DLL_PROCESS_ATTACH {
            apply_early();
        }
    }

    #[used]
    #[link_section = ".CRT$XLB"]
    static TLS_CALLBACK: unsafe extern "system" fn(*mut c_void, u32, *mut c_void) = tls_callback;
}

#[cfg(not(windows))]
mod imp {
    use std::sync::atomic::AtomicU32;

    pub static EARLY_APPLIED: AtomicU32 = AtomicU32::new(0);
}

#[cfg(all(test, windows))]
mod tests {
    use super::*;

    #[test]
    fn early_mitigations_are_verified_not_just_attempted() {
        let expected = DEP_EARLY | STRICT_HANDLE_EARLY | EXTENSION_POINT_EARLY | IMAGE_LOAD_EARLY;
        assert!(
            early_applied() & expected == expected,
            "early TLS callback did not apply mitigations: {:#x}",
            early_applied()
        );
    }
}
