# Optional Helium colour integration

Use only on a personal machine where every affected browser user accepts
a fixed theme. This is separate from desktop.py. Umbriel manages windows.
Noctalia generates the palette. Chromium watches policy changes. The only
privileged runtime component writes a six-digit RGB colour.

## Without administrator access

Skip this optional installer and decline alongside policy sync. Using Helium as a browser still works. If the build offers GTK under Appearance, try that with a user theme. Compare the toolbar after two desktop colour changes and a browser restart. This can follow toolkit styling but exact live matching to Noctalia's primary colour is unverified.

Noctalia can [render user templates](https://docs.noctalia.dev/noctalia/theming/app-theming/). The missing step is a documented Helium user setting that reloads an arbitrary RGB value. No equivalent was confirmed for the tested build. Avoid editing a running browser's Preferences file. The [Linux managed policy](https://www.chromium.org/administrators/linux-quick-start/) requires administrative provisioning.

If exact automatic colour remains essential, a future Arch package could install a minimal, reviewed, root-owned writer and its narrow permission once. No checkout Python would run as root. This adds packaging and maintenance, keeps a machine-wide policy and still requires administrative installation. This is a proposal only.

Legacy and alongside integrations can reuse an existing external writer and a matching Bash refresh hook at `~/.local/libexec/umbra/helium-browser`. Supply your own trusted hook only if using that writer. The previous external checkout location remains a compatibility fallback. The standalone installer below is separate.

## Impact

A managed BrowserThemeColor overrides manual theme selection for compatible
browsers across this machine. Any process running as the installing UID can
invoke the colour writer without a password. The sudoers entry is tied to
that numeric UID. Remove it before transferring the account or reusing its UID.
Never make a policy directory or JSON file user-writable. Do not combine this
with another policy writer, an enterprise policy or a local browser theme hook.

The installer runs its own admin phase with sudo. Review the trusted script
before use. Keep the original version for removal. A local file scan cannot
detect every externally managed policy. Inspect chrome://policy first.
If a previous test or another owner controls this key, stop and identify it.
The installer refuses conflicting local policy files and existing target paths.

## Fresh installation

When you select Helium, the installer asks **Synchronize Helium colours with Noctalia?**
Enable is the default for every profile. Enable uses the same reviewed admin phase and
Noctalia template as the live installer. The `prepare` action writes them
before the greeter starts, without contacting a running shell. Skipping leaves browser policy and sudoers untouched. If preparation
fails, graphical login still proceeds. Verify after password login with
`python -IS integrations/helium/umbra-helium.py check`. If no file has rendered,
run `noctalia msg templates-apply` once and repeat the check. Then verify
two automatic palette changes in the open browser as described below.
The CachyOS listing matches the previously tested package version. Its
desktop entry name does not affect the policy path. Inspect chrome://policy
for BrowserThemeColor and any competing policy before enabling on a managed PC.

## Requirements and installation

Arch, Python 3.11+, sudo with visudo, enabled sudoers.d includes and argument
regex support (1.9.10+), Noctalia 5.8 in a running user session, and a browser
that reads /etc/chromium/policies/managed. Tested with helium-browser-bin
0.23.4.1-1. Confirm the policy is recognized in chrome://policy.
Run from the repo as your normal desktop user. Skip install if already active.

```sh
python -IB tests/test_helium.py
python -IS integrations/helium/umbra-helium.py install
python -IS integrations/helium/umbra-helium.py check
```

The generated files under XDG_CONFIG_HOME are noctalia/97-umbra-helium.toml
and noctalia/templates/umbra-helium.hex. Noctalia renders the primary hex
digits under XDG_CACHE_HOME/umbra/helium.hex. The synchronous hook uses
sudo -kn to ignore cached credentials. The account rule is in
/etc/sudoers.d/99-umbra-helium and the root-owned program is
/usr/local/bin/umbra-helium-color. It validates the argument and target,
locks the directory and replaces /etc/chromium/policies/managed/umbra-helium.json
atomically when the colour changes. No polling service is installed.

## Verify and recover

Check compares generated files. It cannot confirm browser rendering. Keep
Helium open, record the current palette with `noctalia msg color-scheme-get`,
then switch to a contrasting palette. For the wallpaper m3-content setup:

```sh
noctalia msg color-scheme-set builtin Gruvbox
python -IS integrations/helium/umbra-helium.py check
```

Wait for the tab strip to change. Check the policy value in chrome://policy.
Restore the original palette (use the line below only for m3-content).

```sh
noctalia msg color-scheme-set wallpaper m3-content
python -IS integrations/helium/umbra-helium.py check
```

If unchanged, compare the two reported colours. Check template errors and
sudoers ordering. Do not loosen permissions. For removal, run the matching
installer from the original account before an incompatible upgrade.

```sh
python -IS integrations/helium/umbra-helium.py remove
```

Confirm the policy disappears and reselect GTK if necessary. Empty directories
may remain. Modified integration files can block automatic removal. If a
cleanup fails, have an administrator inspect the named files, revoke the
dedicated sudoers rule first and validate with visudo -c. Never clear a shared
policy directory. Reverting a Git commit does not uninstall a live integration.

## Evidence and limits

Static and live manual policy changes worked. The installed template and policy
matched once. Confirm two automatic palette changes, logout/login and removal
before wider deployment. Offline tests substitute a temporary policy directory
and current UID. They exercise neither sudoers nor the browser.

[Noctalia templates](https://docs.noctalia.dev/noctalia/v5.8.0/theming/templates/) ·
[Chromium policy definition](https://chromium.googlesource.com/chromium/src/+/main/components/policy/resources/templates/policy_definitions/Miscellaneous/BrowserThemeColor.yaml) ·
[sudoers](https://man.archlinux.org/man/sudoers.5)
