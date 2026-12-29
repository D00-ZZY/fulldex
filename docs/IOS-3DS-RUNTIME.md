# FullDex iOS: Ultra Sun foundation

Target: the existing `ios/3ds-runtime` branch, initially Ultra Sun (title
`00040000001B5000`). Keep the existing DS implementation and normal app bundle
unchanged. No commercial game files, generated guest code, saves or keys go in
this repository or public build artifacts.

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
