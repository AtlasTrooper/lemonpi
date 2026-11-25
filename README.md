# lemonpi

A (lemon themed) self-hosted home server ecosystem that started on a trusty Raspberry Pi and now lives on an old Dell laptop, running a bunch of dockerized apps and services :p

## Overview

I've always wanted a centralized home server setup that I completely own, configure, and control, rather than relying on external cloud providers. `lemonpi` is my dedicated hub for home automation, file management, photo backup, password management, and media streaming.

It began life on a Raspberry Pi 3, running a modular Docker Compose stack that let me back up my files, freely listen to music without ads, and casually tinker when I feel like it, all with the added perk of being styled to my liking.

Since then the project has grown quite a bit: the Pi got retired in favor of my old laptop (way more CPU, RAM and storage to play with), and the stack picked up a whole bunch of new services. I've themed a lot of it in the same lemon-green style, because of course I did, though a few services still wear their stock look.

Here is a tour :)

<p align="center">
  <img src="docs/screenshots/dashboard.png" alt="lemonpi homepage dashboard" width="650">
  <br>
  <em>The lemonpi start page: live CPU/RAM/disk stats up top, and every service one click away.</em>
</p>

---

## Chronological Server Evolution & Setup

### 1. Initial Assembly & Boot (Raspberry Pi 3)
I started by throwing rpi os lite on it (no reason to have the full os gui, we need to save our ram these days lol) and ssh'ing as soon as it was ready. Lastly for this step came the whole file layout for the hard drive that would be carrying this build's storage needs.

<p align="center">
  <img src="docs/screenshots/earlySetup.jpeg" alt="Early Server Setup" width="450">
  <br>
  <em>Initial hardware staging and server boot tests.</em>
</p>

### 2. Core Service Deployment & Scraping Pipeline

I continued by setting up the tailscale vpn/tunnel service as well as docker for my would be containers. I then set up filestash as a remote web frontend for the cloud storage aspect of the server, navidrome for the music hosting, and a scraper script to yoink all the songs I would want off the internet which I then gave a frontend for by bullying an llm.

<p align="center">
  <img src="docs/screenshots/lemonchello-ui.png" alt="LemonChello Music Importer" width="650">
  <br>
  <em>The LemonChello web UI: search the catalog or paste a Spotify link and it tags the track, grabs lyrics and updates Navidrome.</em>
</p>

<p align="center">
  <img src="docs/screenshots/navi.jpg" alt="Navidrome Integration" width="450">
  <br>
  <em>Indexing downloaded tracks and metadata automatically into the Navidrome media server.</em>
</p>

<p align="center">
  <img src="docs/screenshots/stash.png" alt="File Stash Management" width="450">
  <br>
  <em>Managing file structures and directories via Filestash.</em>
</p>

### 3. Remote Access & Client Experience

I downloaded a wrapper/client mobile-app to connect to the navidrome container, and I gotta say I like how close it looks to the likes of spotify/apple music and such.

<p align="center">
  <img src="docs/screenshots/neGUI.png" alt="Mobile Music GUI" width="280">
  <br>
  <em>The mobile-responsive web dashboard used to submit Spotify links directly to the server.</em>
</p>

<p align="center">
  <img src="docs/screenshots/me.jpeg" alt="Personal Context" width="480">
  <br>
  <em>A look behind the scenes during the build process.</em>
</p>

### 4. The Laptop Upgrade (`lemondell`)

The Pi 3 did great for what it was, but once I started wanting photo backups, a full cloud suite, and video streaming, its 1 GB of RAM and slow CPU were never going to cut it. So I dug out my old Dell Inspiron 5379, wiped it, put Ubuntu on it and moved the whole stack over.

The upgrade in a nutshell:

| | Raspberry Pi 3 | Dell Inspiron 5379 (`lemondell`) |
|---|---|---|
| **CPU** | Quad-core Cortex-A53 | Intel Core i5-8250U (4C/8T, up to 3.4 GHz) |
| **RAM** | 1 GB | ~16 GB |
| **System disk** | SD card | 232 GB SSD |
| **Storage disk** | External drive | 1.79 TiB ext4 mounted at `/mnt/storage` |
| **OS** | Raspberry Pi OS Lite | Ubuntu 26.04 LTS |
| **Bonus** | None | Built-in battery (a free UPS, basically) |

The laptop's battery acting as a tiny built-in UPS is honestly a really nice perk for a home server.

<p align="center">
  <img src="docs/screenshots/fastfetch-lemondell.png" alt="Fastfetch on lemondell" width="650">
  <br>
  <em>fastfetch on the new server: Ubuntu 26.04 LTS on an i5-8250U with plenty of headroom left to play with.</em>
</p>

### 5. Expanding the Stack

With real hardware to work with, I added a bunch of new services on top of the original ones:

- **Immich** for photo and video backup
- **Nextcloud** as a full self-hosted cloud suite
- **Jellyfin** for video streaming
- **Vaultwarden** as my password manager
- **Code Server** for VS Code in the browser
- **A custom dashboard** tying everything together

More on each below.

---

## The Services

### Dashboard
The landing page for the whole server. It shows live CPU, RAM and disk usage at a glance, has a search bar, and groups every service into neat categories (media, cloud, dev) with status dots so I can instantly see if something is down. Styled to match the lemon theme, of course.

(See the screenshot at the top of this README.)

### Immich (photos)
My Google Photos replacement. Immich backs up the photos and videos from my phone and keeps them organized in albums, with search, a map view, sharing, and all the stuff I used to rely on a cloud provider for. Thousands of photos going back years now live on a drive I own.

<p align="center">
  <img src="docs/screenshots/immich.png" alt="Immich albums" width="650">
  <br>
  <em>Immich albums view, with years of photos backed up locally.</em>
</p>

### Nextcloud (cloud suite)
Nextcloud is the all-in-one cloud: files, calendar, notes and a dashboard with upcoming events and a to-do note. I've been using it for syncing documents, university material and my weekly todo list, and it's styled to match the rest of the server.

<p align="center">
  <img src="docs/screenshots/nextcloud-dashboard.png" alt="Nextcloud dashboard" width="650">
  <br>
  <em>The Nextcloud dashboard: weather, upcoming events and notes.</em>
</p>

<p align="center">
  <img src="docs/screenshots/nextcloud-files.png" alt="Nextcloud files" width="650">
  <br>
  <em>Nextcloud's file manager, holding my documents, notes and templates.</em>
</p>

### Code Server (dev environment)
VS Code running in the browser, so I can work on the server's own config and projects (like LemonChello) from any device, without needing to SSH in and fight with vim. Everything from the `docker-compose.yml` to the Python backend is editable from here.

<p align="center">
  <img src="docs/screenshots/codeserver.png" alt="Code Server editing LemonChello" width="650">
  <br>
  <em>Editing LemonChello's backend straight from the browser.</em>
</p>

### Jellyfin (video streaming)
The video counterpart to Navidrome: a self-hosted media server for movies and shows, streamed to any device on my tailnet.

### Vaultwarden (passwords)
A lightweight self-hosted Bitwarden-compatible server. All my passwords live on hardware I own, and it works with the regular Bitwarden apps and browser extensions.

### Navidrome, Filestash & LemonChello
Still here and still going strong from the original build. See the sections below for how they fit together.

---

## Architecture & Behind the Scenes

### 1. Networking & Remote Access (`Tailscale`)
Exposing services publicly is a security nightmare, and traditional port forwarding is a headache. I opted for using tailscale so I could have a private mesh network. Whether I'm on my laptop at university or out and about, I can securely SSH into the server or hit local web UIs via encrypted tailnets without ever poking holes in my home router firewall, as I doubt my family would like to deal with that.

### 2. Storage & File Management (`Filestash` & `Nextcloud`)
Data lives on a dedicated ~1.8 TiB ext4 drive mounted at `/mnt/storage`, separate from the SSD that holds the OS and the containers. For quick file access on the go without firing up an SFTP client, Filestash provides a clean, responsive web interface right on top of the storage, while Nextcloud handles syncing and the more "cloud" side of things.

(Back when this ran on the Pi, the disks were managed through OpenMediaVault. The laptop setup is a bit simpler, plain Ubuntu with a mounted drive.)

### 3. Media Pipeline (`Navidrome & LemonChello`)
Listening to music has always been something that I enjoyed, there hasn't really been a day where I didn't zone out to my playlists for at least a few hours. Because of that, when setting up this server I wanted an intuitive way for me to move as many songs from my main playlists to the server as possible, and to also then have a nice app to then browse them all with.
- **Navidrome** acts as the blazing-fast music server, serving high-bitrate MP3 libraries straight to any client.
- **LemonChello** acts as the automated bridge: it takes Spotify playlist or track links, matches them cleanly against YouTube via `yt-dlp`, embeds high-resolution cover art, ID3 tags, and synchronized lyrics via Mutagen, and drops them right into the Navidrome library folders, automatically triggering an index scan when finished.
- **Mobile client**: as for the mobile side I've come to enjoy substreamer and Subsonify (iOS, android maybe?), both are great, though there are plenty of other options for basically any platform you choose.

---

## 🛠️ Deployment & Maintenance

Everything on `lemonpi` is containerized. Docker Compose handles lifecycle management, ensuring that if a service hiccups, it restarts cleanly without taking down the rest of the ecosystem.

```yaml
# Example snippet of the containerized philosophy keeping lemonpi lean
version: "3.8"
services:
  lemonchello:
    build: .
    restart: unless-stopped
    environment:
      - MUSIC_DIR=/music
    volumes:
      - /mnt/storage/music:/music
      - ./.cache:/app/.cache
```

## 📁 Screenshots

All images referenced in this README live in `docs/screenshots/`:

`earlySetup.jpeg`, `lemonchello-ui.png`, `navi.jpg`, `stash.png`, `neGUI.png`, `me.jpeg`, `dashboard.png`, `immich.png`, `nextcloud-dashboard.png`, `nextcloud-files.png`, `codeserver.png`, `fastfetch-lemondell.png`
