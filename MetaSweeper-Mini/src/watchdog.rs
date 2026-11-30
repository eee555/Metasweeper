//! Out-of-process integrity watchdog.
//!
//! The game launches the same executable with `--watchdog <pid> <nonce> <pipe>`.
//! The child only opens `QUERY_LIMITED | SYNCHRONIZE | READ_CONTROL` on the
//! game, never `VM_READ`, so it cannot read the board and the game's own handle
//! audit does not flag it. It checks the game's DACL every millisecond and the
//! system handle table every 250 ms, then reports `H` (heartbeat) or `A`
//! (alert) over a named pipe.
//!
//! If the watchdog dies, is suspended for too long, or reports an alert, the
//! game marks the round invalid. Suspending only the game's threads no longer
//! stops the checks.

pub use imp::*;

#[cfg(windows)]
mod imp {
    use std::{
        os::windows::process::CommandExt,
        path::PathBuf,
        process::{Command, Stdio},
        ptr::{null, null_mut},
        sync::{
            atomic::{AtomicBool, AtomicU64, Ordering},
            mpsc, Arc, OnceLock,
        },
        thread,
        time::{Duration, Instant, SystemTime, UNIX_EPOCH},
    };
    use windows_sys::Win32::{
        Foundation::{
            CloseHandle, GetLastError, ERROR_PIPE_CONNECTED, HANDLE, INVALID_HANDLE_VALUE,
            WAIT_FAILED, WAIT_OBJECT_0,
        },
        Storage::FileSystem::{
            CreateFileW, ReadFile, WriteFile, FILE_GENERIC_WRITE, OPEN_EXISTING,
            PIPE_ACCESS_INBOUND,
        },
        System::{
            Pipes::{
                ConnectNamedPipe, CreateNamedPipeW, DisconnectNamedPipe,
                GetNamedPipeClientProcessId, PIPE_READMODE_BYTE, PIPE_REJECT_REMOTE_CLIENTS,
                PIPE_TYPE_BYTE, PIPE_WAIT,
            },
            Threading::{
                OpenProcess, QueryFullProcessImageNameW, WaitForSingleObject,
                PROCESS_QUERY_LIMITED_INFORMATION, PROCESS_SYNCHRONIZE,
            },
        },
    };

    const READ_CONTROL: u32 = 0x0002_0000;
    const CREATE_NO_WINDOW: u32 = 0x0800_0000;
    const HELLO: u8 = b'R';
    const HEARTBEAT: u8 = b'H';
    const ALERT: u8 = b'A';
    const CONNECT_TIMEOUT: Duration = Duration::from_millis(3000);
    const HEARTBEAT_LIMIT_MS: u64 = 250;
    const CHECK_INTERVAL: Duration = Duration::from_millis(1);
    const HEARTBEAT_INTERVAL: Duration = Duration::from_millis(10);
    const HANDLE_SCAN_INTERVAL: Duration = Duration::from_millis(250);

    struct State {
        start: Instant,
        connected: AtomicBool,
        heartbeat_ms: AtomicU64,
        violated: AtomicBool,
        lost: AtomicBool,
    }

    impl State {
        fn new() -> Self {
            let start = Instant::now();
            Self {
                start,
                connected: AtomicBool::new(false),
                heartbeat_ms: AtomicU64::new(0),
                violated: AtomicBool::new(false),
                lost: AtomicBool::new(false),
            }
        }

        fn now_ms(&self) -> u64 {
            self.start.elapsed().as_millis() as u64
        }

        fn healthy(&self) -> bool {
            if !self.connected.load(Ordering::Acquire)
                || self.violated.load(Ordering::Relaxed)
                || self.lost.load(Ordering::Relaxed)
            {
                return false;
            }
            self.now_ms()
                .saturating_sub(self.heartbeat_ms.load(Ordering::Relaxed))
                <= HEARTBEAT_LIMIT_MS
        }
    }

    static STATE: OnceLock<Arc<State>> = OnceLock::new();

    pub fn is_watchdog_invocation() -> bool {
        std::env::args().nth(1).as_deref() == Some("--watchdog")
    }

    pub fn child_args() -> Result<(u32, u64, String), String> {
        let mut args = std::env::args();
        let _ = args.next();
        if args.next().as_deref() != Some("--watchdog") {
            return Err("not a watchdog invocation".into());
        }
        let pid = args
            .next()
            .ok_or("missing watchdog pid")?
            .parse::<u32>()
            .map_err(|_| "invalid watchdog pid".to_string())?;
        let nonce = u64::from_str_radix(args.next().ok_or("missing watchdog nonce")?.as_str(), 16)
            .map_err(|_| "invalid watchdog nonce".to_string())?;
        let pipe = args.next().ok_or("missing watchdog pipe")?;
        Ok((pid, nonce, pipe))
    }

    /// Starts the watchdog once. Failure is fatal: the caller must exit.
    pub fn start() -> Result<(), String> {
        if STATE.get().is_some() {
            return Ok(());
        }
        match spawn() {
            Ok(state) => {
                let _ = STATE.set(state);
                Ok(())
            }
            Err(error) => {
                sdl3::log::log_warn(
                    sdl3::log::Category::Application,
                    &format!("watchdog unavailable: {error}"),
                );
                Err(error)
            }
        }
    }

    pub fn healthy() -> bool {
        STATE.get().is_some_and(|state| state.healthy())
    }

    fn spawn() -> Result<Arc<State>, String> {
        let pid = std::process::id();
        let nonce = random_nonce();
        let pipe_name = format!(r"\\.\pipe\MetaSweeperMini-{pid}-{nonce:016x}");
        let wide: Vec<u16> = pipe_name.encode_utf16().chain(std::iter::once(0)).collect();
        let pipe = unsafe {
            CreateNamedPipeW(
                wide.as_ptr(),
                PIPE_ACCESS_INBOUND,
                PIPE_TYPE_BYTE | PIPE_READMODE_BYTE | PIPE_WAIT | PIPE_REJECT_REMOTE_CLIENTS,
                1,
                16 * 1024,
                16 * 1024,
                0,
                null(),
            )
        };
        if pipe == INVALID_HANDLE_VALUE {
            return Err(format!(
                "CreateNamedPipeW failed: {}",
                std::io::Error::last_os_error()
            ));
        }

        let exe = std::env::current_exe().map_err(|error| error.to_string())?;
        let child = Command::new(&exe)
            .arg("--watchdog")
            .arg(pid.to_string())
            .arg(format!("{nonce:016x}"))
            .arg(&pipe_name)
            .stdin(Stdio::null())
            .stdout(Stdio::null())
            .stderr(Stdio::null())
            .creation_flags(CREATE_NO_WINDOW)
            .spawn()
            .map_err(|error| format!("could not start watchdog: {error}"))?;
        let child_pid = child.id();
        drop(child);

        let state = Arc::new(State::new());
        let shared = Arc::clone(&state);
        let (ready_tx, ready_rx) = mpsc::channel();
        let pipe_value = pipe as usize;
        thread::spawn(move || {
            let pipe = pipe_value as HANDLE;
            serve(pipe, child_pid, nonce, exe, ready_tx, shared);
        });
        match ready_rx.recv_timeout(CONNECT_TIMEOUT) {
            Ok(Ok(())) => Ok(state),
            Ok(Err(error)) => Err(error),
            Err(_) => Err("watchdog did not connect in time".into()),
        }
    }

    fn serve(
        pipe: HANDLE,
        child_pid: u32,
        nonce: u64,
        exe: PathBuf,
        ready: mpsc::Sender<Result<(), String>>,
        state: Arc<State>,
    ) {
        let connected = unsafe { ConnectNamedPipe(pipe, null_mut()) } != 0
            || unsafe { GetLastError() } == ERROR_PIPE_CONNECTED;
        if !connected {
            let _ = ready.send(Err(format!(
                "ConnectNamedPipe failed: {}",
                std::io::Error::last_os_error()
            )));
            close_pipe(pipe);
            return;
        }
        if let Err(error) = verify_client(pipe, child_pid, &exe) {
            let _ = ready.send(Err(error));
            close_pipe(pipe);
            return;
        }
        let mut hello = [0u8; 9];
        if !read_exact(pipe, &mut hello)
            || hello[8] != HELLO
            || u64::from_le_bytes(hello[..8].try_into().unwrap_or([0; 8])) != nonce
        {
            let _ = ready.send(Err("watchdog handshake failed".into()));
            close_pipe(pipe);
            return;
        }
        state.connected.store(true, Ordering::Release);
        state.heartbeat_ms.store(state.now_ms(), Ordering::Relaxed);
        let _ = ready.send(Ok(()));

        let mut message = [0u8; 1];
        loop {
            if !read_exact(pipe, &mut message) {
                break;
            }
            match message[0] {
                HEARTBEAT => state.heartbeat_ms.store(state.now_ms(), Ordering::Relaxed),
                ALERT => state.violated.store(true, Ordering::Relaxed),
                _ => {}
            }
        }
        state.lost.store(true, Ordering::Relaxed);
        close_pipe(pipe);
    }

    fn verify_client(pipe: HANDLE, expected_pid: u32, exe: &PathBuf) -> Result<(), String> {
        let mut pid = 0u32;
        if unsafe { GetNamedPipeClientProcessId(pipe, &mut pid) } == 0 {
            return Err(format!(
                "GetNamedPipeClientProcessId failed: {}",
                std::io::Error::last_os_error()
            ));
        }
        if pid != expected_pid {
            return Err(format!(
                "watchdog pipe client is pid {pid}, expected {expected_pid}"
            ));
        }
        let actual = process_path(pid).ok_or("could not read watchdog image path")?;
        let expected = exe.to_string_lossy();
        if !same_path(&actual, &expected) {
            return Err(format!("watchdog image mismatch: {actual} != {expected}"));
        }
        Ok(())
    }

    fn process_path(pid: u32) -> Option<String> {
        let handle = unsafe { OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, 0, pid) };
        if handle.is_null() {
            return None;
        }
        let mut buffer = vec![0u16; 32_768];
        let mut size = buffer.len() as u32;
        let ok = unsafe { QueryFullProcessImageNameW(handle, 0, buffer.as_mut_ptr(), &mut size) };
        unsafe {
            CloseHandle(handle);
        }
        (ok != 0).then(|| String::from_utf16_lossy(&buffer[..size as usize]))
    }

    fn same_path(left: &str, right: &str) -> bool {
        left.strip_prefix(r"\\?")
            .unwrap_or(left)
            .eq_ignore_ascii_case(right.strip_prefix(r"\\?").unwrap_or(right))
    }

    fn random_nonce() -> u64 {
        use std::collections::hash_map::RandomState;
        use std::hash::{BuildHasher, Hasher};
        let mut hasher = RandomState::new().build_hasher();
        hasher.write_u32(std::process::id());
        hasher.write_u128(
            SystemTime::now()
                .duration_since(UNIX_EPOCH)
                .map(|duration| duration.as_nanos())
                .unwrap_or(0),
        );
        hasher.finish()
    }

    pub fn run_child(pid: u32, nonce: u64, pipe_name: &str) -> i32 {
        let wide: Vec<u16> = pipe_name.encode_utf16().chain(std::iter::once(0)).collect();
        let pipe = unsafe {
            CreateFileW(
                wide.as_ptr(),
                FILE_GENERIC_WRITE,
                0,
                null(),
                OPEN_EXISTING,
                0,
                null_mut(),
            )
        };
        if pipe == INVALID_HANDLE_VALUE {
            return 2;
        }
        let mut hello = [0u8; 9];
        hello[..8].copy_from_slice(&nonce.to_le_bytes());
        hello[8] = HELLO;
        if !write_all(pipe, &hello) {
            unsafe {
                CloseHandle(pipe);
            }
            return 2;
        }

        let game = unsafe {
            OpenProcess(
                PROCESS_QUERY_LIMITED_INFORMATION | PROCESS_SYNCHRONIZE | READ_CONTROL,
                0,
                pid,
            )
        };
        if game.is_null() {
            unsafe {
                CloseHandle(pipe);
            }
            return 3;
        }

        let mut last_beat = Instant::now() - HEARTBEAT_INTERVAL;
        let mut last_scan = Instant::now() - HANDLE_SCAN_INTERVAL;
        let mut dacl_bad = false;
        let mut readers_present = false;
        loop {
            match unsafe { WaitForSingleObject(game, 0) } {
                WAIT_OBJECT_0 => break,
                WAIT_FAILED => break,
                _ => {}
            }
            match crate::platform::process_dacl_state_for(game) {
                Ok(false) => {
                    if !dacl_bad {
                        let _ = write_all(pipe, &[ALERT, 1]);
                        dacl_bad = true;
                    }
                }
                Ok(true) => dacl_bad = false,
                Err(_) => {}
            }
            if last_scan.elapsed() >= HANDLE_SCAN_INTERVAL {
                let present = crate::handles::readers_for(pid, game)
                    .map(|readers| !readers.is_empty())
                    .unwrap_or(readers_present);
                if present && !readers_present {
                    let _ = write_all(pipe, &[ALERT, 2]);
                }
                readers_present = present;
                last_scan = Instant::now();
            }
            if last_beat.elapsed() >= HEARTBEAT_INTERVAL {
                if !write_all(pipe, &[HEARTBEAT]) {
                    break;
                }
                last_beat = Instant::now();
            }
            thread::sleep(CHECK_INTERVAL);
        }
        unsafe {
            CloseHandle(game);
            CloseHandle(pipe);
        }
        0
    }

    fn read_exact(pipe: HANDLE, buffer: &mut [u8]) -> bool {
        let mut offset = 0usize;
        while offset < buffer.len() {
            let mut read = 0u32;
            let ok = unsafe {
                ReadFile(
                    pipe,
                    buffer[offset..].as_mut_ptr(),
                    (buffer.len() - offset) as u32,
                    &mut read,
                    null_mut(),
                )
            };
            if ok == 0 || read == 0 {
                return false;
            }
            offset += read as usize;
        }
        true
    }

    fn write_all(pipe: HANDLE, buffer: &[u8]) -> bool {
        let mut offset = 0usize;
        while offset < buffer.len() {
            let mut written = 0u32;
            let ok = unsafe {
                WriteFile(
                    pipe,
                    buffer[offset..].as_ptr(),
                    (buffer.len() - offset) as u32,
                    &mut written,
                    null_mut(),
                )
            };
            if ok == 0 || written == 0 {
                return false;
            }
            offset += written as usize;
        }
        true
    }

    fn close_pipe(pipe: HANDLE) {
        unsafe {
            DisconnectNamedPipe(pipe);
            CloseHandle(pipe);
        }
    }
}

#[cfg(not(windows))]
mod imp {
    pub fn is_watchdog_invocation() -> bool {
        false
    }

    pub fn child_args() -> Result<(u32, u64, String), String> {
        Err("watchdog is only available on Windows".into())
    }

    pub fn run_child(_pid: u32, _nonce: u64, _pipe: &str) -> i32 {
        2
    }

    pub fn start() -> Result<(), String> {
        Ok(())
    }

    pub fn healthy() -> bool {
        true
    }
}
