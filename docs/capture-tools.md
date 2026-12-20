# Noctalia capture

Umbriel 1.1 owns shortcuts. Noctalia 5.8 provides capture, editing and colour
selection through IPC. The native editor was selected after a live region
trial. Use the existing Umbra deployment and Noctalia session. No provider
selection, external screenshot editor or compatibility commands are needed.

| Shortcut | Behaviour |
| --- | --- |
| Super+Shift+S | Select a region and open the editor |
| Alt+Shift+S | Annotate the frozen desktop |
| Super+Ctrl+S | Copy all monitors as one image without saving a file |
| Super+Alt+P | Pick a colour and copy its hex value |

Keep the independent OCR path with grim, slurp, Tesseract, English and
Swedish language data and wl-clipboard. Floating pins have no guaranteed
native equivalent. Existing Print bindings are unchanged.

Run python -B tests/test_capture_tools.py and python -B desktop.py validate.
On upgrade back up live bindings and config. Merge the four actions, remove
the obsolete pin rule, validate with umbriel config validate and test both
editors, cancellation, clipboard image and hex output. Restore both saved
files and the previous package if reverting to the old adapter.

[Noctalia IPC](https://docs.noctalia.dev/noctalia/v5.8.0/ipc/media-and-ui/)

## Optional local OCR in the portable Personal preset

Super+Ctrl+Alt+P runs the installed personal.py helper. Slurp selects a
region, grim captures it, Tesseract reads Swedish and English, and wl-copy
copies nonempty text. No Hyprpicker dependency. Test from the repository
on an updated Arch system with a visible text sample.

    sudo pacman -S --needed slurp grim tesseract tesseract-data-eng tesseract-data-swe wl-clipboard
    tesseract --list-langs
    python -B umbriel/personal.py ocr

Check eng and swe. Paste into a text editor. Cancellation and blank results
leave the previous clipboard intact. The direct test works independently
of shortcut installation. Verify the live binding and helper separately.
