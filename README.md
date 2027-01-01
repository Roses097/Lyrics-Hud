<div align="center">

# 🎵 Lyrics HUD

**A minimal, floating lyrics overlay for Apple Music and Spotify on macOS**

</div>

Lyrics HUD shows time-synced lyrics in a transparent window that stays on top of your other apps, so you can follow along while you work.

---

## ✨ Features

- 🎧 **Apple Music and Spotify:** works with both players
- 🎤 **Synced lyrics:** previous, current and next lines
- 📦 **Offline mode:** cached songs show lyrics without internet
- 🪟 **Transparent overlay:** borderless and always on top
- ✋ **Draggable:** place it anywhere on your screen

## 🚀 Quick Start

### Download the app (recommended)

1. Download the latest version from the [Releases page](https://github.com/Roses097/Lyrics-Hud/releases/latest).
2. Unzip it if needed, and move the app to your **Applications** folder.
3. Open it, then play a song in Apple Music or Spotify.

No Python installation needed. If macOS blocks the app, go to **System Settings > Privacy & Security** and click **Open Anyway**. Allow access to your music player when asked.

Drag the lyrics wherever you like. To quit, click **♪** in the menu bar and choose **Quit Lyrics HUD**.


<details>
<summary><b>🧑‍💻 Run from source</b></summary>

**You need:** macOS and Python 3.

```bash
git clone https://github.com/Roses097/Lyrics-Hud.git
cd Lyrics-Hud
python3 -m venv env
source env/bin/activate
pip install -r requirements.txt
python main.py
```

Press `Ctrl+C` in the terminal to quit.

</details>

## ⚙️ How It Works

**Music player** → **AppleScript** → **local cache or [LRCLIB](https://lrclib.net)** → **overlay**

The position is checked every 0.2 seconds. Lyrics are saved in a local SQLite database, so a song you've already played online **also works offline**.

## 🗺️ Roadmap

| Status | Goal |
|:------:|------|
| ✅ | Synced lyrics on macOS |
| ✅ | Offline lyrics cache (SQLite) |
| ✅ | Spotify support |
| 🔜 | Windows support |
| 🔜 | Linux support |

<details>
<summary><b>🛠️ Troubleshooting</b></summary>

| Problem | Solution |
|---------|----------|
| Nothing appears | Check that a song is loaded in Apple Music or Spotify |
| "No internet" | Connect once so the song can be cached |
| Only `♪♪♪` under the title | No synced lyrics were found |
| No song detected | Check **System Settings > Privacy & Security > Automation** |

</details>

---

<div align="center">

Suggestions and pull requests are welcome · Lyrics provided by [LRCLIB](https://lrclib.net)

</div>
