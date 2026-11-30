# Contributing

Thanks for helping to improve Asset Studio. Small, focused changes are easiest to review. For a
larger change, please open an issue first so we can agree on the approach.

## What helps most

- **Engine test results:** import an exported asset into Unity, Unreal, Godot or Roblox, and report
  what worked and what didn't. This is the biggest gap right now.
- **Results on other setups:** macOS, Linux or Blender 4.x.
- **Bugs that damage the result,** such as lost materials, wrong sizes, clicks or broken loops.
- **Better craft advice,** backed by a clear before-and-after comparison.

## Report a bug

Please include:

1. what you asked for or the command you ran, what you expected and what happened
2. your operating system and the versions of Blender, Python, ffmpeg and the game engine you used
3. the error message, `qa/stats.json` or audio report, and a screenshot if it helps
4. a small example that shows the problem, if you can share one

**Check your files first.** Remove passwords, keys, private paths, personal information and
anything you don't have permission to share.

## Make a change

1. Fork the repository and create a branch.
2. Keep to one improvement or fix.
3. If a script changes, update the guides that mention it. For a bug fix, add a check to
   `scripts/selftest.py` that fails without the fix.
4. Run the tests:

   ```bash
   python scripts/selftest.py                      # for Blender changes
   python scripts/selftest.py audio synth media    # for everything else
   ```

5. Open a pull request. Explain what changed and why, how you tested it and on which setup, and
   anything you haven't checked. For visual changes, add before and after images made with the
   same model, camera and lighting. For audio, include the measurements or pictures, and say
   whether anyone has listened to it.

## Guidelines

- **Judge the exported file,** not only the scene or code that made it.
- **Keep `SKILL.md` short.** It's loaded every time the skill is used. Put craft advice in the
  right file in `references/`, which is opened only when it's needed.
- **Explain why** a rule helps, and use specific numbers or examples. Remove advice that doesn't
  improve results.
- **Keep the scripts simple.** They use Python, Blender, numpy, Pillow and ffmpeg. Please
  discuss any new dependency in an issue first.
- **Protect people's work.** Scripts must not change input files or an open Blender scene. Run
  `.blend` files with their embedded scripts turned off.
- **Be honest about limits.** Don't say something works in an engine unless it's been tested
  there.
- **Share only work you have the right to share.** Don't add trademarked characters, logos, real
  people's likenesses, or copied models, images, sounds or music.

Please be respectful, and give feedback on the work, not the person.

## Licence

By contributing, you confirm that you have the right to share your work, and you agree to release
it under this project's [MIT licence](LICENSE).
