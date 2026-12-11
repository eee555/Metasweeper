//! Startup-time environment checks that gate score eligibility.
//!
//! The program is a single statically linked executable: only itself and
//! modules living under the real Windows directory may stay loaded.

use std::path::{Path, PathBuf};

#[derive(Default)]
pub struct Report {
    pub unknown_modules: Vec<PathBuf>,
}

impl Report {
    pub fn is_clean(&self) -> bool {
        self.unknown_modules.is_empty()
    }

    pub fn summary(&self) -> String {
        if self.is_clean() {
            return String::new();
        }
        let mut text = String::from("External modules detected:");
        for module in &self.unknown_modules {
            text.push('\n');
            text.push_str(&module.display().to_string());
        }
        text
    }
}

pub fn audit() -> Report {
    imp::audit()
}

fn module_allowed(path: &Path, program: &Path, system_roots: &[PathBuf]) -> bool {
    let Some(path) = normalize(path) else {
        return false;
    };
    let Some(program) = normalize(program) else {
        return false;
    };
    path == program
        || system_roots
            .iter()
            .any(|root| normalize(root).is_some_and(|root| path.starts_with(&root)))
}

pub(crate) fn normalize(path: &Path) -> Option<PathBuf> {
    let text = path.to_string_lossy();
    let text = text.strip_prefix(r"\\?\").unwrap_or(&text);
    let text = if let Some(rest) = text.strip_prefix(r"UNC\") {
        format!(r"\\{rest}")
    } else {
        text.to_string()
    };
    Some(PathBuf::from(text.to_lowercase()))
}

#[cfg(windows)]
mod imp {
    use super::Report;
    use std::{
        ffi::OsString,
        os::windows::ffi::OsStringExt,
        path::{Path, PathBuf},
    };
    use windows_sys::Win32::{
        Foundation::HMODULE,
        System::{
            LibraryLoader::GetModuleFileNameW,
            ProcessStatus::{K32EnumProcessModules, K32GetModuleFileNameExW},
            SystemInformation::GetWindowsDirectoryW,
            Threading::GetCurrentProcess,
        },
    };

    const MAX_MODULES: u32 = 4096;
    const MAX_PATH_UNITS: usize = 32_768;
    const UNNAMED_MODULE: &str = "<unnamed module>";

    pub fn audit() -> Report {
        let mut report = Report::default();
        if let Err(error) = collect(&mut report) {
            sdl3::log::log_warn(
                sdl3::log::Category::Application,
                &format!("module audit failed: {error}"),
            );
        }
        report
    }

    fn collect(report: &mut Report) -> Result<(), String> {
        use windows_sys::core::BOOL;
        let process = unsafe { GetCurrentProcess() };
        let mut modules = vec![0 as HMODULE; MAX_MODULES as usize];
        let mut needed: u32 = 0;
        let capacity = (modules.len() * std::mem::size_of::<HMODULE>()) as u32;
        let enumerated: BOOL =
            unsafe { K32EnumProcessModules(process, modules.as_mut_ptr(), capacity, &mut needed) };
        if enumerated == 0 {
            return Err(std::io::Error::last_os_error().to_string());
        }
        let count = (needed as usize / std::mem::size_of::<HMODULE>()).min(modules.len());
        let program = own_path()?;
        let system_roots = system_roots()?;
        for &module in &modules[..count] {
            let path = match module_path(process, module) {
                Some(path) => path,
                // Fail closed: a module we cannot identify is not a system module.
                None => {
                    report.unknown_modules.push(PathBuf::from(UNNAMED_MODULE));
                    continue;
                }
            };
            if !super::module_allowed(&path, &program, &system_roots) {
                report.unknown_modules.push(path);
            }
        }
        report.unknown_modules.sort();
        report.unknown_modules.dedup();
        Ok(())
    }

    fn system_roots() -> Result<Vec<PathBuf>, String> {
        use windows_sys::core::BOOL;
        let mut buffer = vec![0u16; 1024];
        loop {
            let length = unsafe { GetWindowsDirectoryW(buffer.as_mut_ptr(), buffer.len() as u32) };
            if length == 0 {
                return Err(std::io::Error::last_os_error().to_string());
            }
            if (length as usize) < buffer.len() {
                let end = buffer[..length as usize]
                    .iter()
                    .position(|&unit| unit == 0)
                    .unwrap_or(length as usize);
                let windows = PathBuf::from(OsString::from_wide(&buffer[..end]));
                return Ok(["System32", "SysWOW64", "WinSxS"]
                    .iter()
                    .map(|name| windows.join(name))
                    .collect());
            }
            if buffer.len() >= MAX_PATH_UNITS {
                return Err("Windows directory path exceeds the buffer limit".into());
            }
            buffer.resize(buffer.len() * 2, 0);
        }
    }

    fn own_path() -> Result<PathBuf, String> {
        let mut buffer = vec![0u16; 1024];
        loop {
            let length = unsafe {
                GetModuleFileNameW(0 as HMODULE, buffer.as_mut_ptr(), buffer.len() as u32)
            };
            if length == 0 {
                return Err(std::io::Error::last_os_error().to_string());
            }
            if (length as usize) < buffer.len() {
                let end = buffer[..length as usize]
                    .iter()
                    .position(|&unit| unit == 0)
                    .unwrap_or(length as usize);
                return Ok(PathBuf::from(OsString::from_wide(&buffer[..end])));
            }
            if buffer.len() >= MAX_PATH_UNITS {
                return Err("own module path exceeds the buffer limit".into());
            }
            buffer.resize(buffer.len() * 2, 0);
        }
    }

    fn module_path(
        process: windows_sys::Win32::Foundation::HANDLE,
        module: HMODULE,
    ) -> Option<PathBuf> {
        let mut buffer = vec![0u16; 1024];
        loop {
            let length = unsafe {
                K32GetModuleFileNameExW(process, module, buffer.as_mut_ptr(), buffer.len() as u32)
            };
            if length == 0 {
                return None;
            }
            if (length as usize) < buffer.len() {
                let end = buffer[..length as usize]
                    .iter()
                    .position(|&unit| unit == 0)
                    .unwrap_or(length as usize);
                return Some(PathBuf::from(OsString::from_wide(&buffer[..end])));
            }
            if buffer.len() >= MAX_PATH_UNITS {
                return None;
            }
            buffer.resize(buffer.len() * 2, 0);
        }
    }
}

#[cfg(not(windows))]
mod imp {
    use super::Report;

    pub fn audit() -> Report {
        Report::default()
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn program() -> (PathBuf, PathBuf) {
        let dir = PathBuf::from(r"C:\Games\MetaSweeper");
        let exe = dir.join("MetaSweeper-Mini.exe");
        (exe, dir)
    }

    #[test]
    fn allows_only_the_program_and_modules_under_the_windows_directory() {
        let (program, _) = program();
        let roots = system_roots();
        assert!(module_allowed(&program, &program, &roots));
        assert!(module_allowed(
            Path::new(r"C:\Windows\System32\kernel32.dll"),
            &program,
            &roots
        ));
        assert!(module_allowed(
            Path::new(r"\\?\C:\WINDOWS\SYSTEM32\KERNEL32.DLL"),
            &program,
            &roots
        ));
    }

    #[test]
    fn rejects_every_module_outside_the_program_and_windows_directory() {
        let (program, dir) = program();
        let roots = system_roots();
        assert!(!module_allowed(
            Path::new(r"C:\Users\someone\AppData\Local\Temp\evil.dll"),
            &program,
            &roots
        ));
        // A sibling DLL next to the executable is external too.
        assert!(!module_allowed(&dir.join("SDL3.dll"), &program, &roots));
        assert!(!module_allowed(&dir.join("helper.dll"), &program, &roots));
        // Merely containing a "System32" path component is not enough.
        assert!(!module_allowed(
            Path::new(r"C:\Users\someone\System32\evil.dll"),
            &program,
            &roots
        ));
    }

    #[test]
    fn normalizes_verbatim_and_mixed_case_paths() {
        assert_eq!(
            normalize(Path::new(r"\\?\C:\Windows\System32\Kernel32.dll")).unwrap(),
            PathBuf::from(r"c:\windows\system32\kernel32.dll")
        );
    }

    #[cfg(windows)]
    #[test]
    fn the_test_process_itself_has_a_clean_module_list() {
        let report = audit();
        assert!(
            report.is_clean(),
            "unexpected modules in a plain test process: {}",
            report.summary()
        );
    }

    fn system_roots() -> Vec<PathBuf> {
        [
            r"C:\Windows\System32",
            r"C:\Windows\SysWOW64",
            r"C:\Windows\WinSxS",
        ]
        .iter()
        .map(PathBuf::from)
        .collect()
    }
}
