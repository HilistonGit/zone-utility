# Zone Utility

Graphical utility for `pak` mods **S.T.A.L.K.E.R. 2: Heart of Chornobyl**: unpacking, packing and merging multiple archives into one.

Made under patch **2.0** (UE 5.5.4). This is a fork [repak-gui-stalker2](https://github.com/jj-repository/repak-gui-stalker2) with a fixed call [trumank/repak](https://github.com/trumank/repak), folder batch work and conflict editor.

![Window Zone Utility: merge three mods](docs/screenshot.png)

## Download

Windows build ready: **[ZoneUtility-... -windows-x64.zip](https://github.com/HilistonGit/zone-utility/releases/latest)**

Unzip the archive and run `ZoneUtility.exe`. Python does not need to put `repak` already inside. Finished mods are written in the `output` folder next to the program.

Windows can show a warning about an unknown publisher - the build has no digital signature. Click "More Details" on "Do it anyway".

## Why is it

The original GUI after 2.0 often didn’t launch or unpack vanilla:

- looked for `repak.exe` only next to myself;
- passed `--aes-key` **after** the subcommands, although `repak` is waiting for the key **before** `unpack` / `info`;
- did not know how to glue together several mods and did not accept the entire folder.

The configurations are still in `pak`. For editing `.cfg` IoStore (`.utoc`/ `.ucas`), you don’t need it. The ready-made fashion is a regular unencrypted `.pak` in `~mods`.

## Opportunities

- **Unpacking** one `pak` or all archives from the folder (optionally with subfolders).
- **Store** the fashion folder in `pak` (V11 / V3 / V8B).
- **Merge**: Files or an entire folder of mods in one archive. Compatible files are collected by themselves.
- **Conflicts**: Three columns as in the comparison editor. You can take the left/right side, adjust the result or set a fashion priority on all files at once.
- **Content**: `info` and the list of archive files.
- Drag-and-drop files and folders

Ready-made build: `output/packedfiles/~mods_merged_P.pak`   in the `~mods` directory of the game.

## Starting from source

You need **Python 3.10+** and `repak.exe` (if you are collecting from source, not a release).

1. Download `repak.exe` from [trumank/repak releases](https://github.com/trumank/repak/releases) and put in `vendor/` (or specify the path in Settings).
2. Set dependencies and run:

`bat
cd s2-archive
python -m pip install -r requirements.txt
run.bat
`

Either: `python run.py`

The program is looking for `repak.exe` in this order: path from Settings   `vendor/repak.exe`   neighboring `repak_cli-... `   program folder.

AES for mods is not needed. For encrypted vanilla, insert the hex key in Settings. 2.0 index `.pak` is no longer encrypted on many installations.

## How to use

**Unpacking.** Click **FILE** or **FOLDER**, or drag the archive/directory to the window. Each `.pak` unpacks into their subfolder. The "including subchips" checkbox is disabled by default, so you can’t randomly disassemble the entire `Paks`.

**Backlog.** Specify the folder that has `Content/... ` at its root. Name is better than `~mods_mymod_P.pak`

**Merge.** **ADD PAK** or **FOLDER**, or drop the directory into the list. Order in the list is priority for conflicts (buttons **ABOVE** / **BELOW**). If `.cfg` can be glued to `struct.begin`, the utility will do it itself.

## Structure

`
s2-archive/
  run.bat / run.py start
  app/   window, topic, conflict editor
  core/   call repak, split and merge cfg
  vendor/   This is where repak.exe is located
  docs/screenshot.png screenshot of interface
`

## Release Build

`bat
python -m pip install -r requirements.txt -r requirements-build.txt
python scripts/build_release.py
`

Zip will be in `dist/ZoneUtility-<version>-windows-x64.zip'. It includes `repak.exe`; the Oodle library (`oo2core_*.dll`) is not stored - if necessary, the utility will get it from the game directory.

## License

MIT. Based on [repak-gui-stalker2](https://github.com/jj-repository/repak-gui-stalker2) and [trumank/repak](https://github.com/trumank/repak).