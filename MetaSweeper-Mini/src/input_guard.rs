//! Mouse-input authenticity gate.
//!
//! Raw Input is registered for the game window and `WM_INPUT` is parsed, but
//! the per-click decision uses a low-level mouse hook: it runs before the
//! window receives `WM_LBUTTONDOWN`, so ordering is deterministic, and it
//! exposes `LLMHF_INJECTED` for `SendInput`/`mouse_event`.
//!
//! `PostMessage` never reaches the hook and produces no `WM_INPUT`, so a
//! posted click has no fresh real press and is dropped. Injected input is
//! flagged. A fast left-click sequence is rejected in `main` as well.

pub use imp::*;

#[cfg(windows)]
mod imp {
    use std::{
        mem::size_of,
        ptr::null_mut,
        sync::{
            atomic::{AtomicBool, AtomicIsize, AtomicU64, Ordering},
            OnceLock,
        },
    };
    use windows_sys::Win32::{
        Foundation::{HWND, LPARAM, LRESULT, POINT, RECT, WPARAM},
        Graphics::Gdi::ScreenToClient,
        System::{LibraryLoader::GetModuleHandleW, SystemInformation::GetTickCount64},
        UI::{
            Input::{
                GetRawInputData, RegisterRawInputDevices, RAWINPUT, RAWINPUTDEVICE, RAWINPUTHEADER,
                RIDEV_INPUTSINK, RID_INPUT, RIM_TYPEMOUSE,
            },
            WindowsAndMessaging::{
                CallNextHookEx, GetClientRect, IsChild, SetWindowsHookExW, WindowFromPoint,
                LLMHF_INJECTED, LLMHF_LOWER_IL_INJECTED, MSLLHOOKSTRUCT, WH_MOUSE_LL,
                WM_LBUTTONDOWN, WM_RBUTTONDOWN,
            },
        },
    };

    const RI_MOUSE_LEFT_BUTTON_DOWN: u16 = 0x0001;
    const PRESS_FRESH_MS: u64 = 250;
    const INJECTED_WINDOW_MS: u64 = 150;

    struct Press {
        seq: AtomicU64,
        at: AtomicU64,
        consumed: AtomicU64,
    }

    impl Press {
        const fn new() -> Self {
            Self {
                seq: AtomicU64::new(0),
                at: AtomicU64::new(0),
                consumed: AtomicU64::new(0),
            }
        }

        fn record(&self, now: u64) {
            self.seq.fetch_add(1, Ordering::Relaxed);
            self.at.store(now, Ordering::Relaxed);
        }

        fn accept(&self, now: u64) -> bool {
            let seq = self.seq.load(Ordering::Relaxed);
            if seq == 0 || seq == self.consumed.load(Ordering::Relaxed) {
                return false;
            }
            if now.saturating_sub(self.at.load(Ordering::Relaxed)) > PRESS_FRESH_MS {
                return false;
            }
            self.consumed.store(seq, Ordering::Relaxed);
            true
        }
    }

    static LEFT: Press = Press::new();
    static RIGHT: Press = Press::new();
    static INJECTED_AT: AtomicU64 = AtomicU64::new(0);
    static GAME_HWND: AtomicIsize = AtomicIsize::new(0);
    static REGISTERED: AtomicBool = AtomicBool::new(false);
    static HOOKED: AtomicBool = AtomicBool::new(false);
    static HOOK: AtomicIsize = AtomicIsize::new(0);
    static ERRORS: OnceLock<String> = OnceLock::new();
    static RAW_LEFT: AtomicU64 = AtomicU64::new(0);
    static RAW_LAST: AtomicU64 = AtomicU64::new(0);

    /// Registers Raw Input and the low-level hook for the game window.
    /// Idempotent; call once after the window exists.
    pub fn install(hwnd: HWND) -> bool {
        if GAME_HWND.load(Ordering::Relaxed) == 0 {
            GAME_HWND.store(hwnd as isize, Ordering::Relaxed);
        }
        let mut errors = Vec::new();
        if !REGISTERED.load(Ordering::Relaxed) {
            let device = RAWINPUTDEVICE {
                usUsagePage: 0x01,
                usUsage: 0x02,
                dwFlags: RIDEV_INPUTSINK,
                hwndTarget: hwnd,
            };
            let ok =
                unsafe { RegisterRawInputDevices(&device, 1, size_of::<RAWINPUTDEVICE>() as u32) }
                    != 0;
            REGISTERED.store(ok, Ordering::Relaxed);
            if !ok {
                errors.push(format!(
                    "RegisterRawInputDevices failed: {}",
                    std::io::Error::last_os_error()
                ));
            }
        }
        if !HOOKED.load(Ordering::Relaxed) {
            let module = unsafe { GetModuleHandleW(std::ptr::null()) };
            let hook = unsafe { SetWindowsHookExW(WH_MOUSE_LL, Some(mouse_hook), module, 0) };
            let ok = !hook.is_null();
            if ok {
                HOOK.store(hook as isize, Ordering::Relaxed);
            }
            HOOKED.store(ok, Ordering::Relaxed);
            if !ok {
                errors.push(format!(
                    "SetWindowsHookExW(WH_MOUSE_LL) failed: {}",
                    std::io::Error::last_os_error()
                ));
            }
        }
        if !errors.is_empty() && ERRORS.get().is_none() {
            let _ = ERRORS.set(errors.join("; "));
        }
        ready()
    }

    pub fn ready() -> bool {
        REGISTERED.load(Ordering::Relaxed) && HOOKED.load(Ordering::Relaxed)
    }

    pub fn startup_error() -> Option<String> {
        ERRORS.get().cloned()
    }

    pub fn accept_left() -> bool {
        if !HOOKED.load(Ordering::Relaxed) {
            return true;
        }
        let now = unsafe { GetTickCount64() };
        LEFT.accept(now) && !injected_recently(now)
    }

    pub fn accept_right() -> bool {
        if !HOOKED.load(Ordering::Relaxed) {
            return true;
        }
        let now = unsafe { GetTickCount64() };
        RIGHT.accept(now) && !injected_recently(now)
    }

    fn injected_recently(now: u64) -> bool {
        let at = INJECTED_AT.load(Ordering::Relaxed);
        at != 0 && now.saturating_sub(at) <= INJECTED_WINDOW_MS
    }

    /// Parses `WM_INPUT` so Raw Input is active and the device path is
    /// exercised. The click gate uses the hook above because it is ordered
    /// before the legacy mouse message.
    pub fn handle_raw_input(lparam: LPARAM) {
        let header_size = size_of::<RAWINPUTHEADER>() as u32;
        let mut size = 0u32;
        let probe =
            unsafe { GetRawInputData(lparam as _, RID_INPUT, null_mut(), &mut size, header_size) };
        if probe == u32::MAX || size < header_size {
            return;
        }
        let mut buffer = vec![0u64; (size as usize).div_ceil(8)];
        let mut copied = size;
        let got = unsafe {
            GetRawInputData(
                lparam as _,
                RID_INPUT,
                buffer.as_mut_ptr().cast(),
                &mut copied,
                header_size,
            )
        };
        if got == u32::MAX || got < header_size {
            return;
        }
        let raw = unsafe { &*buffer.as_ptr().cast::<RAWINPUT>() };
        if raw.header.dwType != RIM_TYPEMOUSE {
            return;
        }
        let mouse = unsafe { &raw.data.mouse };
        let flags = unsafe { mouse.Anonymous.Anonymous.usButtonFlags };
        let now = unsafe { GetTickCount64() };
        RAW_LAST.store(now, Ordering::Relaxed);
        if flags & RI_MOUSE_LEFT_BUTTON_DOWN != 0 {
            RAW_LEFT.fetch_add(1, Ordering::Relaxed);
        }
    }

    unsafe extern "system" fn mouse_hook(code: i32, wparam: WPARAM, lparam: LPARAM) -> LRESULT {
        if code >= 0 {
            let info = &*(lparam as *const MSLLHOOKSTRUCT);
            let now = GetTickCount64();
            let injected = info.flags & (LLMHF_INJECTED | LLMHF_LOWER_IL_INJECTED) != 0;
            if injected {
                INJECTED_AT.store(now, Ordering::Relaxed);
            } else if wparam as u32 == WM_LBUTTONDOWN || wparam as u32 == WM_RBUTTONDOWN {
                let game = GAME_HWND.load(Ordering::Relaxed) as HWND;
                let target = WindowFromPoint(info.pt);
                if !game.is_null() && (target == game || IsChild(game, target) != 0) {
                    let mut point = POINT {
                        x: info.pt.x,
                        y: info.pt.y,
                    };
                    let mut rect = RECT::default();
                    if ScreenToClient(game, &mut point) != 0
                        && GetClientRect(game, &mut rect) != 0
                        && point.x >= rect.left
                        && point.x < rect.right
                        && point.y >= rect.top
                        && point.y < rect.bottom
                    {
                        if wparam as u32 == WM_LBUTTONDOWN {
                            LEFT.record(now);
                        } else {
                            RIGHT.record(now);
                        }
                    }
                }
            }
        }
        CallNextHookEx(HOOK.load(Ordering::Relaxed) as *mut _, code, wparam, lparam)
    }

    #[cfg(test)]
    mod tests {
        use super::*;

        #[test]
        fn a_press_is_consumed_once_and_expires() {
            let press = Press::new();
            assert!(!press.accept(1_000));
            press.record(1_000);
            assert!(press.accept(1_000));
            assert!(!press.accept(1_000));
            press.record(2_000);
            assert!(!press.accept(2_300));
            assert!(press.accept(2_100));
        }
    }
}

#[cfg(not(windows))]
mod imp {
    pub fn install(_hwnd: *mut std::ffi::c_void) -> bool {
        true
    }

    pub fn ready() -> bool {
        true
    }

    pub fn startup_error() -> Option<String> {
        None
    }

    pub fn accept_left() -> bool {
        true
    }

    pub fn accept_right() -> bool {
        true
    }

    pub fn handle_raw_input(_lparam: isize) {}
}
