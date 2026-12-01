//! Detects other processes that hold memory-access handles to this process.
//!
//! The primary path walks the system-wide handle table with
//! `NtQuerySystemInformation(SystemExtendedHandleInformation)`. It exposes the
//! kernel object pointer, so a handle can be attributed to this process without
//! opening the owning process. That matters because a same-user reader may be
//! more privileged than us and impossible to open for handle duplication.
//!
//! If the system table is unavailable or redacts kernel object pointers
//! (`object == 0`, e.g., on Windows 11 build 26200+), a slower fallback walks
//! same-user process handle tables with `NtQueryInformationProcess`.

#[derive(Clone, Copy)]
pub struct Reader {
    pub pid: u32,
    pub access: u32,
}

#[derive(Default)]
pub struct Report {
    pub readers: Vec<Reader>,
}

impl Report {
    pub fn is_clean(&self) -> bool {
        self.readers.is_empty()
    }

    pub fn summary(&self) -> String {
        if self.is_clean() {
            return String::new();
        }
        let mut text = String::from("External process handles:");
        for reader in &self.readers {
            text.push_str(&format!("\npid={} access={:#x}", reader.pid, reader.access));
        }
        text
    }
}

pub fn audit() -> Report {
    imp::audit()
}

#[cfg(windows)]
pub fn readers_for(
    target_pid: u32,
    target_handle: windows_sys::Win32::Foundation::HANDLE,
) -> Result<Vec<Reader>, String> {
    imp::readers_for(target_pid, target_handle)
}

#[cfg(windows)]
mod imp {
    use super::{Reader, Report};
    use std::{collections::HashMap, ffi::c_void, mem::size_of, ptr};
    use windows_sys::Win32::{
        Foundation::{CloseHandle, DuplicateHandle, DUPLICATE_SAME_ACCESS, HANDLE},
        System::{
            ProcessStatus::K32EnumProcesses,
            Threading::{
                GetCurrentProcess, GetCurrentProcessId, GetProcessId, OpenProcess,
                PROCESS_CREATE_THREAD, PROCESS_DUP_HANDLE, PROCESS_QUERY_INFORMATION,
                PROCESS_QUERY_LIMITED_INFORMATION, PROCESS_SUSPEND_RESUME, PROCESS_VM_OPERATION,
                PROCESS_VM_READ, PROCESS_VM_WRITE,
            },
        },
    };

    const SYSTEM_EXTENDED_HANDLE_INFORMATION: u32 = 64;
    const PROCESS_HANDLE_INFORMATION: u32 = 51;
    const STATUS_INFO_LENGTH_MISMATCH: i32 = 0xC000_0004_u32 as i32;
    const WATCH_ACCESS: u32 = PROCESS_VM_READ
        | PROCESS_VM_WRITE
        | PROCESS_VM_OPERATION
        | PROCESS_CREATE_THREAD
        | PROCESS_DUP_HANDLE
        | PROCESS_SUSPEND_RESUME;

    #[repr(C)]
    #[derive(Clone, Copy)]
    pub(super) struct SystemHandleEntry {
        pub(super) object: usize,
        pub(super) pid: usize,
        pub(super) handle: usize,
        pub(super) granted_access: u32,
        pub(super) _creator_backtrace: u16,
        pub(super) object_type_index: u16,
        pub(super) _handle_attributes: u32,
        pub(super) _reserved: u32,
    }

    #[repr(C)]
    #[derive(Clone, Copy)]
    struct ProcessHandleEntry {
        handle: usize,
        _handle_count: usize,
        _pointer_count: usize,
        granted_access: u32,
        object_type_index: u32,
        _handle_attributes: u32,
        _reserved: u32,
    }

    #[link(name = "ntdll")]
    unsafe extern "system" {
        fn NtQuerySystemInformation(
            class: u32,
            information: *mut c_void,
            length: u32,
            returned: *mut u32,
        ) -> i32;
        fn NtQueryInformationProcess(
            process: HANDLE,
            class: u32,
            information: *mut c_void,
            length: u32,
            returned: *mut u32,
        ) -> i32;
    }

    pub fn audit() -> Report {
        let mut report = Report::default();
        let readers = match system_audit() {
            Ok(readers) => Ok(readers),
            Err(system_error) => process_audit()
                .map_err(|process_error| format!("{system_error}; fallback: {process_error}")),
        };
        match readers {
            Ok(readers) => report.readers = readers,
            Err(error) => sdl3::log::log_warn(
                sdl3::log::Category::Application,
                &format!("handle audit failed: {error}"),
            ),
        }
        report
    }

    /// Audits another process using a handle we already own. The handle must
    /// come from this process, because the system table entry is looked up by
    /// our own PID plus the handle value. Falls back to `NtQueryInformationProcess`
    /// when the system table is unavailable or redacts kernel object pointers.
    pub fn readers_for(target_pid: u32, target_handle: HANDLE) -> Result<Vec<Reader>, String> {
        match system_audit_for(target_pid, target_handle) {
            Ok(readers) => Ok(readers),
            Err(system_error) => process_audit_for(target_pid)
                .map_err(|process_error| format!("{system_error}; fallback: {process_error}")),
        }
    }

    /// Finds every handle anywhere in the system that points at this process
    /// object and carries memory/thread access. Handles held by a more
    /// privileged process are still visible here.
    fn system_audit() -> Result<Vec<Reader>, String> {
        let own_pid = unsafe { GetCurrentProcessId() };
        let own_handle = unsafe { OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, 0, own_pid) };
        if own_handle.is_null() {
            return Err(format!(
                "OpenProcess(self) failed: {}",
                std::io::Error::last_os_error()
            ));
        }
        let readers = system_audit_for(own_pid, own_handle);
        unsafe {
            CloseHandle(own_handle);
        }
        readers
    }

    fn system_audit_for(target_pid: u32, target_handle: HANDLE) -> Result<Vec<Reader>, String> {
        let owner_pid = unsafe { GetCurrentProcessId() };
        let entries = system_handles()?;
        filter_system_handles(&entries, owner_pid, target_pid, target_handle as usize)
    }

    pub(super) fn filter_system_handles(
        entries: &[SystemHandleEntry],
        owner_pid: u32,
        target_pid: u32,
        target_handle: usize,
    ) -> Result<Vec<Reader>, String> {
        let target_entry = entries
            .iter()
            .find(|entry| entry.pid == owner_pid as usize && entry.handle == target_handle)
            .ok_or("could not resolve the target process object")?;
        if target_entry.object == 0 {
            return Err("kernel object pointers are redacted (object == 0)".into());
        }
        let object = target_entry.object;
        let process_type = target_entry.object_type_index;
        let mut readers: HashMap<u32, u32> = HashMap::new();
        for entry in entries {
            if entry.object == 0
                || entry.object != object
                || entry.object_type_index != process_type
                || entry.pid == target_pid as usize
                || entry.pid == 0
            {
                continue;
            }
            if entry.granted_access & WATCH_ACCESS == 0 {
                continue;
            }
            readers
                .entry(entry.pid as u32)
                .and_modify(|access| *access |= entry.granted_access)
                .or_insert(entry.granted_access);
        }
        Ok(sorted(readers))
    }

    fn system_handles() -> Result<Vec<SystemHandleEntry>, String> {
        let mut length = 256 * 1024u32;
        for _ in 0..6 {
            let mut buffer = vec![0u64; length.div_ceil(8) as usize];
            let mut returned = 0u32;
            let status = unsafe {
                NtQuerySystemInformation(
                    SYSTEM_EXTENDED_HANDLE_INFORMATION,
                    buffer.as_mut_ptr().cast(),
                    length,
                    &mut returned,
                )
            };
            if status >= 0 {
                let count =
                    unsafe { ptr::read_unaligned(buffer.as_ptr().cast::<usize>()) } as usize;
                let needed =
                    16usize.saturating_add(count.saturating_mul(size_of::<SystemHandleEntry>()));
                if needed > length as usize {
                    length = (needed as u32).saturating_add(64 * 1024);
                    continue;
                }
                let base = unsafe { buffer.as_ptr().cast::<u8>().add(16) };
                return Ok(unsafe {
                    std::slice::from_raw_parts(base.cast::<SystemHandleEntry>(), count).to_vec()
                });
            }
            if status != STATUS_INFO_LENGTH_MISMATCH {
                return Err(format!("NtQuerySystemInformation returned {status:#x}"));
            }
            length = length
                .saturating_mul(2)
                .max(returned.saturating_add(64 * 1024));
        }
        Err("system handle table kept growing".into())
    }

    fn sorted(readers: HashMap<u32, u32>) -> Vec<Reader> {
        let mut readers: Vec<Reader> = readers
            .into_iter()
            .map(|(pid, access)| Reader { pid, access })
            .collect();
        readers.sort_by_key(|reader| reader.pid);
        readers
    }

    pub(super) fn process_audit() -> Result<Vec<Reader>, String> {
        process_audit_for(unsafe { GetCurrentProcessId() })
    }

    fn process_audit_for(target_pid: u32) -> Result<Vec<Reader>, String> {
        let own_pid = unsafe { GetCurrentProcessId() };
        let process_type =
            own_process_type(own_pid).ok_or("could not resolve process object type index")?;
        let mut readers: HashMap<u32, u32> = HashMap::new();
        for pid in process_ids() {
            if pid == target_pid || pid == own_pid || pid <= 4 {
                continue;
            }
            let source =
                unsafe { OpenProcess(PROCESS_QUERY_INFORMATION | PROCESS_DUP_HANDLE, 0, pid) };
            if source.is_null() {
                continue;
            }
            if let Ok(entries) = handle_table(source) {
                for entry in entries {
                    if entry.object_type_index != process_type {
                        continue;
                    }
                    if entry.granted_access & WATCH_ACCESS == 0 {
                        continue;
                    }
                    let mut duplicate: HANDLE = ptr::null_mut();
                    let copied = unsafe {
                        DuplicateHandle(
                            source,
                            entry.handle as HANDLE,
                            GetCurrentProcess(),
                            &mut duplicate,
                            0,
                            0,
                            DUPLICATE_SAME_ACCESS,
                        )
                    };
                    if copied == 0 {
                        continue;
                    }
                    let target = unsafe { GetProcessId(duplicate) };
                    unsafe {
                        CloseHandle(duplicate);
                    }
                    if target == target_pid {
                        readers
                            .entry(pid)
                            .and_modify(|access| *access |= entry.granted_access)
                            .or_insert(entry.granted_access);
                    }
                }
            }
            unsafe {
                CloseHandle(source);
            }
        }
        Ok(sorted(readers))
    }

    fn own_process_type(pid: u32) -> Option<u32> {
        let handle = unsafe { OpenProcess(PROCESS_QUERY_INFORMATION, 0, pid) };
        if handle.is_null() {
            return None;
        }
        let value = handle as usize;
        let found = handle_table(handle).ok().and_then(|entries| {
            entries
                .into_iter()
                .find(|entry| entry.handle == value || (entry.handle as u32) == (value as u32))
                .map(|entry| entry.object_type_index)
        });
        unsafe {
            CloseHandle(handle);
        }
        found
    }

    fn handle_table(process: HANDLE) -> Result<Vec<ProcessHandleEntry>, String> {
        let mut length = 64u32 * 1024;
        for _ in 0..6 {
            let mut buffer = vec![0u64; length as usize / 8];
            let mut returned = 0u32;
            let status = unsafe {
                NtQueryInformationProcess(
                    process,
                    PROCESS_HANDLE_INFORMATION,
                    buffer.as_mut_ptr().cast(),
                    length,
                    &mut returned,
                )
            };
            if status >= 0 {
                let count = unsafe { ptr::read_unaligned(buffer.as_ptr().cast::<u32>()) } as usize;
                let needed =
                    16usize.saturating_add(count.saturating_mul(size_of::<ProcessHandleEntry>()));
                if needed > length as usize {
                    length = needed as u32;
                    continue;
                }
                let base = unsafe { buffer.as_ptr().cast::<u8>().add(16) };
                return Ok(unsafe {
                    std::slice::from_raw_parts(base.cast::<ProcessHandleEntry>(), count).to_vec()
                });
            }
            if status != STATUS_INFO_LENGTH_MISMATCH {
                return Err(format!("NtQueryInformationProcess returned {status:#x}"));
            }
            length = length.saturating_mul(2).max(returned);
        }
        Err("process handle table kept growing".into())
    }

    fn process_ids() -> Vec<u32> {
        let mut ids = vec![0u32; 4096];
        let mut needed = 0u32;
        let capacity = (ids.len() * size_of::<u32>()) as u32;
        if unsafe { K32EnumProcesses(ids.as_mut_ptr(), capacity, &mut needed) } == 0 {
            return Vec::new();
        }
        let count = (needed as usize / size_of::<u32>()).min(ids.len());
        ids.truncate(count);
        ids
    }

    #[cfg(test)]
    pub(super) fn parent_process_id() -> Option<u32> {
        let mut pbi = [0usize; 6];
        let mut returned = 0u32;
        let status = unsafe {
            NtQueryInformationProcess(
                GetCurrentProcess(),
                0,
                pbi.as_mut_ptr().cast(),
                size_of::<[usize; 6]>() as u32,
                &mut returned,
            )
        };
        if status < 0 || pbi[4] != unsafe { GetCurrentProcessId() } as usize {
            return None;
        }
        Some(pbi[5] as u32)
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

    #[cfg(windows)]
    fn make_system_entry(
        object: usize,
        pid: usize,
        handle: usize,
        granted_access: u32,
        object_type_index: u16,
    ) -> imp::SystemHandleEntry {
        imp::SystemHandleEntry {
            object,
            pid,
            handle,
            granted_access,
            _creator_backtrace: 0,
            object_type_index,
            _handle_attributes: 0,
            _reserved: 0,
        }
    }

    #[cfg(windows)]
    fn assert_detects_child_reader(scan: impl FnOnce() -> Vec<Reader>) {
        use std::{process::Command, thread, time::Duration};

        let pid = std::process::id();
        let script = format!(
            "import ctypes,time\n\
             k=ctypes.WinDLL('kernel32')\n\
             h=k.OpenProcess(0x10|0x400,False,{pid})\n\
             print('opened', bool(h), flush=True)\n\
             time.sleep(8)"
        );
        let mut child = Command::new("python")
            .arg("-c")
            .arg(script)
            .spawn()
            .expect("spawn python");
        thread::sleep(Duration::from_millis(900));
        let readers = scan();
        let found = readers.iter().any(|reader| reader.pid == child.id());
        let summary = readers
            .iter()
            .map(|r| format!("pid={} access={:#x}", r.pid, r.access))
            .collect::<Vec<_>>()
            .join(", ");
        let _ = child.kill();
        let _ = child.wait();
        assert!(
            found,
            "did not detect child pid {}: [{}]",
            child.id(),
            summary
        );
    }

    #[cfg(windows)]
    #[test]
    fn a_plain_test_process_has_no_foreign_memory_readers() {
        let parent_pid = imp::parent_process_id();
        let mut report = audit();
        report
            .readers
            .retain(|reader| Some(reader.pid) != parent_pid);
        assert!(
            report.is_clean(),
            "unexpected external readers: {}",
            report.summary()
        );
    }

    #[cfg(windows)]
    #[test]
    fn detects_a_child_holding_vm_read() {
        assert_detects_child_reader(|| audit().readers);
    }

    #[cfg(windows)]
    #[test]
    fn rejects_redacted_null_kernel_object_pointers() {
        let entries = [
            make_system_entry(0, 1000, 0x40, 0x1000, 7),
            make_system_entry(0, 2000, 0x80, 0x1F_FFFF, 5),
            make_system_entry(0, 3000, 0xC0, 0x87A, 7),
        ];
        let err = imp::filter_system_handles(&entries, 1000, 1000, 0x40)
            .err()
            .expect("redacted object == 0 entries must return Err to trigger fallback");
        assert!(err.contains("object == 0"), "unexpected error: {err}");
    }

    #[cfg(windows)]
    #[test]
    fn filters_system_handles_by_object_and_object_type_index() {
        const TARGET_OBJ: usize = 0xFFFF_8000_1234_5000;
        const OTHER_OBJ: usize = 0xFFFF_8000_9999_0000;
        const PROCESS_TYPE: u16 = 7;
        const TOKEN_TYPE: u16 = 5;

        let entries = [
            // Target handle owned by owner_pid=1000 pointing at target_pid=1000
            make_system_entry(TARGET_OBJ, 1000, 0x40, 0x1000, PROCESS_TYPE),
            // Self handle with full access must be excluded
            make_system_entry(TARGET_OBJ, 1000, 0x44, 0x1F_FFFF, PROCESS_TYPE),
            // Different object type (e.g., Token) with same object addr & 0x1FFFFF must be excluded
            make_system_entry(TARGET_OBJ, 2000, 0x80, 0x1F_FFFF, TOKEN_TYPE),
            // Different kernel object with same type must be excluded
            make_system_entry(OTHER_OBJ, 3000, 0x84, 0x1F_FFFF, PROCESS_TYPE),
            // Query-only access (PROCESS_QUERY_LIMITED_INFORMATION) must be excluded
            make_system_entry(TARGET_OBJ, 4000, 0x88, 0x1000, PROCESS_TYPE),
            // Actual foreign process handle with PROCESS_VM_READ must be reported
            make_system_entry(TARGET_OBJ, 5000, 0x8C, 0x0010, PROCESS_TYPE),
        ];

        let readers = imp::filter_system_handles(&entries, 1000, 1000, 0x40)
            .expect("filter_system_handles should succeed for non-null object");
        assert_eq!(readers.len(), 1);
        assert_eq!(readers[0].pid, 5000);
        assert_eq!(readers[0].access, 0x0010);
    }

    #[cfg(windows)]
    #[test]
    fn process_audit_fallback_detects_a_child_holding_vm_read() {
        assert_detects_child_reader(|| imp::process_audit().expect("process_audit should succeed"));
    }
}
