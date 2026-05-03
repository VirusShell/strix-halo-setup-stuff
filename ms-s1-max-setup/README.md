# MS-S1 MAX Setup Tool

A setup assistant for the Minisforum MS-S1 MAX running Ubuntu 24.04+. It helps
get a fresh machine into a working state for AI inference and general
infrastructure use, and helps existing users verify and correct their
configuration.

## Design principles

- **Assist, don't enforce.** Detect, inform, confirm — in that order.
- **Every service is optional.** Install what you need, skip the rest.
- **Non-destructive by default.** Backups before edits, no silent deletes.
- **Self-contained.** Copy this folder to the machine, run it, delete it
  when done. Nothing is installed system-wide by the tool itself.
- **Zero runtime dependencies.** Python 3.12+ stdlib only. No pip, no venv.

## Usage

```bash
python3 setup.py
```

On first run, the tool writes sensible defaults to `config.toml` and shows
a welcome screen. Change paths (compose directory, shared models directory)
from Settings, and configure host-level options from the Host menu.

### Options

| Flag           | Purpose                                    |
|----------------|--------------------------------------------|
| `--no-color`   | Disable ANSI colors (useful for logs/pipes) |
| `--reset-state` | Remove `state.toml` so the tool re-discovers everything |

## Tool layout

```
ms-s1-max-setup/
├── setup.py                 # Entry point
├── config.toml              # User preferences (first-run)
├── state.toml               # What the tool has done (first-run)
├── lib/                     # Internal modules
├── templates/               # Service definitions (TOML, one per service)
│   ├── docker-compose/
│   ├── native/
│   └── distrobox/
├── tests/                   # unittest suite (GRUB parser, config system)
├── docs/                    # User-facing reference docs
└── research/                # Research findings (background for decisions)
```

## Scope

See `CODEBASE_MAP.md` at the workspace root for architecture, module
responsibilities, and template schema. The original spec is archived at
`../docs/archive/setup-tool/spec.md` (superseded — code is authoritative).

**Not in scope:**
- BIOS modification (advisory only)
- Multi-user / SSH key / sudo config
- ROCm driver or firmware management
- Maintenance of third-party services after install

## Requirements

- Ubuntu 24.04+ (tested on 26.04 LTS)
- Kernel ≥ 6.18.4 for gfx1151 stability
- Python 3.12+ (ships with Ubuntu 24.04+)
- `sudo` access for host-level changes

## Testing

```bash
python3 -m unittest discover tests
```

The test suite covers two areas:
- **GRUB parsing** — because corrupting `/etc/default/grub` can render the
  machine unbootable.
- **Interactive config system** — config option parsing, selector validation,
  config item building, finalization, TOML writer extensions, and persistence
  round-trips.

All other behavior is validated by manual testing on the target hardware.

## License

TBD.
