# SPDX-License-Identifier: GPL-3.0-or-later
# paw:~$    host in orange, folder in bright blue
# The console's colour 3 is turned orange by boot.cmd. Another computer's
# terminal, over SSH, keeps its own yellow there, so name the orange instead.
orange=33
[ -n "${SSH_CONNECTION:-}" ] && orange='38;5;208'
# a plain $, not \$, so that root gets it too
PS1='\[\033['$orange'm\]\h\[\033[0m\]:\[\033[1;34m\]\w\[\033[0m\]$ '
export PS1
unset orange
