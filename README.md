# Asset Studio

A skill for Claude that makes, reviews and exports game and media assets: 3D models, materials,
animation, icons, UI, pixel art, sound effects, music, video and GIFs. It supports **Blender,
Roblox, Unity, Unreal, Godot, web and mobile**.

![A wooden treasure chest with iron straps and a gold lock, shown closed, open with gold coins inside, and close up](.github/preview.jpg)

*Made entirely with code by [`examples/chest_build.py`](examples/chest_build.py) and rendered from
its exported GLB file: 2 meshes, 1 material, 3 texture maps and 15,412 triangles.*

## What it does

- **Works in stages,** like a small studio: brief → style → build → review → improve → export.
- **Reviews its own work** against visible evidence. Choose draft, standard or hero quality.
- **Includes craft guides** for each type of asset. Claude opens only the ones it needs.
- **Works without an AI generator,** using Blender, Python and ffmpeg. It can also use connected
  generators for things code can't do well, such as realistic characters and voices.
- **Checks the exported file,** because export can lose details the original still has.

## Install

**Claude app or claude.ai:** if this repository has a release, download `asset-studio.skill` or
`asset-studio.zip` from it. Otherwise, build the package as shown below. Upload it in your skill
settings, then start a new conversation.

**Claude Code:** clone the repository into your skills folder, then start a new session:

```bash
git clone https://github.com/Deemazter07/asset-studio.git "$HOME/.claude/skills/asset-studio"
```

**Build the package yourself** from a clone. This leaves out files that only the repository needs:

```bash
git archive --format=zip --prefix=asset-studio/ -o asset-studio.zip HEAD
```

A skill can run code on your computer, so look through the scripts before installing this or any
other skill.

## Requirements

Install only what you need for the assets you want to make:

| For | You need |
|---|---|
| 3D models, materials, animation and 3D-rendered icons | [Blender](https://www.blender.org/download/) 4.2 or later |
| Sound, music, video and GIFs | [ffmpeg](https://ffmpeg.org/download.html) |
| Images, sprites, sound synthesis and tests | Python 3, with `pip install pillow numpy` |

A supported graphics card makes Blender renders faster, but isn't required.

## Try it

Ask Claude for what you want. For example:

- "Make a low-poly treasure chest for Godot that opens and closes."
- "Make five wooden footstep sounds for Unity."
- "Make a 60-second looping menu theme at 92 BPM."
- "Make six matching inventory icons for a mobile game."
- "This model looks bad in Unreal. Find out why and fix it."

Add "draft", "standard" or "hero" to choose how much time and review it gets.

## What's inside

| Path | Contents |
|---|---|
| [`SKILL.md`](SKILL.md) | the main workflow, target formats and limits |
| [`references/`](references) | review guide, plus guides for 3D models, materials, animation, images and UI, pixel art, sound effects, music, and video and GIFs |
| [`scripts/blender_kit.py`](scripts/blender_kit.py) | shapes, layered materials, animation and studio renders for Blender |
| [`scripts/blender_finish.py`](scripts/blender_finish.py) | baking, clean-up, collision, levels of detail and export for each engine |
| [`scripts/synth_kit.py`](scripts/synth_kit.py) | sound effects, instruments, drums and seamless music loops |
| [`scripts/audio_tool.py`](scripts/audio_tool.py) | audio levels, looping, conversion, checks, waveforms and spectrograms |
| [`scripts/media_tool.py`](scripts/media_tool.py) | GIFs, web video, contact sheets, sprite sheets and image checks |
| [`examples/`](examples) | a complete model to learn from |

You can also run the scripts without Claude. Each file starts with instructions.

## Test it

The self-test makes sample assets, exports them and checks what's inside the files:

```bash
python scripts/selftest.py                      # everything; takes a few minutes with Blender
python scripts/selftest.py audio synth media    # quick tests that don't need Blender
```

If Blender isn't on your `PATH`, set `BLENDER` to the full path of its program first:

```bash
export BLENDER="/path/to/blender"                # macOS and Linux
$env:BLENDER = "C:\path\to\blender.exe"          # Windows PowerShell
```

## What's been tested

The self-test passes on **Windows with Blender 5.3, Python 3.14, Pillow 12, numpy 2 and ffmpeg 9**.

These haven't been tested yet, so reports are very welcome:

- importing the exported files into Unity, Unreal, Godot and Roblox. Try one asset first, and check
  its size, textures, collision and animation.
- macOS, Linux and Blender 4.x

Claude can't hear audio or watch motion in real time. The skill measures them and marks them for
you to check. Its review scores are its own, so they don't prove quality.

## Contributing

Bug reports, engine test results and improvements are welcome. Please read
[CONTRIBUTING.md](CONTRIBUTING.md) first.

## Licence

[MIT](LICENSE). This covers the skill's code and guides. If you use other AI models, sounds,
fonts or assets with it, check their licences separately.

This is an independent project. It isn't affiliated with or endorsed by Anthropic, the Blender
Foundation, Roblox, Unity, Epic Games or the Godot project. Their names belong to their owners.
