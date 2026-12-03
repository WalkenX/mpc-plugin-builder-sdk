# Presets

A plugin can offer sounds to its player in two different ways. Use the first for a handful of starting points, and the second when you want a proper, organised library.

| | Built-in programs | MPC preset files (`.xpl`) |
|---|---|---|
| What they are | Lists of values in your C++ (`addProgram`) | One small file per sound in the plugin folder's `Presets/` folder |
| Reach the player through | The VST2 program list, so every host shows them | The MPC's own preset browsing: bank, group, folder, name |
| Can be grouped in folders | No (a flat list) | Yes |
| Where they are tied to | The plugin itself, always correct | The plugin folder: they travel with it. Opening one as a file from the MPC's file browser also needs the library's path (see [Where the library path matters](#where-the-library-path-matters)) |
| Made with | `addProgram(...)` in the code | `tools/presets.py` from `presets/presets.json` |

**Choose one; do not ship both.** A plugin that provides MPC preset files must not also contain built-in programs, or the player sees two overlapping sets of presets. Plugins with preset files should call `addProgram` zero times (the first preset in `presets.json` is the plugin's default sound, see below). If a plugin already has programs and you want a library, move them into `presets.json` (`presets.py init --from-programs`) and delete the `addProgram` calls.

---

## 1. Built-in programs

Declare them in the constructor, after the `addParam(...)` calls:

```cpp
addProgram("Init",      { 0.5f, 1000.0f, 0.2f, 0 });
addProgram("Deep Bass", { 0.9f,  220.0f, 0.6f, 1 });
```

The values are plain values (Hz, dB, 0/1 for switches, the number of a choice) in parameter order. The MPC lists them in the plugin's preset selector and remembers the chosen program number in the project. Changing the parameters later means updating these lists by hand; the framework ignores extra values and leaves missing ones alone. That is the main reason to prefer preset files for a large library: they are written by parameter *id*, checked against the plugin, and rebuilt for you.

---

## 2. MPC preset files

### What the MPC does with them

The MPC looks for a plugin's **factory presets** in `Presets/` inside the plugin's own folder (`"<Manufacturer> - VST - <Name>/Presets/"`), the same way it finds `Plugin Skins/`. Every `.xpl` file there is one preset. Presets a player saves themselves from the MPC go in their own `Plugin Presets` folder and are the *User* bank; yours are the *Factory* bank.

> **What has been verified.** This is read from the MPC software's source code (the desktop software's sounds browser lists a plugin's `Presets/` by folder, and the preset browser builds a bank > group > folder tree). It has not been run on every product: if you try it on a standalone MPC, please tell us what you see.

### Numbers, groups and folders

A preset file's name carries its order and where it sits in the tree. The MPC reads the name (without `.xpl`) by splitting it at every hyphen `-`, like this:

| File name | Number | Group | Folder | Name shown |
|---|---|---|---|---|
| `007-Deep Bass.xpl` | 7 | | | Deep Bass |
| `007-Bass-Deep Bass.xpl` | 7 | | **Bass** | Deep Bass |
| `007-Factory-Bass-Deep Bass.xpl` | 7 | **Factory** | **Bass** | Deep Bass |
| `Deep Bass.xpl` | none | | | Deep Bass (listed by name only) |

The rules, exactly (they come from the MPC's `ParsePresetFileName`):

1. **The first item must be all digits.** If it is not, the file is treated as a plain, user-style preset: the whole file name is the name and any group or folder is ignored. So *groups and folders only work on numbered files.*
2. The **last** item is the preset's name. Working back from it: the item before is the **folder**, and the one before that is the **group**. With only a number and a name there is no folder. A leading item beyond those is ignored.
3. **A group needs a folder.** `007-Factory-Deep Bass.xpl` is read as *folder* "Factory", not as a group. (The SDK will not let you write a group without a folder.)
4. **Hyphens split.** A name such as `Hi-Hat` is cut in two. The SDK replaces a `-` in any name with a space ("Hi Hat") and tells you.
5. **The number sets the order.** The MPC sorts the files by their whole name, *as text*, ignoring case, and a preset's position in that sorted list is its index. With numbers of different widths `10` would sort before `2`, so every number needs the same width. The SDK writes at least three digits (`001`) and widens them if you have more than 999.
6. **Gaps are fine.** Only the order matters, not that the numbers are consecutive. A common convention, which the MPC's own factory plugins follow, is to number the first preset `000` (`000-Init`) and to keep each folder's presets together.

**The first preset (position 0 in the list) is the plugin's default sound.** It is what a player gets when they first load the plugin, so make it count. By custom it is a "basic" patch that shows the plugin's main timbre: sometimes a plain init patch, but more often a good, simple demo sound that illustrates what the plugin does well (a clean, characterful note for a synth; a clearly audible but tasteful setting for an effect). Name it for what it is (`Basic Saw`, `Init`, `Core Tone`), put it first in `presets.json` and give it number `0`. Avoid starting with an extreme or silent sound.
7. Names are limited by file names: none of `/ \ : * ? " < > |`, no trailing dot, and the SDK caps a name at 60 characters.

**Bank, group and folder.** *Bank* is not in the file name: it is "Factory" for files in the plugin's `Presets/` folder and "User" for a player's own. *Group* and *folder* come from the name as above. The desktop software's sounds browser shows folders (one level); the preset browser shows the full bank > group > folder > name tree. Use a folder for the kind of sound (`Bass`, `Pads`, `Leads`) and, if you have a lot, a group above it for the collection (`Factory`, `Expansion 1`).

Real example from a shipped MPC plugin: `126-Plucks-Bounce Cloud.xpl`, `050-Leads-Synchy.xpl`, `031-Bass-Super Sub.xpl` (number, folder, name; numbers run across the whole bank, so the folders' presets are interleaved by number order, each file in its own folder in the tree).

---

## 3. Making preset files with the SDK

You never write `.xpl` files by hand. You describe the sounds in `plugins/<Name>/presets/presets.json` and the tools make the files, from the running plugin, so they are always valid for it.

```
python tools/presets.py init  plugins/<Name>                  # create presets/presets.json (--from-programs starts from your addProgram lists)
   ... edit presets/presets.json ...
python tools/build.py plugins/<Name>                          # makes <output folder>/Presets/*.xpl, along with everything else
python tools/presets.py list  plugins/<Name>                  # numbers, groups, folders and file names
python tools/presets.py check plugins/<Name>                  # is everything consistent with the plugin as it is now?
python tools/presets.py import plugins/<Name> "Saved on MPC.xpl"   # bring in a preset a player (or you) saved on the MPC
```

Everything needs a native build first (`python tools/build.py plugins/<Name> --target native`, which a normal build does).

### presets.json

```json
{
  "presets": [
    { "name": "Init", "number": 0 },

    { "folder": "Bass", "name": "Fat Bass",
      "values": { "osc1wave": "Saw", "osc2wave": "Square", "osc2det": 12, "cutoff": 900, "reso": 35, "fmode": "LP" } },

    { "folder": "Bass", "name": "Sub Thump", "base": "Fat Bass",
      "values": { "osc1wave": "Sine", "osc2lvl": 0, "cutoff": 420 } },

    { "group": "Factory", "folder": "Plucks", "name": "Bright Pluck", "base": "program:Pluck",
      "values": { "cutoff": 9000, "lfosync": true } }
  ]
}
```

| Key | Meaning |
|---|---|
| `name` | Required. What the player sees. |
| `folder`, `group` | Where it sits in the tree (see the rules above; a group needs a folder). Presets with the same folder are shown together. |
| `number` | Optional. Sets the order. Left out, it is the previous number plus one (the first is 1). Must increase down the file. `0` for the first preset is the usual choice. |
| `values` | Optional. The parameters this preset sets, keyed by **parameter id** (the first argument of `floatParam("cutoff", ...)`), not by the name shown on screen. Anything you leave out keeps the value it starts from (see `base`). |
| `base` | Optional. Start from another preset **earlier in the file** (`"Fat Bass"`) or from one of the plugin's built-in programs (`"program:Pluck"`) instead of the parameter defaults. |

**Values** are plain, in the parameter's own units: Hz for a frequency, dB for a gain, `true`/`false` for a switch, and for a choice the **label** (`"Saw"`) or its number. Prefer labels: they survive a reordered list. The tools check each value against the plugin and say exactly what is wrong (unknown id with a "did you mean", a number outside the range, a choice that does not exist). The order of the file is the order of the presets.

### What gets made

`build.py` makes `<output folder>/Presets/NNN-Group-Folder-Name.xpl`, one per entry. Each is the MPC's own preset format (documented in [the file format](#4-the-file-format) below). To make them, the tool runs the compiled plugin in the host simulator, sets each preset's values, takes the plugin's real state and wraps it the way the MPC does; then it loads that state back into the plugin and checks the values came back, so a preset that does not stick is an error at build time, not a silent surprise on the MPC. Extra plugin state that is not a parameter (a plugin that overrides `saveExtraState`) is the plugin's starting state in every preset; presets carry parameter values.

### Presets from the MPC

A player can tweak a sound on the MPC and save it as a preset. `presets.py import` reads those files back (both of the MPC's encodings) and adds them to `presets.json`, by parameter id, with choices as labels, so they are rebuilt with everything else and keep working if the plugin changes. Group and folder are read from the file name. They are added at the end; set `number` and move them where you want. Files for a different plugin (a different id) are refused.

---

## Where the library path matters

Each preset's `<PLUGIN>` element records the plugin's library path in `file`. The build leaves the marker `@LIBRARY@` there, because the real path differs on a 32-bit and a 64-bit MPC, on every drive and on every computer, and is not known when you build. Whether the path matters depends on how the preset is opened:

- **From the plugin's preset browser (the normal way): the path does not matter.** The MPC lists the files in the plugin's `Presets/` folder and loads the one you pick by its position in the list (`VST2PluginWithExtendedPresets::setCurrentProgram`), without looking at `file`. Presets work wherever the folder is copied: by an installer, by hand, from a USB stick or from a zip.
- **As a file, from the MPC's file browser: the path matters.** Opening an `.xpl` directly makes a plugin track from the library named in `file`. It then checks that the preset is for that plugin by comparing the unique id and the `file` path (JUCE's `PluginDescription::isDuplicateOf`, in `PluginPresetFile::LoadToPluginProgram` and `LoadWithCommand`). A preset still holding the marker, or naming a path that no longer exists, does not load this way.

The path is the full path of the library as the MPC found it, for example:

```
/media/MY-DRIVE/VST2 Plugins/Acme - VST - Wobble/VST/wobble-arm64.so                       a 64-bit standalone MPC
/Users/me/Documents/MPC 3/VST2 Plugins/Acme - VST - Wobble/VST/macOS-arm64/Wobble.vst      the desktop software on a Mac
C:\Users\me\Documents\MPC 3\VST2 Plugins\Acme - VST - Wobble\VST\windows-intel64\wobble.dll  the desktop software on Windows
```

So:

- **The SDK's installers fill in the real path as they install**: `tools/mpc_local.py install` (this computer) and `tools/mpc_remote.py add` / `update` (a standalone MPC over the network; it uses the drive's mount point and the MPC's processor to get the path right). Then the presets open both ways.
- **`package.py` includes `Presets/` in a shared zip** (leave them out with `--no-presets`). They work from the plugin's preset browser after a hand copy. To make them open from the file browser too, retarget them at the final location (below).
- **If the path changes later**, for example the drive is renamed or the plugin folder is moved, the plugin's preset browser still works; retarget or reinstall to open them as files again.

```
python tools/presets.py retarget "<plugin folder>" --library "<the library's full path as the MPC will see it>"
python tools/presets.py retarget "<plugin folder>" --root "/media/MY-DRIVE/VST2 Plugins" --platform file64
python tools/presets.py retarget "<plugin folder>" --this-computer                        # the MPC software on this computer
```

> **For the MPC software's developers.** If presets opened as files were matched on plugin identity (`uid`, manufacturer and name) rather than on the library path, the path would not matter anywhere. The comparison is in `PluginPresetFile::LoadToPluginProgram`, `LoadWithoutCommand` and `LoadWithCommand`.

---

## If you change the plugin

Preset files are made from the plugin as it is *now*, and each one is stamped with a fingerprint of the plugin it was made for: its id, name, manufacturer, version, category, channel counts and every parameter's id, kind, range, default and choices, in order. `build.py` remakes them every time, so a normal build is never stale. `presets.py check` tells you when files in an output folder, or in an installed plugin, were made for an older plugin ("STALE") and rejects a file for a different plugin. What each change means:

| You change | What happens | What to do |
|---|---|---|
| Plugin **name**, **manufacturer** | The folder name, the library's path and the preset file's plugin description all change. Presets *you built* are remade correctly. Presets players saved on the MPC for the old name are for the old plugin and will not load. | Rebuild and reinstall. Avoid renaming a released plugin. |
| **`uid`** | The plugin is a different plugin to the MPC: every project and user preset for it is lost. | Never change it once released. (`build.py` refuses to make presets if `plugin.json` and the code disagree about the id.) |
| **Version** | Presets built earlier say the old version. | Rebuild (automatic). |
| A parameter's **id** renamed or removed | `presets.json` refers to an id the plugin no longer has. | `build` fails and names the preset and the id (with a "did you mean"). Fix the key. |
| A parameter's **range** | A preset's value may now be out of range; the fingerprint changes. | `build` fails for any value now out of range; otherwise it just remakes the files. |
| A **choice** list (reordered, renamed, removed) | Values written as labels are looked up again; a label that no longer exists is an error. Values written as numbers now mean a different choice. | Use labels in `presets.json`; fix the ones `build` reports. |
| A parameter is **added** | Existing presets leave it at its default. | Rebuild (automatic); set it in the presets that should differ. |
| The plugin's **file names** (`file32`, `file64`, the desktop libraries) | The library's path changes, so installed presets point at a library that is gone. | Reinstall (the installers retarget). By hand, run `retarget`. |

The built-in programs (`addProgram`) are *not* checked like this: after any parameter change, update them by hand.

Run `python tools/presets.py check plugins/<Name>` after changes, or `python tools/presets.py check "<plugin folder>" --project plugins/<Name>` on an installed or built folder. `tools/validate.py` runs a lighter version on every build.

---

## 4. The file format

You do not need this to use the tools; it is here so you can read a preset the MPC saved, or write your own tools.

```xml
<?xml version="1.0" encoding="UTF-8"?>

<pluginstate>
  <version file="1" date="2026-11-15-17-46"/>
  <PLUGIN name="Wobble" format="VST" category="Synth" manufacturer="Acme" version="1.0.0"
          file="/media/MY-DRIVE/VST2 Plugins/Acme - VST - Wobble/VST/wobble-arm64.so"
          uid="41635762" isInstrument="1" fileTime="0" infoUpdateTime="0" numInputs="0" numOutputs="2" isShell="0"
          sdkPresets="1" sdkFingerprint="53fe814e57a9bd2b"/>
  <preset>Deep Bass</preset>
  <state64>BASE64 ...</state64>
</pluginstate>
```

- **`<PLUGIN>`** is the plugin's description exactly as the MPC (JUCE) writes it. `format` is `VST`. **`uid` is the plugin id in lower-case hexadecimal**, not decimal: `AcWb` is `0x41635762`, written `41635762`. **`file` is the library's full path** (see above). The MPC compares only `file` and `uid` when loading, and uses the other attributes to list the plugin. `sdkPresets` and `sdkFingerprint` are the SDK's own stamp (the MPC ignores extra attributes).
- **`<preset>`** is the name. (The MPC shows the name from the *file name*; this element is informational.)
- **`<state64>`** is the plugin's saved state, base 64. A preset the MPC itself saves may use `<state>` instead, in JUCE's own base 64 (`<size>.<six bits at a time, low bits first>`); the MPC reads both, and `presets.py import` reads both. The SDK writes `<state64>`.

**The state** is what JUCE's VST host stores for a plugin that uses chunks: a VST *bank* file of kind `FBCh`, big-endian:

| Bytes | Field |
|---|---|
| 0-3 | `CcnK` |
| 4-7 | size of everything after these 8 bytes |
| 8-11 | `FBCh` (an opaque-chunk bank) |
| 12-15 | bank version, `1` |
| 16-19 | the plugin's VST2 unique id (the same number as `uid`) |
| 20-23 | the plugin's VST2 version number (`PluginInfo::version`, e.g. `1000`) |
| 24-27 | number of programs |
| 28-155 | unused (zero) |
| 156-159 | size of the chunk that follows |
| 160- | the chunk: `effGetChunk(0)` of the plugin |

and **the chunk** is the SDK framework's own state (`MPCP`, little-endian): version `2`, the number of parameters, then for each parameter its id (length byte, text), its plain value and its normalised value (32-bit floats), then the plugin's extra state. Because each value is stored under its parameter **id**, a preset keeps working when parameters are added or reordered.

---

## 5. Checking your work

```
python tools/presets.py list  plugins/<Name>     # what you will get, with the file names
python tools/presets.py check plugins/<Name>     # values valid? files consistent with the plugin? stale? library path ok?
python tools/validate.py     plugins/<Name>      # includes a check of Presets/ in the output folder
```

On the MPC software: install with `python tools/mpc_local.py install plugins/<Name>`, use **Tools > Rescan 'External' Plugins** if it is running, and look for the plugin's presets in the sounds browser. If a preset reports that it is not for the plugin, its library path is wrong: `check` on the installed folder (`python tools/presets.py check "<installed folder>"`) says what path it has and what it should be.
