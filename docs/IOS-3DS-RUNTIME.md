# FullDex iOS: Ultra Sun foundation

## Current direction (2026-12-28)

The upstream **v1.9.3 iOS IPA actually includes experimental 3DS support**, despite the main README still describing it as coming later. Verified directly from the official archive: its `3ds/VERSIONS.txt` says `MoltenVK v1.4.0, engine c91a522, interpreter only`, and it includes the Ultra Sun title profile and MoltenVK framework. The stock archive does not contain an Ultra Sun AOT game framework. Run `python3 tools/ios/verify_upstream_beta.py <ipa>` to distinguish this beta from our separate launcher-only probe. The upstream `v1.9.3` source has the existing **Put On My iPhone** builder, targeting an iOS ARM64 framework from the player's own dump with the 1.9.1 tools (Linux and Windows). The Linux kit and its compiler and linker were verified available and runnable; an actual game-specific build has not been tested. Keep generated guest code and dumps private. The upstream 2.0 development branch also has an iOS engine-linking path, but the specific `ios-engine-kit.tar.xz` and pocket-native engine revision are not publicly available at the checked URLs. Do not claim that the public Zakuro replacement is needed or superior: the alternate runtime experiment below is on hold. The current device report is a black screen on Ultra Sun launch; obtain `game.log` and the game's `3ds/<title id>/data/log.txt` if present, distinguish startup/title movie versus renderer versus AOT/guest execution, and confirm actual IPA version before modifying the engine.

Target: the existing `ios/3ds-runtime` branch, initially Ultra Sun (title
`00040000001B5000`). Keep the existing DS implementation and normal app bundle
unchanged. No commercial game files, generated guest code, saves or keys go in
this repository or public build artifacts.

## Ultra Sun black-screen diagnostic (1.9.3, iPhone 16 Pro)

The user supplied the launcher and engine logs. The launcher presents a Metal frame and opens a second SDL window; the engine loads the decrypted Ultra Sun title, enters `LangSelect`, initializes HLE audio, and continues rendering internal frames. Its OpenGL ES initialization reports missing `libEGL.dylib` and explicitly falls back to software. Later emulation speed drops to 53% with 83% GPU wait. The logs do not prove the missing library is the sole cause of a black display. Do not alter the ROM or saves.

The official IPA contains MoltenVK and the shipped binary exposes `Graphics API`, `Vulkan`, and `OpenGL ES` settings. First test Vulkan via the pause menu and restart. If menus cannot display, preserve the existing shared engine `settings.toml` and investigate setting the `graphics` key to `Vulkan` (case-sensitive enum identified in the released binary; confirm on actual config before changing). Compare engine logs after restart, specifically renderer initialization and whether the language screen appears. If Vulkan still produces a black display despite internal frames, isolate the SDL window/presentation path before adding ANGLE. The upstream `ci/angle-ios` branch has a successful ARM64 Metal ANGLE build workflow, but no downloadable retained artifact was found. No arbitrary dylibs should be injected or re-signed into the production app.

## Source availability and limits

- FullDex's launcher invokes separate `omega-nx` programs on desktop and
  Switch. This repository does not contain that customized runtime.
- The launcher refers to Zakuro. Public [Zakuro](https://github.com/fearkov/zakuro)
  (MIT) and [3dsrecomp](https://github.com/fearkov/3dsrecomp) (MIT) provide an
  independently available HLE and ahead-of-time recompilation path. Zakuro's
  compatibility list at the pinned revision reports Ultra Sun playable with
  recompiled code on supported platforms. This is not iOS compatibility, and
  the FullDex-specific widescreen/menu overlays are not established to be in
  these repositories.
- Zakuro's desktop frontend uses desktop window/audio libraries. Its core
  accepts statically linked game entry tables; use the core in-process, not
  a second executable or a desktop GUI on iOS.
- Zakuro's GPU crate enables a Cranelift shader JIT by default. The foundation
  probe disables that feature at the workspace dependency, uses a software
  renderer, and checks the iOS feature graph before compiling. It does not
  load a guest library or claim Metal/Vulkan presentation works.

## First gate: game-free ARM64 archive

On a Mac with Xcode, Rust 1.95+ and `aarch64-apple-ios` installed:

```
bash tools/ios/build_zakuro_probe.sh /path/to/new/scratch
```

The script prepares the pinned public runtime, runs a native host smoke test
using one hand-written synthetic AOT entry, builds a static iPhoneOS archive,
and checks its architecture and exported C ABI symbol. No game data is used.
The output archive is a build dependency, not an IPA or a playable game.

A passing gate establishes core compilation and synthetic linked-entry lookup,
not guest execution on iPhone. A failing gate must be fixed before starting
ROM-specific recompilation. Keep the game-free launcher-only IPA build
(`tools/ios/build_probe.sh`) separate and do not replace any stable app.

## Next gates

1. Link the archive into a separate test-only iOS app; invoke the C ABI
   `fd_zakuro_probe` on phone (or simulator where supported), record result.
2. Cross-compile 3dsrecomp-generated C from the user's own decrypted Ultra Sun
   dump on the Mac, statically link the code and keep generated output private.
   Verify the title ID and matching ABI before guest execution; preserve the
   original dump and saves. No compiler or dynamically loaded guest code on iOS.
3. Build an in-process lifecycle and screen/audio/input bridge. Start with
   software rendering and two-screen correctness; investigate Metal or
   MoltenVK only after boot. Verify title screen, first area, and save reload.
4. Restore game-specific single-screen layouts and controls, then test 30 FPS,
   60 FPS, memory, heat and Backbone. Do not promise parity with omega-nx until
   the FullDex-specific behavior is actually reproduced.
