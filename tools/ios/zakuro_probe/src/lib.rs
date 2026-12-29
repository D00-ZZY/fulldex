//! Game-free boundary check for a future in-process FullDex 3DS runtime.
//! No dump, dynamic guest library, JIT, window, or audio device is used.
use recomp_abi::{Context, Entry, Linked, Library, Module, ABI};
use std::ffi::c_void;
use zakuro_core::{Config, System};

const SYNTHETIC_ADDRESS: u32 = 0x100000;
const SENTINEL: u32 = 0x4644_3353;

unsafe extern "C" fn synthetic_code(_context: *mut Context) -> u32 {
    // This hand-written function represents an AOT-linked guest entry;
    // it intentionally never accesses the guest context.
    SENTINEL
}

static ENTRIES: [Entry; 1] = [Entry { address: SYNTHETIC_ADDRESS, code: synthetic_code }];

/// Returns a sentinel only if the statically linked ABI lookup and core init succeed.
/// This is a foundation probe, not a playable emulator entry point.
#[no_mangle]
pub extern "C" fn fd_zakuro_probe() -> u32 {
    let result = std::panic::catch_unwind(|| {
        // An empty table still needs a non-null aligned address for Rust slices.
        let modules = std::ptr::NonNull::<Module>::dangling().as_ptr().cast::<c_void>();
        let linked = unsafe { Linked::new(0, ABI, ENTRIES.as_ptr().cast(), 1, modules, 0) };
        let lib = Library::linked(&linked).ok()?;
        if lib.lookup(SYNTHETIC_ADDRESS + 4).is_some() { return None; }
        let code = lib.lookup(SYNTHETIC_ADDRESS)?;
        if unsafe { code(std::ptr::null_mut()) } != SENTINEL { return None; }
        let config = Config { find_recompiled: false, recompiled: None, linked: Some(linked),
            hardware_renderer: false, texture_packs: false, ..Config::default() };
        let _system = System::new(config);
        Some(SENTINEL)
    });
    result.ok().flatten().unwrap_or(0)
}

#[cfg(test)]
mod tests {
    #[test]
    fn no_game_static_abi_and_core_init() {
        assert_eq!(super::fd_zakuro_probe(), super::SENTINEL);
    }
}
