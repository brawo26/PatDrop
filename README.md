<p align="center">
  <img src="assets/logo.png" width="110" alt="PatDrop Logo" />
</p>

<h1 align="center">PatDrop</h1>

<p align="center">
  <b>Instant Phone ↔ PC Media Downloader & Local Wi-Fi File Bridge</b><br/>
  Copy any video link on your phone, tap once, and it downloads straight to your computer in max quality.<br/>
  Need to send a 4K edit or file back to your phone? Scan the QR code & drag-and-drop.
</p>

<p align="center">
  <a href="https://github.com/brawo26/PatDrop/releases/latest/download/PatDrop-Setup.exe">
    <img src="https://img.shields.io/badge/Download-Windows%20(.exe)-6366f1?style=for-the-badge&logo=windows&logoColor=white" alt="Download for Windows" />
  </a>
  <a href="https://github.com/brawo26/PatDrop/releases/latest/download/PatDrop-macOS.dmg">
    <img src="https://img.shields.io/badge/Download-macOS%20(.dmg)-ec4899?style=for-the-badge&logo=apple&logoColor=white" alt="Download for macOS" />
  </a>
  <a href="https://www.icloud.com/shortcuts/1224c792faad4d44b486d012648f35bc">
    <img src="https://img.shields.io/badge/iPhone%20Shortcut-1--Tap%20Install-16a34a?style=for-the-badge&logo=apple&logoColor=white" alt="Install iPhone Shortcut" />
  </a>
</p>

---

## ✨ What PatDrop Does

- **Phone → PC (1-Tap Media Downloads):** Copy any link from **Instagram, X/Twitter (videos, photos & GIFs), YouTube, TikTok, Pinterest**, or any supported site → tap the **PatDrop iPhone Shortcut** → downloads directly to your PC in **highest available quality** (with FFmpeg bundled).
- **PC → Phone (Instant Wireless Drop):** Scan the QR code on PatDrop with your phone camera, drag & drop **any file** (4K video, photo, PDF, MP3, ZIP) into PatDrop, and it automatically lands on your phone over local Wi-Fi — **no cloud upload, no compression, no cables**.
- **Zero IP Setup:** Automatically detects your computer's local IP and advertises `patdrop.local` over Wi-Fi.
- **Bilingual UI:** Switch between **English** and **Türkçe** (`EN | TR`) right in the top bar.
- **Built-in Update Notifier:** Automatically checks GitHub Releases and shows an **⬆ Update** badge whenever a new version is available.

> **Requirement:** Your phone and computer only need to be on the **same Wi-Fi network**.

---

## 🚀 Quick Start Guide

### 1. Windows Installation
1. Download **[PatDrop-Setup.exe](https://github.com/brawo26/PatDrop/releases/latest/download/PatDrop-Setup.exe)** from the [Latest Release](https://github.com/brawo26/PatDrop/releases/latest).
2. Double-click `PatDrop-Setup.exe` and complete the setup.
   - *If Windows SmartScreen shows a warning (unsigned indie app), click **More info → Run anyway**.*
   - Windows Firewall rules and optional *Start with Windows* are configured automatically during setup.
3. Launch **PatDrop** — it stays quietly in your System Tray when you close the window.

### 2. macOS Installation
1. Download **[PatDrop-macOS.dmg](https://github.com/brawo26/PatDrop/releases/latest/download/PatDrop-macOS.dmg)** from the [Latest Release](https://github.com/brawo26/PatDrop/releases/latest).
2. Open the `.dmg` file and drag **PatDrop.app** into your **Applications** folder.
3. **First launch:** Because the app is not notarized with a paid Apple Developer certificate, macOS Gatekeeper may show a warning on first open:
   - **Option A:** Right-click **PatDrop.app** in Applications → click **Open** → click **Open** again.
   - **Option B (Terminal):** Run `xattr -cr /Applications/PatDrop.app`, then open PatDrop normally.

### 3. iPhone Shortcut Setup (1-Tap)
You only need to do this **once**:

- **Method 1 (Direct Link):** Open **[Install PatDrop Shortcut](https://www.icloud.com/shortcuts/1224c792faad4d44b486d012648f35bc)** on your iPhone and tap **Add Shortcut**.
- **Method 2 (From the App):** Open PatDrop on your computer, click the pink **📱 iPhone Shortcut** button in the top bar, scan the QR code with your iPhone Camera, and tap **Add Shortcut**.

*(Tip: Add the PatDrop shortcut to your iPhone Home Screen, Action Button, or Back Tap for instant access while scrolling!)*

---

## 🎯 How to Use

### Download Any Video/Media to Your Computer
1. Make sure **PatDrop** is running on your Windows PC or Mac (same Wi-Fi as your iPhone).
2. Copy any video/post link on Instagram, X, YouTube, TikTok, etc.
3. Tap your **PatDrop** iPhone Shortcut.
4. Done — PatDrop downloads it in maximum quality straight into your Download Folder (`Downloads/PatDrop` by default).

### Send Any File From Your Computer to Your Phone
1. Scan the **QR code** on the left side of PatDrop using your phone's Camera app.
2. Drag & drop any file (video, photo, PDF, ZIP, etc.) into the **Send to Phone** area on PatDrop.
3. Your phone automatically receives and downloads the file at full local Wi-Fi speed.

*(You can also send files or paste video links back to your computer from that same phone page!)*

---

## 🔄 Updating PatDrop

Whenever a new version is published on GitHub Releases:
1. PatDrop automatically displays a green **⬆ Update** button in the top bar.
2. Click it to open the [Latest Release](https://github.com/brawo26/PatDrop/releases/latest) page.
3. Download and run the new `PatDrop-Setup.exe` (Windows) or replace `PatDrop.app` from `PatDrop-macOS.dmg` (macOS). Your settings and download folder are preserved automatically.

---

## 🛠 Run From Source (Developers)

```bash
git clone https://github.com/brawo26/PatDrop.git
cd PatDrop
pip install -r requirements.txt
python patdrop.py
```

---

## 📄 License

MIT License — see [LICENSE](LICENSE).
