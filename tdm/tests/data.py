from pathlib import Path

from tdm.tests.utils import File

# Dotfiles present in the fake home before tdm touches anything.
HOME_FILES: list[File] = [
    File(path=Path(x), contents=y)
    for x, y in [
        (".config/nvim/lua/user/remaps.lua", 'My remaps: \n vim vim.g.mapleader = " "'),
        (".config/nvim/lua/user/opts.lua", "My ops"),
        (".config/picom.conf", "# My picom config"),
        (".config/polybar/config.ini", "# polybar config"),
        (".config/polybar/launch.sh", "# polybar script config"),
        (".config/rofi/scripts/ignored_file", ""),
        (".config/rofi/scripts/launcher", "rofi launcher"),
        (".config/rofi/scripts/menu", "rofi menu"),
        (".bashrc", "echo hello from bashrc"),
        (".config/nvim/.lazy-lock.json", "{}"),
        (".gitconfig", "# git config"),
        ("bin/dev", "dev"),
        ("bin/dev_kitty", "dev_kitty"),
    ]
]

SAMPLE_CONFIG = """
bootstrap = ""  # no script

# files or directories to ignore when adding a whole repository
ignore = [ 
    ".lazy-lock.json",
    "ignored_file"
]

# files or directories that are in the files.toml but we do not want to symlink them
exclude = [".gitconfig"]

[linux-dev]   
bootstrap = "linux.sh"  # overriding
include = [".gitconfig"] # overriding exclusion

[linux-dev-notebook]   
bootstrap = "linux.sh"  # overriding
include = [".gitconfig"] # overriding exclusion

[mac]
bootstrap = "mac.sh"   # overriding
exclude = ["picom.conf"] # adding to exclusion

[server] 
use-only = [  # if specifies will only use files or directories provided here
    "nvim",
    "dev"
]
"""
