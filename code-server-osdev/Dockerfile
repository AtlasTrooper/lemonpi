FROM lscr.io/linuxserver/code-server:latest

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential gdb make cmake nasm binutils \
    xorriso grub-pc-bin grub-common mtools \
    qemu-system-x86 bochs bochs-x bochs-sdl \
    git curl openssh-client rsync nano jq unzip htop \
    python3 python3-pip python3-venv nodejs npm \
    && rm -rf /var/lib/apt/lists/*
