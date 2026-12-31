# Optional bar widgets

During a fresh Recommended or Personal install, press **1 to enable** or **2 to skip** at every plugin prompt. We strongly recommend Umbriel Settings and Umbriel Keybinds. Enter enables each in its own prompt, then skips the remaining widgets. Minimal keeps its native bar. Each plugin runs third-party code as your user. The built-in community source supplies its current revision. The versions below identify the source samples inspected for this trial. They are not version pins. Updates follow your Noctalia settings.

| Plugin | Reviewed version | What it does |
| --- | --- | --- |
| dotnetrob/cat | 1.4.0 | Reads CPU statistics, loads a bundled font and opens a usage panel. |
| nightwatch75/todo | 1.3.0 | Reads and writes a local task list, can play sounds and display reminders. |
| ahmedhossamdev/sticky-notes | 1.4.1 | Runs a notes service, reads and writes notes, invokes local tools for storage and wallpaper colours, and opens selected web links. |
| soul/umbriel-keybinds | 1.8.1 | Click the keyboard to search included bindings. Caches shortcuts locally. |
| 0rz0rz0rz/umbriel-settings | 0.2.1 | Can edit Umbriel and XDG defaults. Review changes before saving. |
| 0rgl/localsend-plus | 1.5.1 | Builds the bundled 2.5.1 controller with the upstream locked installer. Starts hidden with automatic acceptance off. |

 No user notes, task files or plugin code ship with Umbra.

## Trust and support

These independently maintained plugins can access your files, run programs and communicate over the network as your account. Choose only plugins you trust. Umbra provides the choices for convenience, without support or warranty for third-party code. Fresh installs follow Noctalia's current source. Alongside profiles prefer compatible active local copies. Selecting Settings or Keybinds also permits fetching the current version from [Noctalia community plugins](https://github.com/noctalia-dev/community-plugins) if needed. Other widgets are local only. A matching version label alone cannot verify their contents. Existing SSH Launcher installations remain under the user's control.

## Implementation and checks

Umbriel 1.1 owns session startup and shortcut handling. Its native help remains on Super+Shift+K. Standard keeps Super+K for upward focus. No shortcut changes are necessary for bar widgets.

Noctalia 5.8 provides [declarative plugin activation](https://docs.noctalia.dev/noctalia/v5.8.0/plugins/) and [named widget instances](https://docs.noctalia.dev/noctalia/v5.8.0/bar/widgets/). The guided profile writes only the selected IDs and their instances. With all plugins skipped it writes no plugin list. For fresh profiles, Noctalia owns downloads, compatibility checks, updates and plugin storage. Existing GUI overrides take precedence. An unavailable source or incompatible plugin may leave a selected widget absent. Check Settings → Plugins. The first login needs network access to fetch community code.

Workspaces and clipboard lead the bar. Sticky Notes, To Do, LocalSend and Keybinds follow when selected. The launcher remains available by shortcut. The spacer between the date and clock anchors the centre of the bar, even when Cat is enabled. Media shows the title and artist during playback and hides on pause, stop or player exit. The audio visualiser stays visible while idle. Existing media visibility preferences can be imported. Network details expand on hover. The Simple launcher uses compact rows and hides category chips. The dock uses the installed terminal, file manager and selected browser desktop IDs. The trial does not import private application lists.

Verify the bar after login and after reboot. Click each selected widget and open its panel. Check native launcher and clock, with and without a media player. Use Noctalia Settings → Bar to remove widget instances before disabling plugins in Settings → Plugins. Preserve plugin data. Desktop file rollback does not revert Noctalia settings or user data.


## LocalSend on first login

The optional receiver listens on the network. Hidden discovery and manual approval do not block network access. Review your firewall before enabling it, restrict access to trusted networks and disable it on untrusted Wi-Fi. Umbra does not change firewall rules.

The [upstream plugin](https://noctalia.dev/plugins/community/localsend-plus) builds its bundled controller with Cargo's locked dependency set. A [yanked release](https://doc.rust-lang.org/cargo/commands/cargo-yank.html) can remain in that set for several reasons. UmbraLab recorded these yanks with LocalSend Plus 1.5.1 and controller 2.5.1 on 27 December 2026.

| Locked packages | Finding |
| --- | --- |
| serde, serde_core and serde_derive 1.0.229 | All three compiled. A Rust compiler compatibility explanation remains unconfirmed by the maintainer. |
| pin-project-lite 0.2.17 | The [upstream changelog](https://github.com/taiki-e/pin-project-lite/blob/main/CHANGELOG.md) identifies macro correctness issues fixed in 0.2.19. Applicability to this controller has not been established. |

Review an upstream lockfile refresh before release. Verify the new plugin, controller digest, build and transfer behavior together. Do not edit the downloaded lockfile in place or bypass the source check.

Umbriel 1.1 owns session startup. Noctalia 5.8 downloads selected plugins, manages their data and runs the controller. A transient user job waits up to 15 minutes for sign-in and the saved privacy settings before invoking the reviewed controller/update.sh once. There is no permanent Umbra transfer service. The helper uses Cargo and the upstream lockfile, including four yanked dependency versions reported by Cargo on UmbraLab. Review before release. UmbraLab passed all 14 upstream two-daemon tests on loopback. Live LAN exchange remains unverified.

Watch the setup journal with `journalctl --user -b -fu umbra-localsend-setup.service`. It records the wait for private settings, compilation duration and verification result. Noctalia reports build start and success or failure where IPC is available. If verification reports active setup, wait for completion and rerun `python -IB first_login.py`. Never start a second concurrent build. If setup timed out before building, sign in and run python -IB first_login.py --build from this checkout. Run python -IB first_login.py to check without building. This checks a guided bar on Recommended or Personal. Minimal has no generated bar and the checker reports that it cannot verify one. Disable the plugin in Noctalia to stop transfers. Package and Cargo files remain. Keep personal installations separate.

## First-login timing

On UmbraLab the first five manifests appeared within 60 seconds of Orbit login startup. LocalSend's appeared at 81 seconds. The controller build started at 85 seconds and took 172 seconds. The user saw all six widgets at completion. The next login was smooth. These are observations from one VM. File creation does not establish when a widget was drawn.

The builder runs in a separate transient user job. Upstream update.sh requests a LocalSend plugin restart. No evidence establishes that this restarts the entire bar. Avoid forcing a shell restart. For a controlled comparison, use matching fresh snapshots with the same five plugins, adding LocalSend on only one. Compare visible widget times with `noctalia msg plugins list` and the setup journal. Do not infer visual readiness from plugins.enabled alone.
