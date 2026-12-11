//! Every platform difference lives here. The rest of the crate calls these
//! functions through one API regardless of the target.

pub use imp::*;

pub fn double_click_time() -> std::time::Duration {
    let milliseconds = sdl3::hint::get("SDL_MOUSE_DOUBLE_CLICK_TIME")
        .and_then(|value| value.parse().ok())
        .unwrap_or_else(|| {
            #[cfg(windows)]
            {
                unsafe { windows_sys::Win32::UI::Input::KeyboardAndMouse::GetDoubleClickTime() }
            }
            #[cfg(not(windows))]
            {
                500
            }
        });
    std::time::Duration::from_millis(u64::from(milliseconds))
}

pub fn apply_process_hardening() {
    #[cfg(windows)]
    imp::apply_process_hardening();
}

pub fn deny_remote_memory_read() {
    #[cfg(windows)]
    if let Err(error) = imp::deny_remote_memory_read() {
        sdl3::log::log_warn(
            sdl3::log::Category::Application,
            &format!("could not restrict process memory access: {error}"),
        );
    }
}

pub fn audit_environment() -> bool {
    let report = crate::integrity::audit();
    if report.is_clean() {
        return true;
    }
    for module in &report.unknown_modules {
        sdl3::log::log_warn(
            sdl3::log::Category::Application,
            &format!("unknown module loaded: {}", module.display()),
        );
    }
    false
}

pub fn environment_report() -> crate::integrity::Report {
    crate::integrity::audit()
}

pub fn audit_handles() -> bool {
    let report = crate::handles::audit();
    if report.is_clean() {
        return true;
    }
    for reader in &report.readers {
        sdl3::log::log_warn(
            sdl3::log::Category::Application,
            &format!(
                "external process holds memory access: pid={} access={:#x}",
                reader.pid, reader.access
            ),
        );
    }
    false
}

pub fn handle_report() -> crate::handles::Report {
    crate::handles::audit()
}

pub fn wake_event(event_type: u32, code: i32) {
    use sdl3_sys::events::{SDL_Event, SDL_PushEvent};
    let mut event = SDL_Event::default();
    event.user.r#type = event_type;
    event.user.code = code;
    unsafe {
        SDL_PushEvent(&mut event);
    }
}

fn sdl_refresh_rate(window: &sdl3::video::Window) -> Option<f64> {
    use sdl3_sys::video::{SDL_GetCurrentDisplayMode, SDL_GetDisplayForWindow};
    let mode =
        unsafe { SDL_GetCurrentDisplayMode(SDL_GetDisplayForWindow(window.raw())).as_ref()? };
    Some(f64::from(mode.refresh_rate))
}

fn fullscreen_mode(
    window: &sdl3::video::Window,
    board: (i32, i32),
) -> Result<sdl3::video::DisplayMode, String> {
    let display = window.get_display().map_err(|error| error.to_string())?;
    display
        .get_fullscreen_modes()
        .map_err(|error| error.to_string())?
        .into_iter()
        .filter_map(|mode| {
            let width = (mode.w as f32 * mode.pixel_density).round() as i32;
            let height = (mode.h as f32 * mode.pixel_density).round() as i32;
            (width >= board.0 && height >= board.1)
                .then_some((mode, i64::from(width) * i64::from(height)))
        })
        .min_by(|(left, left_area), (right, right_area)| {
            left_area
                .cmp(right_area)
                .then_with(|| right.refresh_rate.total_cmp(&left.refresh_rate))
        })
        .map(|(mode, _)| mode)
        .ok_or_else(|| "No display mode fits the board".into())
}

fn sync_fullscreen_mode(
    window: &sdl3::video::Window,
    mode: &sdl3_sys::video::SDL_DisplayMode,
) -> Result<(), String> {
    if !window.sync() {
        return Err(sdl3::get_error().to_string());
    }
    let expected = (
        (mode.w as f32 * mode.pixel_density).round() as u32,
        (mode.h as f32 * mode.pixel_density).round() as u32,
    );
    if window.size_in_pixels() != expected {
        return Err("The display did not apply the requested fullscreen resolution".into());
    }
    Ok(())
}

pub fn enter_exclusive_fullscreen(
    window: &mut sdl3::video::Window,
    board: (i32, i32),
) -> Result<(), String> {
    let mode = fullscreen_mode(window, board)?.to_ll();
    if !unsafe { sdl3_sys::video::SDL_SetWindowFullscreenMode(window.raw(), &mode) } {
        return Err(sdl3::get_error().to_string());
    }
    let entered = window
        .set_fullscreen(true)
        .map_err(|error| error.to_string())
        .and_then(|()| sync_fullscreen_mode(window, &mode));
    if entered.is_err() {
        let _ = leave_exclusive_fullscreen(window);
    }
    entered
}

pub fn resize_exclusive_fullscreen(
    window: &sdl3::video::Window,
    board: (i32, i32),
) -> Result<(), String> {
    use sdl3_sys::video::{SDL_GetWindowFullscreenMode, SDL_SetWindowFullscreenMode};
    let mode = fullscreen_mode(window, board)?.to_ll();
    let previous = unsafe {
        SDL_GetWindowFullscreenMode(window.raw())
            .as_ref()
            .map(|mode| sdl3::video::DisplayMode::from_ll(mode).to_ll())
    }
    .ok_or_else(|| "No active exclusive fullscreen mode".to_owned())?;
    if !unsafe { SDL_SetWindowFullscreenMode(window.raw(), &mode) } {
        return Err(sdl3::get_error().to_string());
    }
    let resized = sync_fullscreen_mode(window, &mode);
    if resized.is_err() && unsafe { SDL_SetWindowFullscreenMode(window.raw(), &previous) } {
        window.sync();
    }
    resized
}

pub fn leave_exclusive_fullscreen(window: &mut sdl3::video::Window) -> Result<(), String> {
    window
        .set_fullscreen(false)
        .map_err(|error| error.to_string())?;
    if !window.sync() {
        return Err(sdl3::get_error().to_string());
    }
    unsafe {
        sdl3_sys::video::SDL_SetWindowFullscreenMode(window.raw(), std::ptr::null());
    }
    Ok(())
}

pub fn set_counter_hit_test(window: &mut sdl3::video::Window, close: bool) {
    use sdl3::video::HitTestResult::*;
    let raw = window.raw();
    let _ = window.set_hit_test(move |point| {
        let (mut width, mut height) = (0, 0);
        unsafe {
            sdl3_sys::video::SDL_GetWindowSizeInPixels(raw, &mut width, &mut height);
        }
        let (x, y) = (point.x, point.y);
        match (x < 6, x >= width - 6, y < 6, y >= height - 6) {
            (true, _, true, _) => ResizeTopLeft,
            (_, true, true, _) => ResizeTopRight,
            (true, _, _, true) => ResizeBottomLeft,
            (_, true, _, true) => ResizeBottomRight,
            (true, _, _, _) => ResizeLeft,
            (_, true, _, _) => ResizeRight,
            (_, _, true, _) => ResizeTop,
            (_, _, _, true) => ResizeBottom,
            _ if close && y < 37 && x >= width - 24 => Normal,
            _ => Draggable,
        }
    });
}

#[cfg(windows)]
mod imp {
    use crate::config::{Settings, Text};
    use crate::layout::{CounterLayout, Layout, PRESETS};
    use sdl3::keyboard::Mod;
    use sdl3::video::{Window, WindowBuilder, WindowPos};
    use std::{
        cell::Cell,
        ffi::OsString,
        io,
        mem::size_of,
        os::windows::ffi::OsStringExt,
        path::{Path, PathBuf},
        process::Command,
        ptr::null_mut,
    };
    use windows_sys::Win32::{
        Foundation::{HWND, LPARAM, LRESULT, POINT, RECT, WPARAM},
        Graphics::Dwm::{
            DwmExtendFrameIntoClientArea, DwmSetWindowAttribute, DWMWA_CLOAK,
            DWMWA_WINDOW_CORNER_PREFERENCE, DWMWCP_ROUND,
        },
        Graphics::Gdi::{
            ClientToScreen, EnumDisplaySettingsW, GetMonitorInfoW, MonitorFromRect,
            MonitorFromWindow, DEVMODEW, ENUM_CURRENT_SETTINGS, MONITORINFO, MONITORINFOEXW,
            MONITOR_DEFAULTTONEAREST,
        },
        System::Threading::GetCurrentProcess,
        UI::{
            Controls::{
                Dialogs::{
                    CommDlgExtendedError, GetSaveFileNameW, OFN_EXPLORER, OFN_NOCHANGEDIR,
                    OFN_OVERWRITEPROMPT, OFN_PATHMUSTEXIST, OPENFILENAMEW,
                },
                MARGINS,
            },
            HiDpi::GetDpiForWindow,
            Shell::{DefSubclassProc, RemoveWindowSubclass, SetWindowSubclass},
            WindowsAndMessaging::*,
        },
    };

    pub fn apply_process_hardening() {
        use sdl3::log::{log_warn, Category};
        let early = crate::hardening::early_applied();
        const EXPECTED_EARLY: u32 = crate::hardening::DEP_EARLY
            | crate::hardening::STRICT_HANDLE_EARLY
            | crate::hardening::EXTENSION_POINT_EARLY
            | crate::hardening::IMAGE_LOAD_EARLY;
        if early != EXPECTED_EARLY {
            log_warn(
                Category::Application,
                &format!("early mitigations incomplete: {early:#x} of {EXPECTED_EARLY:#x}"),
            );
        }
        use windows_sys::Win32::System::SystemServices::{
            PROCESS_MITIGATION_BINARY_SIGNATURE_POLICY, PROCESS_MITIGATION_DEP_POLICY,
            PROCESS_MITIGATION_DYNAMIC_CODE_POLICY,
            PROCESS_MITIGATION_EXTENSION_POINT_DISABLE_POLICY,
            PROCESS_MITIGATION_IMAGE_LOAD_POLICY, PROCESS_MITIGATION_STRICT_HANDLE_CHECK_POLICY,
        };
        use windows_sys::Win32::System::Threading::{
            GetProcessMitigationPolicy, ProcessDEPPolicy, ProcessDynamicCodePolicy,
            ProcessExtensionPointDisablePolicy, ProcessImageLoadPolicy, ProcessSignaturePolicy,
            ProcessStrictHandleCheckPolicy, SetProcessMitigationPolicy, PROCESS_MITIGATION_POLICY,
        };

        fn apply_policy<T: Default>(
            name: &str,
            policy: PROCESS_MITIGATION_POLICY,
            value: &T,
            flags: impl Fn(&T) -> u32,
        ) {
            let applied = unsafe {
                SetProcessMitigationPolicy(
                    policy,
                    value as *const T as *const std::ffi::c_void,
                    size_of::<T>(),
                ) != 0
            };
            let apply_error = (!applied).then(io::Error::last_os_error);
            let mut actual = T::default();
            let verified = unsafe {
                GetProcessMitigationPolicy(
                    GetCurrentProcess(),
                    policy,
                    (&mut actual as *mut T).cast(),
                    size_of::<T>(),
                ) != 0
            };
            if !verified {
                log_warn(
                    Category::Application,
                    &format!("{name} verification failed: {}", io::Error::last_os_error()),
                );
            } else if flags(&actual) & flags(value) == flags(value) {
                return;
            } else {
                log_warn(
                    Category::Application,
                    &format!(
                        "{name} effective flags {:#x}, expected {:#x}",
                        flags(&actual),
                        flags(value)
                    ),
                );
            }
            if let Some(error) = apply_error {
                log_warn(
                    Category::Application,
                    &format!("{name} could not be applied: {error}"),
                );
            }
        }
        macro_rules! verify {
            ($policy:ident, $value:ident) => {
                apply_policy(stringify!($policy), $policy, &$value, |value| unsafe {
                    value.Anonymous.Flags
                });
            };
        }
        let mut dep = PROCESS_MITIGATION_DEP_POLICY::default();
        dep.Anonymous.Flags = 0b11;
        dep.Permanent = true;
        let mut strict = PROCESS_MITIGATION_STRICT_HANDLE_CHECK_POLICY::default();
        strict.Anonymous.Flags = 0b11;
        let mut extension = PROCESS_MITIGATION_EXTENSION_POINT_DISABLE_POLICY::default();
        extension.Anonymous.Flags = 1;
        let mut dynamic = PROCESS_MITIGATION_DYNAMIC_CODE_POLICY::default();
        dynamic.Anonymous.Flags = 1;
        let mut image = PROCESS_MITIGATION_IMAGE_LOAD_POLICY::default();
        image.Anonymous.Flags = 0b111;
        let mut binary = PROCESS_MITIGATION_BINARY_SIGNATURE_POLICY::default();
        const MICROSOFT_SIGNED_ONLY: u32 = 1;
        binary.Anonymous.Flags = MICROSOFT_SIGNED_ONLY;
        verify!(ProcessDEPPolicy, dep);
        verify!(ProcessStrictHandleCheckPolicy, strict);
        verify!(ProcessExtensionPointDisablePolicy, extension);
        verify!(ProcessDynamicCodePolicy, dynamic);
        verify!(ProcessImageLoadPolicy, image);
        verify!(ProcessSignaturePolicy, binary);
    }

    pub fn deny_remote_memory_read() -> Result<(), String> {
        use std::ptr::{null, null_mut};
        use windows_sys::Win32::{
            Foundation::{LocalFree, ERROR_SUCCESS},
            Security::Authorization::{GetSecurityInfo, SetSecurityInfo, SE_KERNEL_OBJECT},
            Security::{
                CreateWellKnownSid, InitializeSecurityDescriptor, SetSecurityDescriptorDacl,
                WinWorldSid, ACL, DACL_SECURITY_INFORMATION, PSECURITY_DESCRIPTOR,
                SECURITY_DESCRIPTOR, SECURITY_MAX_SID_SIZE,
            },
            System::SystemServices::{ACCESS_DENIED_ACE_TYPE, SECURITY_DESCRIPTOR_REVISION},
            System::Threading::{
                GetCurrentProcess, PROCESS_VM_OPERATION, PROCESS_VM_READ, PROCESS_VM_WRITE,
                PROCESS_WRITE_DAC, PROCESS_WRITE_OWNER,
            },
        };

        #[repr(C, align(8))]
        struct Aligned<const N: usize>([u8; N]);

        let mut sid = Aligned([0u8; SECURITY_MAX_SID_SIZE as usize]);
        let mut sid_len = SECURITY_MAX_SID_SIZE;
        let created = unsafe {
            CreateWellKnownSid(
                WinWorldSid,
                null_mut(),
                sid.0.as_mut_ptr().cast(),
                &mut sid_len,
            )
        };
        if created == 0 {
            return Err(io::Error::last_os_error().to_string());
        }
        let sid_len = sid_len as usize;

        let mut old_acl: *mut ACL = null_mut();
        let mut descriptor: PSECURITY_DESCRIPTOR = null_mut();
        let status = unsafe {
            GetSecurityInfo(
                GetCurrentProcess(),
                SE_KERNEL_OBJECT,
                DACL_SECURITY_INFORMATION,
                null_mut(),
                null_mut(),
                &mut old_acl,
                null_mut(),
                &mut descriptor,
            )
        };
        if status != ERROR_SUCCESS || old_acl.is_null() {
            if !descriptor.is_null() {
                unsafe {
                    LocalFree(descriptor);
                }
            }
            return Err(format!("GetSecurityInfo failed with {status}"));
        }

        let old = unsafe {
            std::slice::from_raw_parts(old_acl.cast::<u8>(), usize::from((*old_acl).AclSize))
        };
        if old.len() < 8 {
            unsafe {
                LocalFree(descriptor);
            }
            return Err("process DACL is malformed".into());
        }
        let ace_count = u16::from_le_bytes([old[4], old[5]]);
        let ace_size = (8 + sid_len + 3) & !3;
        let new_size = old.len() + ace_size;
        if new_size > usize::from(u16::MAX) {
            unsafe {
                LocalFree(descriptor);
            }
            return Err("process DACL is too large".into());
        }

        let mut storage = vec![0u64; new_size.div_ceil(8)];
        let updated =
            unsafe { std::slice::from_raw_parts_mut(storage.as_mut_ptr().cast::<u8>(), new_size) };
        updated[..8].copy_from_slice(&old[..8]);
        updated[2..4].copy_from_slice(&(new_size as u16).to_le_bytes());
        updated[4..6].copy_from_slice(&(ace_count + 1).to_le_bytes());
        updated[8] = ACCESS_DENIED_ACE_TYPE as u8;
        updated[10..12].copy_from_slice(&(ace_size as u16).to_le_bytes());
        let denied = PROCESS_VM_READ
            | PROCESS_VM_WRITE
            | PROCESS_VM_OPERATION
            | PROCESS_WRITE_DAC
            | PROCESS_WRITE_OWNER;
        updated[12..16].copy_from_slice(&denied.to_le_bytes());
        updated[16..16 + sid_len].copy_from_slice(&sid.0[..sid_len]);
        updated[8 + ace_size..].copy_from_slice(&old[8..]);

        let mut local = SECURITY_DESCRIPTOR::default();
        let initialized = unsafe {
            InitializeSecurityDescriptor(
                (&mut local as *mut SECURITY_DESCRIPTOR).cast(),
                SECURITY_DESCRIPTOR_REVISION,
            )
        };
        if initialized == 0 {
            unsafe {
                LocalFree(descriptor);
            }
            return Err(io::Error::last_os_error().to_string());
        }
        let has_dacl = unsafe {
            SetSecurityDescriptorDacl(
                (&mut local as *mut SECURITY_DESCRIPTOR).cast(),
                1,
                updated.as_ptr().cast::<ACL>(),
                0,
            )
        };
        if has_dacl == 0 {
            unsafe {
                LocalFree(descriptor);
            }
            return Err(io::Error::last_os_error().to_string());
        }

        let status = unsafe {
            SetSecurityInfo(
                GetCurrentProcess(),
                SE_KERNEL_OBJECT,
                DACL_SECURITY_INFORMATION,
                null_mut(),
                null_mut(),
                updated.as_ptr().cast::<ACL>(),
                null(),
            )
        };
        unsafe {
            LocalFree(descriptor);
        }
        if status != ERROR_SUCCESS {
            return Err(format!("SetSecurityInfo failed with {status}"));
        }
        Ok(())
    }

    /// Re-reads this process's DACL and confirms the deny ACE is still first.
    /// A same-user owner can always rewrite it, but a missing ACE is itself
    /// evidence that external tooling touched the process.
    pub fn process_dacl_state() -> Result<bool, String> {
        process_dacl_state_for(unsafe {
            windows_sys::Win32::System::Threading::GetCurrentProcess()
        })
    }

    pub fn process_dacl_state_for(
        process: windows_sys::Win32::Foundation::HANDLE,
    ) -> Result<bool, String> {
        use std::ptr::null_mut;
        use windows_sys::Win32::{
            Foundation::LocalFree,
            Security::Authorization::{GetSecurityInfo, SE_KERNEL_OBJECT},
            Security::{
                CreateWellKnownSid, WinWorldSid, ACL, DACL_SECURITY_INFORMATION,
                PSECURITY_DESCRIPTOR, SECURITY_MAX_SID_SIZE,
            },
            System::SystemServices::ACCESS_DENIED_ACE_TYPE,
            System::Threading::{
                PROCESS_VM_OPERATION, PROCESS_VM_READ, PROCESS_VM_WRITE, PROCESS_WRITE_DAC,
                PROCESS_WRITE_OWNER,
            },
        };
        const REQUIRED: u32 = PROCESS_VM_READ
            | PROCESS_VM_WRITE
            | PROCESS_VM_OPERATION
            | PROCESS_WRITE_DAC
            | PROCESS_WRITE_OWNER;
        unsafe {
            let mut everyone = [0u8; SECURITY_MAX_SID_SIZE as usize];
            let mut everyone_len = SECURITY_MAX_SID_SIZE;
            if CreateWellKnownSid(
                WinWorldSid,
                null_mut(),
                everyone.as_mut_ptr().cast(),
                &mut everyone_len,
            ) == 0
            {
                return Err("could not build the Everyone SID".into());
            }
            let everyone_len = everyone_len as usize;
            let mut dacl: *mut ACL = null_mut();
            let mut descriptor: PSECURITY_DESCRIPTOR = null_mut();
            let status = GetSecurityInfo(
                process,
                SE_KERNEL_OBJECT,
                DACL_SECURITY_INFORMATION,
                null_mut(),
                null_mut(),
                &mut dacl,
                null_mut(),
                &mut descriptor,
            );
            if status != 0 {
                if !descriptor.is_null() {
                    LocalFree(descriptor);
                }
                return Err(format!("GetSecurityInfo returned {status}"));
            }
            if dacl.is_null() {
                if !descriptor.is_null() {
                    LocalFree(descriptor);
                }
                return Ok(false);
            }
            let acl = &*dacl;
            let bytes = std::slice::from_raw_parts(dacl.cast::<u8>(), usize::from(acl.AclSize));
            // The deny ACE has to stay first: an allow ACE inserted before it
            // would bypass it even though the deny ACE still exists.
            let intact = if acl.AceCount == 0 || bytes.len() < 16 {
                false
            } else {
                let ace_size = usize::from(u16::from_le_bytes([bytes[10], bytes[11]]));
                let mask = u32::from_le_bytes(bytes[12..16].try_into().unwrap_or([0; 4]));
                let flags = bytes[9];
                let sid_end = 16usize.saturating_add(everyone_len);
                bytes[8] == ACCESS_DENIED_ACE_TYPE as u8
                    && flags == 0
                    && ace_size == (8 + everyone_len + 3) & !3
                    && sid_end <= bytes.len().min(8 + ace_size)
                    && bytes[16..sid_end] == everyone[..everyone_len]
                    && mask & REQUIRED == REQUIRED
            };
            LocalFree(descriptor);
            Ok(intact)
        }
    }

    pub fn process_dacl_intact() -> bool {
        process_dacl_state().unwrap_or(true)
    }

    /// Reports private executable memory. The renderer and gameplay never
    /// allocate RWX pages, so one is a strong sign of injected code.
    pub fn scan_executable_memory() -> Option<String> {
        use std::{ffi::c_void, mem::size_of};
        use windows_sys::Win32::System::Memory::{
            VirtualQuery, MEMORY_BASIC_INFORMATION, MEM_COMMIT, MEM_PRIVATE, PAGE_EXECUTE,
            PAGE_EXECUTE_READ, PAGE_EXECUTE_READWRITE, PAGE_EXECUTE_WRITECOPY,
        };
        let mut address = 0x1_0000usize;
        let limit = 0x0000_7FFF_FFFF_0000usize;
        let mut writable_executable = None;
        while address < limit {
            let mut info = MEMORY_BASIC_INFORMATION::default();
            let written = unsafe {
                VirtualQuery(
                    address as *const c_void,
                    &mut info,
                    size_of::<MEMORY_BASIC_INFORMATION>(),
                )
            };
            if written == 0 {
                break;
            }
            let base = info.BaseAddress as usize;
            let size = info.RegionSize;
            if size == 0 {
                break;
            }
            let protection = info.Protect & 0xFF;
            if info.State == MEM_COMMIT && info.Type == MEM_PRIVATE {
                let executable = matches!(
                    protection,
                    PAGE_EXECUTE
                        | PAGE_EXECUTE_READ
                        | PAGE_EXECUTE_READWRITE
                        | PAGE_EXECUTE_WRITECOPY
                );
                let writable =
                    matches!(protection, PAGE_EXECUTE_READWRITE | PAGE_EXECUTE_WRITECOPY);
                if executable && writable && writable_executable.is_none() {
                    writable_executable =
                        Some(format!("private RWX region {base:#x} ({size} bytes)"));
                }
            }
            address = base.saturating_add(size);
        }
        writable_executable
    }

    /// Checks the prologues of sensitive ntdll exports for common inline-hook
    /// patching. Native stubs start with `4c 8b d1 b8 ...`, not a jump.
    pub fn scan_inline_hooks() -> Option<String> {
        use std::slice;
        use windows_sys::Win32::System::LibraryLoader::{GetModuleHandleW, GetProcAddress};

        const SYMBOLS: &[&str] = &[
            "NtReadVirtualMemory",
            "NtWriteVirtualMemory",
            "NtOpenProcess",
            "NtQueryInformationProcess",
            "NtQuerySystemInformation",
            "NtAllocateVirtualMemory",
            "NtProtectVirtualMemory",
            "NtCreateThreadEx",
        ];
        let module_name: Vec<u16> = "ntdll.dll\0".encode_utf16().collect();
        let module = unsafe { GetModuleHandleW(module_name.as_ptr()) };
        if module.is_null() {
            return None;
        }
        for symbol in SYMBOLS {
            let name = format!("{symbol}\0");
            let address = unsafe { GetProcAddress(module, name.as_ptr()) };
            let Some(address) = address else {
                continue;
            };
            let code = unsafe { slice::from_raw_parts(address as *const u8, 8) };
            let patched = code[0] == 0xE9
                || code[0] == 0xEB
                || (code[0] == 0xFF && code[1] == 0x25)
                || (code[0] == 0x48 && code[1] == 0xB8)
                || (code[0] == 0x68 && code[5] == 0xC3);
            if patched {
                return Some(format!("{symbol} prologue starts with {:02x?}", &code[..4]));
            }
        }
        None
    }

    pub fn font_paths() -> Vec<PathBuf> {
        let windows = std::env::var_os("SystemRoot").unwrap_or_else(|| "C:\\Windows".into());
        vec![PathBuf::from(windows).join("Fonts").join("msyh.ttc")]
    }

    pub fn data_root() -> Result<PathBuf, String> {
        std::env::current_dir().map_err(|e| e.to_string())
    }

    pub fn prepare_root(root: &Path, settings: &Settings) -> Result<(), String> {
        if !root.join("gameSetting.ini").exists() {
            let _ = settings.save(root);
        }
        let _ = std::fs::create_dir_all(root.join("replay"));
        Ok(())
    }

    pub fn fatal(error: &str) {
        use windows_sys::Win32::UI::WindowsAndMessaging::{MessageBoxW, MB_ICONERROR, MB_OK};
        let title: Vec<u16> = "MetaSweeper-Mini\0".encode_utf16().collect();
        let text: Vec<u16> = error.encode_utf16().chain(std::iter::once(0)).collect();
        unsafe {
            MessageBoxW(
                std::ptr::null_mut(),
                text.as_ptr(),
                title.as_ptr(),
                MB_OK | MB_ICONERROR,
            );
        }
    }

    pub fn open_directory(path: &Path) -> io::Result<()> {
        Command::new("explorer").arg(path).spawn().map(|_| ())
    }

    pub fn place_main_window(
        builder: &mut WindowBuilder,
        _position: Option<(i32, i32)>,
        _wayland: bool,
    ) {
        builder.hidden().position_centered();
    }

    pub fn show_main(window: &mut Window) {
        show_cloaked(window);
    }

    pub fn show_dialog(window: &mut Window) {
        show_cloaked(window);
        window.raise();
    }

    pub fn set_dialog_caption_buttons(window: &Window, allow_close: bool) {
        let Some(hwnd) = hwnd(window) else { return };
        let mut disabled = WS_MINIMIZEBOX;
        if !allow_close {
            disabled |= WS_SYSMENU;
        }
        remove_window_styles(hwnd, disabled);
    }

    pub fn disable_maximize_button(window: &Window) {
        if let Some(hwnd) = hwnd(window) {
            remove_window_styles(hwnd, WS_MAXIMIZEBOX);
        }
    }

    fn remove_window_styles(hwnd: HWND, styles: u32) {
        unsafe {
            let style = GetWindowLongPtrW(hwnd, GWL_STYLE);
            SetWindowLongPtrW(hwnd, GWL_STYLE, style & !(styles as isize));
            SetWindowPos(
                hwnd,
                null_mut(),
                0,
                0,
                0,
                0,
                SWP_FRAMECHANGED | SWP_NOMOVE | SWP_NOSIZE | SWP_NOZORDER | SWP_NOACTIVATE,
            );
        }
    }

    pub fn uncloak(window: &Window) {
        let Some(hwnd) = hwnd(window) else { return };
        let off: i32 = 0;
        unsafe {
            DwmSetWindowAttribute(
                hwnd,
                DWMWA_CLOAK as u32,
                (&off as *const i32).cast(),
                size_of::<i32>() as u32,
            );
        }
    }

    pub fn stage_offscreen(window: &mut Window) -> Option<(i32, i32)> {
        let position = window.position();
        window.set_position(WindowPos::Positioned(-32000), WindowPos::Positioned(-32000));
        Some(position)
    }

    pub fn restore_position(window: &mut Window, position: (i32, i32)) {
        window.set_position(
            WindowPos::Positioned(position.0),
            WindowPos::Positioned(position.1),
        );
    }

    fn show_cloaked(window: &mut Window) {
        if let Some(hwnd) = hwnd(window) {
            let on: i32 = 1;
            unsafe {
                DwmSetWindowAttribute(
                    hwnd,
                    DWMWA_CLOAK as u32,
                    (&on as *const i32).cast(),
                    size_of::<i32>() as u32,
                );
            }
        }
        window.show();
    }

    pub fn set_capture_guard(window: &Window, enabled: bool) {
        if let Some(handle) = hwnd(window) {
            let affinity = if enabled {
                WDA_EXCLUDEFROMCAPTURE
            } else {
                WDA_NONE
            };
            if unsafe { SetWindowDisplayAffinity(handle, affinity) } == 0 {
                sdl3::log::log(&format!(
                    "SetWindowDisplayAffinity failed: {}",
                    io::Error::last_os_error()
                ));
            }
        }
    }

    pub fn fit_to_screen(window: &Window, (x, y): (i32, i32)) {
        let Some(hwnd) = hwnd(window) else { return };
        let Some(size) = bounds(hwnd) else { return };
        let desired = RECT {
            left: x,
            top: y,
            right: x.saturating_add(width(size)),
            bottom: y.saturating_add(height(size)),
        };
        let Some(work) = work_area(desired) else {
            return;
        };
        move_window(
            hwnd,
            x.min(work.right - width(size)).max(work.left),
            y.min(work.bottom - height(size)).max(work.top),
        );
    }

    pub fn recover_window(_window: &Window) {}

    pub fn normal(window: &Window) -> bool {
        hwnd(window).map_or(true, |hwnd| unsafe {
            IsIconic(hwnd) == 0 && IsZoomed(hwnd) == 0
        })
    }

    pub fn window_position(window: &Window) -> Option<(i32, i32)> {
        let hwnd = hwnd(window).filter(|hwnd| normal_hwnd(*hwnd))?;
        bounds(hwnd).map(|rect| (rect.left, rect.top))
    }

    pub fn client_capacity(window: &Window) -> Option<(i32, i32)> {
        client_capacity_hwnd(hwnd(window)?)
    }

    pub fn dpi_scale(window: &Window) -> f64 {
        hwnd(window).map_or(1.0, |hwnd| unsafe {
            GetDpiForWindow(hwnd).max(96) as f64 / 96.0
        })
    }

    pub fn configure_dpi() {
        sdl3::hint::set("SDL_WINDOWS_DPI_AWARENESS", "permonitorv2");
    }

    pub fn configure_window_hints() {
        sdl3::hint::set("SDL_WINDOWS_ERASE_BACKGROUND_MODE", "never");
    }

    pub fn center_settings(window: &Window, owner: &Window) {
        let Some(window) = hwnd(window) else { return };
        let (Some(dialog), Some(parent)) = (bounds(window), hwnd(owner).and_then(bounds)) else {
            return;
        };
        let Some(work) = work_area(parent) else {
            return;
        };
        let x = parent.left + (width(parent) - width(dialog)) / 2;
        let y = parent.top + (height(parent) - height(dialog)) / 2;
        move_window(
            window,
            x.min(work.right - width(dialog)).max(work.left),
            y.min(work.bottom - height(dialog)).max(work.top),
        );
    }

    pub fn show_without_activation(window: &mut Window) {
        let name = "SDL_WINDOW_ACTIVATE_WHEN_SHOWN";
        let previous = sdl3::hint::get(name);
        sdl3::hint::set(name, "0");
        show_cloaked(window);
        if let Some(previous) = previous {
            sdl3::hint::set(name, &previous);
        } else {
            unsafe {
                sdl3_sys::hints::SDL_ResetHint(c"SDL_WINDOW_ACTIVATE_WHEN_SHOWN".as_ptr());
            }
        }
    }

    pub fn position_counter(main: &Window, counter: &Window, saved: Option<(i32, i32)>) {
        let (Some(main), Some(counter)) = (hwnd(main), hwnd(counter)) else {
            return;
        };
        if !normal_hwnd(main) {
            return;
        }
        if let Some(position) = saved {
            let Some(size) = bounds(counter) else { return };
            let desired = RECT {
                left: position.0,
                top: position.1,
                right: position.0.saturating_add(width(size)),
                bottom: position.1.saturating_add(height(size)),
            };
            let Some(work) = work_area(desired) else {
                return;
            };
            move_window(
                counter,
                position.0.min(work.right - width(size)).max(work.left),
                position.1.min(work.bottom - height(size)).max(work.top),
            );
            return;
        }
        let (Some(main_bounds), Some(counter_bounds)) = (bounds(main), bounds(counter)) else {
            return;
        };
        let Some(work) = work_area(main_bounds) else {
            return;
        };
        let counter_width = width(counter_bounds);
        let mut left = main_bounds.left - counter_width - 9;
        if left < work.left && main_bounds.right + 9 + counter_width <= work.right {
            left = main_bounds.right + 9;
        }
        let top = (main_bounds.top + 10)
            .min(work.bottom - height(counter_bounds))
            .max(work.top);
        move_window(counter, left.max(work.left), top);
    }

    pub fn message(window: &Window, title: &str, text: &str, warning: bool) -> bool {
        let Some(owner) = hwnd(window) else {
            return false;
        };
        let flags = if warning { MB_ICONWARNING } else { MB_OK };
        unsafe {
            MessageBoxW(owner, wide(text).as_ptr(), wide(title).as_ptr(), flags);
        }
        true
    }

    pub fn save_dialog(
        window: &Window,
        settings: &Settings,
        name: &str,
    ) -> Option<Result<Option<PathBuf>, String>> {
        hwnd(window).map(|owner| save_dialog_native(owner, settings, name))
    }

    fn save_dialog_native(
        owner: HWND,
        settings: &Settings,
        name: &str,
    ) -> Result<Option<PathBuf>, String> {
        let title = wide(settings.text(Text::SaveReplayTitle));
        let filter = wide(&format!(
            "{} (*.evf)\0*.evf\0",
            settings.text(Text::ReplayFiles)
        ));
        let mut filename = wide(&format!("{name}.evf"));
        filename.resize(32768, 0);
        let mut dialog = OPENFILENAMEW {
            lStructSize: size_of::<OPENFILENAMEW>() as u32,
            hwndOwner: owner,
            lpstrFilter: filter.as_ptr(),
            nFilterIndex: 1,
            lpstrFile: filename.as_mut_ptr(),
            nMaxFile: filename.len() as u32,
            lpstrTitle: title.as_ptr(),
            lpstrDefExt: windows_sys::w!("evf"),
            Flags: OFN_EXPLORER | OFN_NOCHANGEDIR | OFN_OVERWRITEPROMPT | OFN_PATHMUSTEXIST,
            ..Default::default()
        };
        if unsafe { GetSaveFileNameW(&mut dialog) } != 0 {
            let end = filename
                .iter()
                .position(|&unit| unit == 0)
                .unwrap_or(filename.len());
            return Ok(Some(OsString::from_wide(&filename[..end]).into()));
        }
        let code = unsafe { CommDlgExtendedError() };
        if code == 0 {
            Ok(None)
        } else {
            Err(format!("GetSaveFileNameW: 0x{code:04X}"))
        }
    }

    pub fn shortcut_allowed(mods: Mod) -> bool {
        !mods.intersects(
            Mod::LSHIFTMOD
                | Mod::RSHIFTMOD
                | Mod::LALTMOD
                | Mod::RALTMOD
                | Mod::LGUIMOD
                | Mod::RGUIMOD,
        )
    }

    pub fn confine_cursor(window: &mut Window, region: sdl3::rect::Rect) -> bool {
        let Some(handle) = hwnd(window) else {
            return false;
        };
        let mut origin = POINT { x: 0, y: 0 };
        unsafe {
            if GetForegroundWindow() != handle
                || IsIconic(handle) != 0
                || IsWindowVisible(handle) == 0
                || ClientToScreen(handle, &mut origin) == 0
            {
                return false;
            }
            let clip = RECT {
                left: origin.x + region.left(),
                top: origin.y + region.top(),
                right: origin.x + region.right(),
                bottom: origin.y + region.bottom(),
            };
            if ClipCursor(&clip) == 0 {
                return false;
            }
            SetWindowPos(
                handle,
                HWND_TOPMOST,
                0,
                0,
                0,
                0,
                SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE,
            );
        }
        true
    }

    pub fn release_cursor(window: &mut Window) {
        unsafe {
            ClipCursor(std::ptr::null());
            if let Some(handle) = hwnd(window) {
                SetWindowPos(
                    handle,
                    HWND_NOTOPMOST,
                    0,
                    0,
                    0,
                    0,
                    SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE,
                );
            }
        }
    }

    pub fn clock_ms() -> Option<u64> {
        Some(unsafe { windows_sys::Win32::System::SystemInformation::GetTickCount64() })
    }

    pub fn limit_identifier(value: &str) -> String {
        let mut units = 0;
        value
            .trim()
            .chars()
            .take_while(|ch| {
                units += ch.len_utf16();
                units <= 128
            })
            .collect()
    }

    pub fn text_units(value: &str) -> usize {
        value.encode_utf16().count()
    }

    pub fn filename_stem(name: &str) -> String {
        name.chars()
            .map(sanitize_char)
            .collect::<String>()
            .trim()
            .trim_end_matches('.')
            .into()
    }

    pub fn board_hook(
        window: &Window,
        reference: i32,
        settings: &Settings,
    ) -> Result<Option<WindowHook>, String> {
        match hwnd(window) {
            Some(hwnd) => WindowHook::board(hwnd, reference, settings).map(Some),
            None => Ok(None),
        }
    }

    pub fn refresh_rate(window: &Window) -> Option<f64> {
        let read_current_mode = || {
            let monitor = unsafe { MonitorFromWindow(hwnd(window)?, MONITOR_DEFAULTTONEAREST) };
            let mut info = MONITORINFOEXW::default();
            info.monitorInfo.cbSize = size_of::<MONITORINFOEXW>() as u32;
            if unsafe { GetMonitorInfoW(monitor, (&raw mut info).cast()) } == 0 {
                return None;
            }
            let mut mode = DEVMODEW::default();
            mode.dmSize = size_of::<DEVMODEW>() as u16;
            if unsafe {
                EnumDisplaySettingsW(info.szDevice.as_ptr(), ENUM_CURRENT_SETTINGS, &mut mode)
            } == 0
                || mode.dmDisplayFrequency <= 1
            {
                return None;
            }
            Some(f64::from(mode.dmDisplayFrequency))
        };
        read_current_mode().or_else(|| super::sdl_refresh_rate(window))
    }

    pub fn counter_hook(
        window: &Window,
        wake_type: u32,
        pixels: i32,
        rows: usize,
    ) -> Result<Option<WindowHook>, String> {
        match hwnd(window) {
            Some(hwnd) => WindowHook::counter(hwnd, wake_type, pixels, rows).map(Some),
            None => Ok(None),
        }
    }

    fn sanitize_char(c: char) -> char {
        if c.is_control() || "<>:\"/\\|?*".contains(c) {
            '_'
        } else {
            c
        }
    }

    fn hwnd(window: &Window) -> Option<HWND> {
        use sdl3_sys::{
            properties::SDL_GetPointerProperty,
            video::{SDL_GetWindowProperties, SDL_PROP_WINDOW_WIN32_HWND_POINTER},
        };
        let handle = unsafe {
            SDL_GetPointerProperty(
                SDL_GetWindowProperties(window.raw()),
                SDL_PROP_WINDOW_WIN32_HWND_POINTER,
                null_mut(),
            )
        };
        (!handle.is_null()).then_some(handle)
    }

    fn wide(text: &str) -> Vec<u16> {
        text.encode_utf16().chain([0]).collect()
    }

    fn bounds(hwnd: HWND) -> Option<RECT> {
        let mut rect = RECT::default();
        (unsafe { GetWindowRect(hwnd, &mut rect) } != 0).then_some(rect)
    }

    fn work_area(rect: RECT) -> Option<RECT> {
        let mut info = MONITORINFO {
            cbSize: size_of::<MONITORINFO>() as u32,
            ..Default::default()
        };
        let monitor = unsafe { MonitorFromRect(&rect, MONITOR_DEFAULTTONEAREST) };
        (unsafe { GetMonitorInfoW(monitor, &mut info) } != 0).then_some(info.rcWork)
    }

    fn width(rect: RECT) -> i32 {
        rect.right - rect.left
    }
    fn height(rect: RECT) -> i32 {
        rect.bottom - rect.top
    }

    fn normal_hwnd(hwnd: HWND) -> bool {
        unsafe { IsIconic(hwnd) == 0 && IsZoomed(hwnd) == 0 }
    }

    fn move_window(hwnd: HWND, x: i32, y: i32) {
        unsafe {
            SetWindowPos(
                hwnd,
                null_mut(),
                x,
                y,
                0,
                0,
                SWP_NOSIZE | SWP_NOZORDER | SWP_NOACTIVATE,
            );
        }
    }

    fn chrome_size(hwnd: HWND, outer: RECT) -> Option<(i32, i32)> {
        let mut client = RECT::default();
        (unsafe { GetClientRect(hwnd, &mut client) } != 0)
            .then_some((width(outer) - width(client), height(outer) - height(client)))
    }

    fn client_capacity_hwnd(hwnd: HWND) -> Option<(i32, i32)> {
        let outer = bounds(hwnd)?;
        let work = work_area(outer)?;
        let (extra_width, extra_height) = chrome_size(hwnd, outer)?;
        Some((width(work) - extra_width, height(work) - extra_height))
    }

    #[derive(Clone, Copy)]
    struct BoardSizing {
        reference: i32,
        level: usize,
        footer: bool,
    }

    enum HookState {
        Board(Cell<BoardSizing>),
        Counter(Cell<CounterSizing>, u32),
    }

    #[derive(Clone, Copy)]
    struct CounterSizing {
        moved: bool,
        pixels: i32,
        rows: usize,
    }

    pub struct WindowHook {
        window: HWND,
        state: Box<HookState>,
    }

    impl WindowHook {
        fn board(window: HWND, reference: i32, settings: &Settings) -> Result<Self, String> {
            let hook = Self::attach(
                window,
                HookState::Board(Cell::new(BoardSizing {
                    reference,
                    level: settings.level,
                    footer: settings.identity,
                })),
            )?;
            remove_window_styles(window, WS_MAXIMIZEBOX);
            crate::input_guard::install(window);
            Ok(hook)
        }

        fn counter(window: HWND, wake_type: u32, pixels: i32, rows: usize) -> Result<Self, String> {
            let hook = Self::attach(
                window,
                HookState::Counter(
                    Cell::new(CounterSizing {
                        moved: false,
                        pixels,
                        rows,
                    }),
                    wake_type,
                ),
            )?;
            unsafe {
                let style = GetWindowLongPtrW(window, GWL_STYLE);
                SetWindowLongPtrW(window, GWL_STYLE, style | WS_THICKFRAME as isize);
                SetWindowPos(
                    window,
                    null_mut(),
                    0,
                    0,
                    0,
                    0,
                    SWP_FRAMECHANGED | SWP_NOMOVE | SWP_NOSIZE | SWP_NOZORDER | SWP_NOACTIVATE,
                );
                extend_counter_frame(window);
                DwmSetWindowAttribute(
                    window,
                    DWMWA_WINDOW_CORNER_PREFERENCE as u32,
                    (&DWMWCP_ROUND as *const i32).cast(),
                    size_of::<i32>() as u32,
                );
            }
            Ok(hook)
        }

        fn attach(window: HWND, state: HookState) -> Result<Self, String> {
            let state = Box::new(state);
            if unsafe {
                SetWindowSubclass(
                    window,
                    Some(window_proc),
                    1,
                    (&*state as *const HookState) as usize,
                )
            } == 0
            {
                return Err(io::Error::last_os_error().to_string());
            }
            Ok(Self { window, state })
        }

        pub fn update_board(&self, settings: &Settings) {
            if let HookState::Board(state) = &*self.state {
                state.set(BoardSizing {
                    level: settings.level,
                    footer: settings.identity,
                    ..state.get()
                });
            }
        }

        pub fn update_counter(&self, pixels: i32) {
            if let HookState::Counter(state, _) = &*self.state {
                state.set(CounterSizing {
                    pixels,
                    ..state.get()
                });
            }
        }

        pub fn moved_position(&self) -> Option<(i32, i32)> {
            let moved = matches!(&*self.state, HookState::Counter(state, _) if state.get().moved);
            if let HookState::Counter(state, _) = &*self.state {
                if moved {
                    state.set(CounterSizing {
                        moved: false,
                        ..state.get()
                    });
                }
            }
            if !moved {
                return None;
            }
            bounds(self.window).map(|rect| (rect.left, rect.top))
        }
    }

    impl Drop for WindowHook {
        fn drop(&mut self) {
            unsafe {
                RemoveWindowSubclass(self.window, Some(window_proc), 1);
            }
        }
    }

    unsafe fn extend_counter_frame(window: HWND) {
        let margins = MARGINS {
            cxLeftWidth: 1,
            cxRightWidth: 1,
            cyTopHeight: 1,
            cyBottomHeight: 1,
        };
        DwmExtendFrameIntoClientArea(window, &margins);
    }

    unsafe extern "system" fn window_proc(
        hwnd: HWND,
        msg: u32,
        wparam: WPARAM,
        lparam: LPARAM,
        _: usize,
        data: usize,
    ) -> LRESULT {
        if msg == WM_INPUT {
            crate::input_guard::handle_raw_input(lparam);
        }
        match (&*(data as *const HookState), msg) {
            (HookState::Board(_) | HookState::Counter(..), WM_ERASEBKGND) => return 1,
            (HookState::Board(_), WM_STYLECHANGING)
                if wparam as i32 == GWL_STYLE && lparam != 0 =>
            {
                (*(lparam as *mut STYLESTRUCT)).styleNew &= !WS_MAXIMIZEBOX;
            }
            (HookState::Board(sizing), WM_SIZING) if lparam != 0 => {
                if constrain_drag(
                    hwnd,
                    &mut *(lparam as *mut RECT),
                    wparam as u32,
                    sizing.get(),
                ) {
                    return 1;
                }
            }
            (HookState::Counter(..), WM_NCCALCSIZE) => return 0,
            (HookState::Counter(..), WM_DWMCOMPOSITIONCHANGED) => extend_counter_frame(hwnd),
            (HookState::Counter(..), WM_SIZING) if lparam != 0 => {
                let rect = &mut *(lparam as *mut RECT);
                if let Some(work) = work_area(*rect) {
                    let edge = wparam as u32;
                    let HookState::Counter(state, _) = &*(data as *const HookState) else {
                        return 0;
                    };
                    let axes = (
                        !matches!(edge, WMSZ_TOP | WMSZ_BOTTOM),
                        !matches!(edge, WMSZ_LEFT | WMSZ_RIGHT),
                    );
                    let scale = CounterLayout::nearest(
                        state.get().pixels,
                        (width(*rect), height(*rect)),
                        (width(work), height(work)),
                        axes,
                        state.get().rows,
                    );
                    resize_rect(rect, edge, CounterLayout::new(scale).size(state.get().rows));
                    state.set(CounterSizing {
                        pixels: scale,
                        ..state.get()
                    });
                    return 1;
                }
            }
            (HookState::Counter(state, wake_type), WM_EXITSIZEMOVE) => {
                state.set(CounterSizing {
                    moved: true,
                    ..state.get()
                });
                super::wake_event(*wake_type, 0);
            }
            _ => {}
        }
        DefSubclassProc(hwnd, msg, wparam, lparam)
    }

    unsafe fn constrain_drag(hwnd: HWND, rect: &mut RECT, edge: u32, sizing: BoardSizing) -> bool {
        let (Some(chrome), Some(work)) = (
            bounds(hwnd).and_then(|outer| chrome_size(hwnd, outer)),
            work_area(*rect),
        ) else {
            return false;
        };
        let BoardSizing {
            reference,
            level,
            footer,
        } = sizing;
        let (rows, cols, _) = PRESETS[level];
        let weights = (
            if matches!(edge, WMSZ_TOP | WMSZ_BOTTOM) {
                0
            } else {
                cols
            },
            if matches!(edge, WMSZ_LEFT | WMSZ_RIGHT) {
                0
            } else {
                rows + 2
            },
        );
        let available = (width(work) - chrome.0, height(work) - chrome.1);
        let client = fit_drag(
            reference,
            level,
            footer,
            (width(*rect) - chrome.0, height(*rect) - chrome.1),
            available,
            weights,
        );
        resize_rect(rect, edge, (client.0 + chrome.0, client.1 + chrome.1));
        true
    }

    fn resize_rect(rect: &mut RECT, edge: u32, (width, height): (i32, i32)) {
        if matches!(edge, WMSZ_LEFT | WMSZ_TOPLEFT | WMSZ_BOTTOMLEFT) {
            rect.left = rect.right - width;
        } else {
            rect.right = rect.left + width;
        }
        if matches!(edge, WMSZ_TOP | WMSZ_TOPLEFT | WMSZ_TOPRIGHT) {
            rect.top = rect.bottom - height;
        } else {
            rect.bottom = rect.top + height;
        }
    }

    fn fit_drag(
        reference: i32,
        level: usize,
        footer: bool,
        proposed: (i32, i32),
        available: (i32, i32),
        weights: (i32, i32),
    ) -> (i32, i32) {
        let projection = |(width, height)| {
            i64::from(width) * i64::from(weights.0) + i64::from(height) * i64::from(weights.1)
        };
        let size = |tile| Layout::new(tile, reference).size(level, footer);
        let wanted = projection(proposed);
        let mut low = 5;
        let mut high = Layout::fit(reference, level, footer, available).tile;
        while low < high {
            let mid = (low + high) / 2;
            if 2 * wanted >= projection(size(mid)) + projection(size(mid + 1)) {
                low = mid + 1;
            } else {
                high = mid;
            }
        }
        size(low)
    }

    #[cfg(test)]
    mod tests {
        use super::*;

        #[test]
        fn filenames_keep_unicode_identifiers_on_windows() {
            assert_eq!(filename_stem(" A:*? /B. "), "A___ _B");
            let player = "扫".repeat(128);
            assert_eq!(filename_stem(&player), player);
        }

        #[test]
        fn windows_side_drags_resize_both_dimensions() {
            let size = Layout::new(31, 20).size(0, true);
            let available = Layout::new(50, 20).size(0, true);
            assert_eq!(
                fit_drag(20, 0, true, (size.0, 100), available, (8, 0)),
                size
            );
            assert_eq!(
                fit_drag(20, 0, true, (100, size.1), available, (0, 10)),
                size
            );
            assert_eq!(
                fit_drag(20, 0, true, (4000, 4000), available, (8, 10)),
                available
            );
        }
    }
}

#[cfg(not(windows))]
mod imp {
    use crate::config::Settings;
    use sdl3::keyboard::Mod;
    use sdl3::rect::Rect;
    use sdl3::video::{Window, WindowBuilder};
    use sdl3_sys::video::{SDL_GetWindowPosition, SDL_SetWindowPosition};
    use std::{
        io,
        path::{Path, PathBuf},
        process::Command,
    };

    pub fn font_paths() -> Vec<PathBuf> {
        const CANDIDATES: &[&str] = &[
            "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
            "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        ];
        CANDIDATES
            .iter()
            .map(PathBuf::from)
            .filter(|path| path.exists())
            .take(3)
            .collect()
    }

    pub fn data_root() -> Result<PathBuf, String> {
        std::env::current_exe()
            .map_err(|e| e.to_string())?
            .parent()
            .ok_or_else(|| "Cannot locate the program directory".to_string())
            .map(Path::to_path_buf)
    }

    pub fn prepare_root(root: &Path, settings: &Settings) -> Result<(), String> {
        if !root.join("gameSetting.ini").exists() {
            settings.save(root).map_err(|e| e.to_string())?;
        }
        std::fs::create_dir_all(root.join("replay")).map_err(|e| e.to_string())
    }

    pub fn fatal(_error: &str) {}

    pub fn process_dacl_intact() -> bool {
        true
    }

    pub fn process_dacl_state() -> Result<bool, String> {
        Ok(true)
    }

    pub fn scan_executable_memory() -> Option<String> {
        None
    }

    pub fn scan_inline_hooks() -> Option<String> {
        None
    }

    pub fn open_directory(path: &Path) -> io::Result<()> {
        Command::new("xdg-open").arg(path).spawn().map(|_| ())
    }

    pub fn place_main_window(
        builder: &mut WindowBuilder,
        position: Option<(i32, i32)>,
        wayland: bool,
    ) {
        if let Some((x, y)) = position.filter(|_| !wayland) {
            builder.position(x, y);
        } else {
            builder.position_centered();
        }
    }

    pub fn show_main(window: &mut Window) {
        window.show();
    }

    pub fn show_dialog(window: &mut Window) {
        window.show();
        window.raise();
    }

    pub fn disable_maximize_button(_window: &Window) {}

    pub fn uncloak(_window: &Window) {}

    pub fn stage_offscreen(_window: &mut Window) -> Option<(i32, i32)> {
        None
    }

    pub fn restore_position(_window: &mut Window, _position: (i32, i32)) {}

    pub fn set_capture_guard(_window: &Window, _enabled: bool) {}

    pub fn fit_to_screen(window: &Window, position: (i32, i32)) {
        if window.subsystem().current_video_driver() != "x11" || !normal(window) {
            return;
        }
        let Ok(displays) = window.subsystem().displays() else {
            return;
        };
        let areas = displays.iter().filter_map(|display| {
            display
                .get_usable_bounds()
                .or_else(|_| display.get_bounds())
                .ok()
        });
        let borders = window.border_size().unwrap_or_default();
        if let Some((x, y)) = fit_position(position, window.size(), borders, areas) {
            if window_position(window) != Some((x, y)) {
                unsafe {
                    SDL_SetWindowPosition(window.raw(), x, y);
                }
            }
        }
    }

    fn fit_position(
        (x, y): (i32, i32),
        (width, height): (u32, u32),
        (top, left, bottom, right): (u16, u16, u16, u16),
        areas: impl IntoIterator<Item = Rect>,
    ) -> Option<(i32, i32)> {
        areas
            .into_iter()
            .map(|area| {
                let min_x = area.left() + i32::from(left);
                let min_y = area.top() + i32::from(top);
                let max_x = area.right() - width as i32 - i32::from(right);
                let max_y = area.bottom() - height as i32 - i32::from(bottom);
                (
                    x.clamp(min_x, max_x.max(min_x)),
                    y.clamp(min_y, max_y.max(min_y)),
                )
            })
            .min_by_key(|&(fitted_x, fitted_y)| {
                u64::from(x.abs_diff(fitted_x)) + u64::from(y.abs_diff(fitted_y))
            })
    }

    pub fn recover_window(window: &Window) {
        if let Some(position) = window_position(window) {
            fit_to_screen(window, position);
        }
    }

    pub fn normal(window: &Window) -> bool {
        !window.is_minimized() && !window.is_maximized()
    }

    pub fn window_position(window: &Window) -> Option<(i32, i32)> {
        if window.subsystem().current_video_driver() != "x11" || !normal(window) {
            return None;
        }
        let (mut x, mut y) = (0, 0);
        unsafe { SDL_GetWindowPosition(window.raw(), &mut x, &mut y) }.then_some((x, y))
    }

    pub fn client_capacity(_window: &Window) -> Option<(i32, i32)> {
        None
    }

    pub fn dpi_scale(window: &Window) -> f64 {
        let scale = f64::from(window.display_scale());
        if scale.is_finite() && scale > 0.0 {
            scale
        } else {
            1.0
        }
    }

    pub fn configure_dpi() {}

    pub fn configure_window_hints() {}

    pub fn center_settings(window: &Window, owner: &Window) {
        if window.subsystem().current_video_driver() != "x11" {
            return;
        }
        let (x, y) = owner.position();
        let (owner_width, owner_height) = owner.size();
        let (width, height) = window.size();
        fit_to_screen(
            window,
            (
                x + (owner_width as i32 - width as i32) / 2,
                y + (owner_height as i32 - height as i32) / 2,
            ),
        );
    }

    pub fn show_without_activation(window: &mut Window) {
        window.show();
    }

    pub fn position_counter(main: &Window, counter: &Window, saved: Option<(i32, i32)>) {
        let Some((x, y)) = window_position(main) else {
            return;
        };
        let position = saved.unwrap_or_else(|| {
            let counter_width = counter.size().0 as i32;
            let left = x - counter_width - 9;
            let right = x + main.size().0 as i32 + 9;
            let area = main
                .get_display()
                .ok()
                .and_then(|display| display.get_usable_bounds().ok());
            let x = if area
                .is_some_and(|area| left < area.left() && right + counter_width <= area.right())
            {
                right
            } else {
                left
            };
            (x, y + 10)
        });
        fit_to_screen(counter, position);
    }

    pub fn message(_window: &Window, _title: &str, _text: &str, _warning: bool) -> bool {
        false
    }

    pub fn save_dialog(
        _window: &Window,
        _settings: &Settings,
        _name: &str,
    ) -> Option<Result<Option<PathBuf>, String>> {
        None
    }

    pub fn shortcut_allowed(_mods: Mod) -> bool {
        true
    }

    pub fn confine_cursor(window: &mut Window, region: sdl3::rect::Rect) -> bool {
        if window.set_mouse_rect(Some(region)).is_ok() && window.set_mouse_grab(true) {
            return true;
        }
        let _ = window.set_mouse_rect(None);
        false
    }

    pub fn release_cursor(window: &mut Window) {
        let _ = window.set_mouse_rect(None);
        window.set_mouse_grab(false);
    }

    pub fn clock_ms() -> Option<u64> {
        Some(unsafe { sdl3_sys::timer::SDL_GetTicks() })
    }

    pub fn limit_identifier(value: &str) -> String {
        value.trim().chars().take(128).collect()
    }

    pub fn text_units(value: &str) -> usize {
        value.chars().count()
    }

    pub fn filename_stem(name: &str) -> String {
        let mut bytes = 0;
        let clipped: String = name
            .chars()
            .map(sanitize_char)
            .take_while(|ch| {
                bytes += ch.len_utf8();
                bytes <= 170
            })
            .collect();
        clipped.trim().trim_end_matches('.').into()
    }

    pub fn board_hook(
        _window: &Window,
        _reference: i32,
        _settings: &Settings,
    ) -> Result<Option<WindowHook>, String> {
        Ok(None)
    }

    pub fn refresh_rate(window: &Window) -> Option<f64> {
        super::sdl_refresh_rate(window)
    }

    pub fn counter_hook(
        _window: &Window,
        _wake_type: u32,
        _pixels: i32,
        _rows: usize,
    ) -> Result<Option<WindowHook>, String> {
        Ok(None)
    }

    fn sanitize_char(c: char) -> char {
        if c.is_control() || "<>:\"/\\|?*".contains(c) {
            '_'
        } else {
            c
        }
    }

    #[allow(dead_code)]
    pub struct WindowHook;

    #[allow(dead_code)]
    impl WindowHook {
        pub fn update_board(&self, _settings: &Settings) {}
        pub fn update_counter(&self, _pixels: i32) {}
        pub fn moved_position(&self) -> Option<(i32, i32)> {
            None
        }
    }

    #[cfg(test)]
    mod tests {
        use super::*;

        #[test]
        fn filenames_keep_room_for_suffixes_on_linux() {
            assert_eq!(filename_stem(" A:*? /B. "), "A___ _B");
            let long = filename_stem(&"扫".repeat(128));
            assert_eq!(long.len(), 168);
        }

        #[test]
        fn x11_position_uses_remaining_work_area_after_display_removal() {
            let primary = Rect::new(0, 30, 1920, 1050);
            let secondary = Rect::new(-1920, 0, 1920, 1080);
            let size = (704, 922);
            let borders = (30, 5, 5, 5);

            assert_eq!(
                fit_position((-1600, 60), size, borders, [primary, secondary]),
                Some((-1600, 60))
            );
            assert_eq!(
                fit_position((-1600, 60), size, borders, [primary]),
                Some((5, 60))
            );
            assert_eq!(
                fit_position((2100, 500), size, borders, [primary]),
                Some((1211, 153))
            );
            assert_eq!(
                fit_position((900, 500), (2000, 1200), borders, [primary]),
                Some((5, 60))
            );
        }
    }
}
