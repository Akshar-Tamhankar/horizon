# Join Project Anarchy

You need a Microsoft account that owns **Minecraft: Java Edition**.

## 1. Run one line

**Windows** (Start menu, type *PowerShell*, open it, paste, Enter):

```powershell
irm https://raw.githubusercontent.com/Akshar-Tamhankar/horizon/main/project-anarchy/setup.ps1 | iex
```

**Mac or Linux** (open *Terminal*, paste, Enter):

```bash
curl -fsSL https://raw.githubusercontent.com/Akshar-Tamhankar/horizon/main/project-anarchy/setup.sh | bash
```

It installs the official [Horizon](https://playhorizon.dev) launcher and adds the **Project Anarchy** profile: mods,
settings and the server, ready to go.

## 2. Play

1. Sign in with Microsoft in the launcher.
2. Press **Play**. The first start downloads the game, so give it a few minutes.
3. **Multiplayer > Project Anarchy**.

Server address, if you ever need it: `woody-ebay.tun.ply.gg`

## Rather not paste a command?

1. Install Horizon from [playhorizon.dev](https://playhorizon.dev) and open it.
2. Download [Project-Anarchy.mrpack](https://github.com/Akshar-Tamhankar/horizon/releases/download/project-anarchy-1.1.0/Project-Anarchy.mrpack).
3. Drag the file onto the Horizon window, pick the **Project Anarchy** profile and press **Play**.

## What's in it

- **Looks:** the Shallows + Wind shader with swaying grass and leaves, fuller grass and trees, Particle Rain, and mob
  animations from [Fresh Animations](https://modrinth.com/resourcepack/fresh-animations) by FreshLX.
- **Handy:** minimap and world map, zoom, FPS counter, AppleSkin food info, shulker box previews, enchantment
  descriptions, durability display, totem counter, ping numbers in the player list, item scrolling, smooth item moves,
  sound volumes, your held item while rowing, and no fire or water covering your screen.
- **For the server:** the textures of its food, crops, fruit trees, seasons and thirst bar.

Every mod runs in Horizon's sandbox, and none needs compiling.

**Slow computer?** Pick **Vanilla Horizon** or no shader in **Options > Video Settings > Shaders**, then lower the render
distance.

**Updates:** Horizon keeps itself up to date, and the setup turns on the same for the pack: each time you press
**Play**, new mods and versions are added first. Your settings and any mods you add yourself stay as they are.

**Set up before January 2027?** Run the line from step 1 once more to get the mob animations; it keeps your profile. Then pick
**Shallows + Wind** in **Options > Video Settings > Shaders** if you want the new look.
What's in the pack now: [CREDITS.md](CREDITS.md).

<details><summary>What the updater can and can't do</summary>

[update.sh](update.sh) (Mac, Linux) and [update.ps1](update.ps1) (Windows) read [pack/pack.txt](pack/pack.txt) and
download only what changed. They can write sandboxed mods, shaders and resource packs. The one setting they touch is the list of
resource packs, where a pack that is new to you is switched on once. Each file is
checked against its SHA-256. If a check or a download fails, nothing changes and the game starts as usual. To turn it
off, clear the pre-launch command in the profile's launch options.
</details>

Horizon is made by the [Horizon contributors](https://github.com/horizon-rust/horizon). This pack isn't affiliated with
them, Mojang or Microsoft.
