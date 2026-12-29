# California Modern

A mono high-gain guitar amp written in Faust, available as LV2 and VST3 for
Linux x86-64.

![California Modern with the red power light on](ui/art/mod-screenshot.png)

## Build and install

Use GNU Make 4.3 or newer, a C++17 compiler, LV2 headers, X11 and Cairo development
packages, pkg-config, xxd, Python 3, Git and stock Faust with its development
headers and `faust2lv2`. The first build fetches a pinned DPF revision and
its Pugl submodule. For an offline build, pass `DPF_PATH=/path/to/DPF`
pointing to that revision with `dgl/src/pugl-upstream` initialized.

```sh
make -j
make install
```

Use `make lv2` or `make vst3` to build one format. The corresponding
`install-lv2` and `install-vst3` targets default to `~/.lv2` and `~/.vst3`.
Override `LV2DIR` or `VST3DIR` to change those paths. Use `DESTDIR` for staging.

The panel artwork is included. To regenerate it, run `python3 ui/artwork.py`
with NumPy, Pillow, fontTools, rsvg-convert and the URW fonts in
`/usr/share/fonts/gsfonts`.

## License

[GNU GPL version 3](LICENSE).
