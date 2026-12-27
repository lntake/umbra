# Hardware capture

## Unreleased · v0.3.0 development

Added an optional read-only Linux inventory command. Requires Python 3.11+
with tomllib and readable procfs and sysfs. No package changes, shortcuts,
services, host repository or root privileges required.

From the Umbra checkout run

```fish
python -B tests/test_capture_hardware.py
python -B scripts/capture_hardware.py
```

Expect seven passing tests and a version 1 TOML snapshot on stdout. Tested
with Python 3.12.16 on a Debian container and synthetic Linux fixtures.
Linux capture verified on a physical desktop. Laptop verification is pending.

Check CPU, distribution, usable memory, each DRM driver and connected
connectors against the machine. Keep observations private. The reader selects
model name, OS ID, memory total, chassis class, power supply counts, DRM
card IDs, drivers, reported VRAM and connector modes. It skips hostnames,
serial fields, EDID, network interfaces and environment values.

Missing attributes are omitted. Empty lists and zero counts mean no matching
entries observed. Firmware chassis hints can be inaccurate. Battery counts
exclude explicit device scope but may include peripherals with missing scope.
Usable memory excludes reservations. Reported VRAM can include shared memory.
DRM indices can change across boots. Up to five distinct advertised sizes
per connected port are shown. Verify active mode, refresh, position, scale
and preferred output separately in the compositor. Never infer the Vulkan
renderer from card order.

Keep this snapshot separate from hardware.toml. Do not pipe into any profile.
Installation preferences, boot policy and application choices stay unchanged.

## Optional Umbriel capture

Run inside an Umbriel session. The parser was tested with saved Umbriel
1.1.0 output. It requires the English text format and numbered connectors.
Run these commands from the generic checkout, substituting your private
host directory for the example.

```fish
set host ~/Projects/umbra-hosts/hosts/example
python -B scripts/capture_hardware.py --umbriel
python -B scripts/capture_hardware.py --check-monitors "$host/monitors.toml"
python -B scripts/capture_hardware.py --check-monitors "$host/monitors.toml" --save-to "$host"
```

The first two commands only print TOML. Both request snapshot version 2
with active_outputs from umbriel outputs. Disabled outputs are skipped.
Only the current mode, connector, position, transform and scale are retained.
Raw output contains serial numbers. Never save or commit raw output.
The checker requires matching connector sets, numeric refresh rates,
resolutions, positions, scales and transforms. Missing scale defaults to
1 and missing transform to normal. Workspace settings, focus, primary
selection, HDR and renderer policy are outside this check. For a new host
without monitors.toml use --umbriel alone or omit it for Linux-only capture.

Only --save-to writes a file. It requires an existing private directory on
a filesystem supporting hard links. It publishes a private detected.toml
after validation and refuses existing paths including symlinks. Review
before staging in the private repository. Keep hardware.toml, monitors.toml
and renderer.env separate. The installer does not consume this inventory.

For recovery move the new inventory to a private backup location. To
refresh, capture in an empty private directory, compare and preserve the
previous copy before replacing it. No desktop rollback is necessary.
To undo the uncommitted v2 upgrade, check and reverse in order.

```fish
git apply --reverse --check ~/Downloads/umbra-hardware-v2.patch
and git apply --reverse ~/Downloads/umbra-hardware-v2.patch
```

After a dedicated commit use git revert with that commit ID instead.
