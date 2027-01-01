# Umbra

My take on a Wayland desktop for Arch Linux, built around [Noctalia](https://noctalia.dev/), [Umbriel](https://github.com/noctalia-dev/umbriel) and [Luciole](https://github.com/noctalia-dev/luciole).

[Installation](#installation) · [First shortcuts](docs/first-shortcuts.md) · [Guides](#guides) · [Credits](#credits)

![Umbra on CachyOS with the launcher, terminal and Luciole open](https://github.com/user-attachments/assets/1ad4bb2d-35c9-4fb1-9c5a-bb41af7cbb93)

## Why Umbra?

Like a lot of people, I started out with KDE when I moved to Linux. I’ve always liked fiddling with things and making them my own, so it didn’t take long before I fell down the ricing rabbit hole and gave Hyprland a go.

I liked it in theory. In practice, I’m lazy, and everything was a text file.

I wanted something lighter and simpler to configure than KDE, but I still wanted the looks, features and flexibility of Hyprland. And I wanted to be able to set it all up on any of my machines whenever I felt like it.

Then I found Umbriel and Noctalia. It felt like the best of both worlds. All I had to do was make it my own and figure out how to get it onto the rest of my devices without doing it all over again.

And that’s how Umbra was born.

It’s the setup I use on all my devices. The guided installer lets you pick the bits you want and leave the rest. I’ve kept it fairly lightweight and as close to upstream as I can. Most of what you’ll interact with day to day is the Noctalia stack, and you can configure a surprising amount of it without ever opening a text editor.

You can, of course, still open the text editor.

## A few things I particularly like

### Dwindle on one monitor, Scrolling on another

If you’re coming from Hyprland, Dwindle should feel familiar. If you’ve been eyeing Niri and want to give scrolling a go, you’re one shortcut away.

Umbriel lets you change layouts per workspace. I can keep my main monitor tiled, scroll through chat windows on another and leave the third one alone. Umbra’s shortcuts cycle through Dwindle, Stacking and Scrolling.

https://github.com/user-attachments/assets/09dc7724-7b1b-4d0c-b5ca-285cde961097

### The wallpapers, obviously

I’ve spent a fairly unreasonable amount of time getting an animated wallpaper to line up across three monitors.

[Orbit](https://github.com/CleanShirtUK/orbit-wallpaper-engine) renders the shaders. Noctalia pulls colours from the wallpaper and carries them through to the window borders, terminal and file manager. You can pause the animation and keep the exact scene and colours, which is particularly handy on a laptop. There’s an optional power-saver hook for that too.

Orbit is entirely optional. A regular wallpaper works just fine.

https://github.com/user-attachments/assets/58e13a3e-5c3a-454f-818a-e12b1968844b

### Why are there two settings menus?

**Noctalia Settings** is where you customise the shell. That’s your bar, dock, launcher, notifications and theme.

[**Umbriel Settings**](https://noctalia.dev/plugins/community/umbriel-settings) by **0rz0rz0rz** is where you configure how your windows tile, how your mouse and keyboard behave and where your monitors sit relative to each other. If I have to drag my mouse to the right to get to the monitor on my left, this is where I go.

I’d enable that plugin and [**Umbriel Keybinds**](https://noctalia.dev/plugins/community/umbriel-keybinds) by **soul** when the installer asks. Keybinds lets you search your current shortcuts from the bar. Particularly useful when you’ve changed half of them yourself.

![Umbriel Keybinds showing the shortcut list on the left and Umbriel Settings on the right](https://raw.githubusercontent.com/lntake/umbra/9fdea212527781dcd7832d2476557b0fd76b25a1/assets/screenshots/umbriel-panels.png)

*I’ve put the two screenshots side by side here. The plugins open one at a time.*

https://github.com/user-attachments/assets/628a0f9d-4e82-46ac-b79a-7d4af0ca5cfb

## Installation

I’ve tested Umbra extensively on real hardware with a minimal Arch Linux install. On CachyOS, I’ve done the same both with KDE and without a desktop environment. I haven’t tried any other Arch-based distros, so I can’t guarantee Umbra will work on them.

**Back up anything you care about before you start.** If your setup supports snapshots, I’d take one while you’re at it.

I’ve tested Umbra in VMs, but it wasn’t built or optimised for them. [VMware guests](docs/fresh-install.md#vmware-guests) in particular can hit a black screen at login.

### Already have a desktop?

On supported systems you can install Umbra as a separate session and pick it from your usual login screen. Your existing desktop and login manager stay in place.

Run the installer from your usual desktop. If you’re missing Umbriel, Noctalia or another [session dependency](docs/session-integration.md), it’ll show you what’s missing and ask before installing anything through pacman. Already have everything? It skips that step.

Keep the session ID it prints. Removing the session later leaves any packages you installed in place.

Unhappy with it? [Here’s how to remove the extra session.](docs/session-integration.md#remove-an-alongside-session)

### Starting from scratch?

On a [fresh Arch installation](docs/fresh-install.md), the installer sets up Umbriel, Noctalia, Luciole and the rest of the desktop for you. It also runs a full system upgrade and enables Noctalia Greeter through greetd.

Run it from a local console and save your work on tty1 first. Starting the greeter can disconnect that console. Neither route touches your bootloader.

### Check the plan

Use your regular account. You’ll need Git, sudo access and a working internet connection.

```sh
git clone --depth 1 https://github.com/lntake/umbra.git
cd umbra
bash install.sh --plan
```

**If the plan says `fresh` and you already have a desktop, stop here.** Check the [alongside guide](docs/session-integration.md) before going any further.

If the route looks right, run the installer and review your choices before confirming. Keep the checkout around for Orbit and recovery.

```sh
bash install.sh
```

### First login

**Missing a few things on the bar?** If you selected community plugins on a fresh install, they download and install after you first sign in. Stay connected and give them **3–5 minutes**. LocalSend Plus can take longer to build. You can use the desktop in the meantime.

While you wait, press **Super + Enter** twice to open a couple of terminals. Try **Super + Alt + L** on Standard or **Super + L** on Personal to cycle through the layouts.

**Super + Space** opens the launcher, **Super + E** opens Luciole and **Super + W** closes the focused window.

Once **Umbriel Keybinds** is ready, I’d start there. Press **Super + Ctrl + K** or click the keyboard icon on the bar and search for an action. If you skipped the plugin, **Super + Shift + K** opens the built-in shortcut list.

You don’t have to memorise 120 shortcuts to get going. [These are the ones I’d learn first.](docs/first-shortcuts.md)

### Troubleshooting

Run `bash install.sh --doctor` from the checkout for the normal desktop.
For an additional session, supply its ID, for example `bash install.sh --doctor umbra-2`.

This checks the selected configuration with Umbriel and Noctalia, lists package versions
and shows service states for the current login. Run it inside the affected session.
Inactive services can be normal with static wallpaper or power saving. An unavailable
service manager means runtime health is unknown. A failed check returns exit code 1.
The command makes no repairs and needs no sudo. Review local paths before sharing output.

For SSH checks, `--verify` and private `--orbit` controls can use the running desktop’s
Wayland and Umbriel sockets when one Noctalia process matches the selected profile.
Orbit installation still runs outside the active Umbra session.

In our Proxmox test QXL failed to start Umbriel, then flickered with software rendering
allowed. VirtIO-GPU worked without an override. Check `--doctor` for software rendering
hints. A static wallpaper can reduce CPU usage in a VM.

## Guides

Want to make your apps transparent for a bit more cohesion and style? [I’ve put together guides for a few of them.](docs/apps/README.md)

<details>
<summary>See how Discord, TIDAL and Steam look on my desktop</summary>

![Discord and TIDAL tiled side by side with the wallpaper visible through both](https://github.com/user-attachments/assets/b58051a7-24ae-4533-a85a-eb1e138f08a1)

![Steam library, friends list and chat with transparent backgrounds](https://github.com/user-attachments/assets/2a10a61b-11b3-47f0-9323-6504c370bccd)

</details>

[Keyboard presets](docs/keyboard-presets.md) · [Community plugins](docs/community.md) · [Orbit and multiple monitors](docs/orbit-fresh.md) · [Power profiles](docs/orbit-power.md) · [Browser colours](docs/helium.md) · [Manual setup](docs/arch-desktop.md) · [Rollback](docs/portable-deployment.md)

## A few things to know

Umbra is a hobby project. I use it on my own machines, but it’s still experimental. Use it at your own discretion.

- Community plugins run as your user and can access your files and the network. LocalSend opens a network listener. [Review the plugins](docs/community.md) and only enable the ones you trust.
- On fresh installs, automatic greeter sync lets your local account update the login screen without another prompt. Everyone at the login screen can see that wallpaper. Optional keyring unlock changes greetd PAM. [Read about both options](docs/fresh-install.md).

## Credits

I put the pieces together and wrote the installer. The people who built those pieces deserve a hell of a lot of credit.

- The [Noctalia team and contributors](https://github.com/noctalia-dev) built [Umbriel](https://github.com/noctalia-dev/umbriel), the compositor, [Noctalia](https://noctalia.dev/), the desktop shell, [Luciole](https://github.com/noctalia-dev/luciole), the file manager, and [Noctalia Greeter](https://github.com/noctalia-dev/noctalia-greeter).
- [CleanShirtUK](https://github.com/CleanShirtUK) created [Orbit Wallpaper Engine](https://github.com/CleanShirtUK/orbit-wallpaper-engine). Its shader browser draws from the [KDE Shader Wallpaper catalogue](https://github.com/y4my4my4m/kde-shader-wallpaper). Credit for the shaders goes to their individual authors.

And a big thank you to the people maintaining the community plugins offered in the installer.

| Plugin | Author |
| --- | --- |
| [Umbriel Settings](https://noctalia.dev/plugins/community/umbriel-settings) | 0rz0rz0rz |
| [Umbriel Keybinds](https://noctalia.dev/plugins/community/umbriel-keybinds) | soul |
| [Cat](https://noctalia.dev/plugins/community/cat) | DotNetRob |
| [To Do](https://noctalia.dev/plugins/community/todo) | nightwatch75 |
| [Sticky Notes](https://noctalia.dev/plugins/community/sticky-notes) | ahmedhossamdev |
| [LocalSend Plus](https://noctalia.dev/plugins/community/localsend-plus) | 0rgl |

## Licence

Umbra’s original code, configuration and documentation are available under the [MIT Licence](LICENSE). Each upstream project retains its own licence.
