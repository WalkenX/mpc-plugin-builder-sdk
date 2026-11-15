---
name: mpc-plugin-local
description: Build a plugin for the MPC desktop software (macOS / Windows, Intel / ARM) and install it on this computer with tools/mpc_local.py so the user can test it in MPC 3 without a standalone MPC. Use when the user wants to try, test, install, update or remove a plugin in the MPC software on their computer, or asks for desktop / Mac / Windows builds.
---

# Try a plugin in the MPC desktop software, on this computer

The MPC desktop software looks for the same `"<Manufacturer> - VST - <Name>"` folders as standalone MPCs, in its own `VST2 Plugins` folder. A plugin only appears there if its `plugin.json` has a library for the computer's platform, which `build.py --desktop` adds (keys `macOS-arm64`, `macOS-intel64`, `windows-intel64`, `windows-arm64`). Standalone MPCs ignore those keys, so one folder serves both.

## 1. Decide what to build (ask the user)

Offer the choice once per plugin, in plain words:

- **Standalone MPCs only** (default build, `python tools/build.py plugins/<Name>`): the plugin will not appear in the desktop software.
- **Standalone + desktop** (`python tools/build.py plugins/<Name> --desktop`): also builds all four desktop platforms, so the folder works on any Mac or Windows PC and can be shared that way. Takes a few extra seconds.
- Quicker while iterating: `--desktop --desktop-platforms this` (only this computer's platform), or a comma list such as `--desktop-platforms macOS-arm64,windows-intel64`.

Any computer can build every platform: Zig cross-compiles the Windows and macOS libraries from macOS, Windows or Linux. Only the library for the computer you are on can actually be *run* to test it. This needs the default `zig` toolchain; with `--toolchain gcc|docker` only this computer's platform is built. On Linux the MPC software does not exist, so `--desktop` is for building libraries to hand to other people.

## 1b. Code signing: ask, then let the tools do it

Ask once, plainly: **"Will you share this plugin with other Mac users, or only try it on your own computer?"**

- **Only on their own computer (the common case)**: nothing to set up. The build ad-hoc signs the macOS libraries and `install` repairs the signature if needed. The MPC software is built with library validation off (`disable-library-validation` in ACVS `build/Mac/MPC.entitlements`; read from source, not tested against a release build), so a valid ad-hoc signature loads. Windows needs no signing.
- **Sharing with Mac users**: run `python3 tools/signing.py` and read it to the user.
  - Exactly one Developer ID Application certificate: the build uses it automatically. Add `--notarize <profile>` if they have a notarytool keychain profile (`xcrun notarytool store-credentials <name>`; walk them through it if not, it needs their Apple ID and an app-specific password).
  - Several certificates: **ask which one to sign as** (never pick for them; auto deliberately falls back to ad-hoc) and pass `--mac-sign "<SHA-1 or name>"`.
  - None: explain that other Macs will block a downloaded plugin unless it is signed with a Developer ID (paid Apple Developer Program) and notarized; free alternative is the Terminal command in the zip's `INSTALL.txt`. Do not suggest ways to disable macOS security.
- Windows signing is optional (`--win-sign`, Windows only). Mention it only if they ask about SmartScreen / unknown publisher.

**Warn the user before any build that signs with a certificate** (`--mac-sign` with a certificate, or `auto` finding exactly one): macOS shows a dialog on their screen, *"codesign wants to sign using key … in your keychain"*, and the build waits until they answer. Tell them in advance, in your own words: "A macOS password prompt will appear: enter your Mac login password and click **Allow** (or **Always Allow** to stop it asking again). If you click Deny, signing fails." Run the build only after saying so, and expect it to take longer than usual (it also fetches a secure timestamp from Apple, so it needs the internet). `--notarize` additionally uploads the plugin to Apple and waits, usually a few minutes; say so too. Ad-hoc signing (the default for local use) shows no dialog. If the dialog is dismissed or denied the build reports "signing failed": ask them to run it again and click Allow.

Read the **"Desktop libraries and code signing"** summary at the end of every `--desktop` build to the user: it says how each library is signed and whether it will work on this computer. If it says the plugin will **not** work here (build failed, signature invalid, or this OS has no MPC software), tell them that and why in plain words; never claim a local install will work when the summary says otherwise. If they asked to build locally and it cannot be done (for example on Linux), say so before building.

## 2. Install locally

```
python3 tools/mpc_local.py install plugins/<Name>     # the project's build/ folder; also takes a built folder or a zip
python3 tools/mpc_local.py list
python3 tools/mpc_local.py remove "<name>" --yes
python3 tools/mpc_local.py where                       # the folder, and whether the MPC software is running
```

Plugins go into `<Documents>/MPC 3/VST2 Plugins` (easy for the user to find; `where` prints it). The MPC software also still scans its older Application Support (macOS) / ProgramData (Windows) folders; `list` and `remove` look there too, and `install` warns if an older copy of the same plugin would make it appear twice. `--folder DIR` overrides it. The tool only writes inside it, replaces an existing copy safely, and refuses with an explanation when the plugin has no desktop library for this computer (then rebuild with `--desktop`). Put options after the command.

## 3. Tell the user how to see it (always, after every install or update)

The tool prints this; repeat it to the user in your own words:

- **MPC software running** → in it choose **Tools > Rescan 'External' Plugins**; the plugin is then under External Plugins in the plugin browser. (For a track that already uses an updated plugin, remove and re-add the plugin.)
- **Not running** → nothing to do; it appears in the plugin list the next time they start MPC 3.

The tool guesses whether MPC is running from the process list; if it says "unknown" or you know better, pass `--running` / `--not-running`. Never quit or restart the user's MPC software yourself. On Windows a loaded plugin cannot be replaced: if the install fails with a permission error, ask the user to close the project or quit MPC 3 and retry.

## Caveats to mention

- The desktop build shows the plugin's `Plugin Skins` like a standalone does (the software reads them from the plugin folder), but this path has been checked with the SDK's tools and the desktop software's source, not on every OS; if a plugin does not appear, run `python3 tools/mpc_local.py list` (it says "NO library for this computer" when the platform entry is missing) and check `python3 tools/validate.py plugins/<Name>`.
- `install` clears the "downloaded" flag (they chose to install it) and repairs a missing macOS signature with an ad-hoc one. If it reports an error it could not fix, relay it.
- Desktop builds are for development and listening on a computer. They are not a substitute for `mpc-plugin-test` or for a test on the real MPC.
