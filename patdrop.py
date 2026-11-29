"""
PatDrop v3.0 - Cross-Platform (Windows & macOS) Media Downloader & Local Wi-Fi File Bridge
------------------------------------------------------------------------------------------
Features:
- Instant Phone -> PC downloads: YouTube, Instagram, X/Twitter (incl. photos & GIFs), TikTok, Pinterest, or direct phone files
- Instant PC -> Phone transfers: Drag & drop ANY file (4K edits, PDFs, MP3s, ZIPs) -> auto-downloads on phone
- Zero-config discovery: Advertises `patdrop.local` over local Wi-Fi (mDNS/Bonjour) + live IP auto-refresh
- 1-Tap iPhone Shortcut QR installer built right into the app
- Bilingual UI: English (default) & Turkish (EN / TR toggle)
- Cross-platform: Windows (System Tray + Startup Registry) & macOS (Menu Bar + LaunchAgent)
"""

import base64
import ctypes
import io
import json
import math
import os
import queue
import re
import shutil
import socket
import subprocess
import sys
import threading
import time
import urllib.request
import uuid
import webbrowser
from datetime import datetime
from tkinter import filedialog
from urllib.parse import urlparse

import customtkinter as ctk
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageOps, ImageTk
import pystray
import qrcode
from flask import Flask, Response, jsonify, request, send_file
from werkzeug.serving import make_server
from werkzeug.utils import secure_filename
import yt_dlp

IS_WIN = sys.platform == "win32"
IS_MAC = sys.platform == "darwin"

if IS_WIN:
    try:
        import pystray._win32 as _pwin32

        _orig_cwmf = _pwin32.win32.ChangeWindowMessageFilterEx

        def _safe_cwmf(*args, **kwargs):
            try:
                return _orig_cwmf(*args, **kwargs)
            except Exception:
                return True

        _pwin32.win32.ChangeWindowMessageFilterEx = _safe_cwmf

        def _safe_run_detached(self):
            t = threading.Thread(target=lambda: self._run(), daemon=True)
            t.start()

        _pwin32.Icon._run_detached = _safe_run_detached
    except Exception:
        pass

try:
    from tkinterdnd2 import TkinterDnD, DND_FILES
    HAS_DND = True
except Exception:
    HAS_DND = False

# A windowed (no-console) build has no stdout/stderr; redirect to devnull if None
if sys.stdout is None:
    sys.stdout = open(os.devnull, "w")
if sys.stderr is None:
    sys.stderr = open(os.devnull, "w")

APP_NAME = "PatDrop"
APP_VERSION = "3.1.0"
GITHUB_REPO = "brawo26/PatDrop"
RELEASES_URL = f"https://github.com/{GITHUB_REPO}/releases/latest"
RELEASES_API = f"https://api.github.com/repos/{GITHUB_REPO}/releases/latest"
HOST = "0.0.0.0"
PORT = 5000
MDNS_HOST = "patdrop.local"
SHORTCUT_URL = "https://www.icloud.com/shortcuts/1224c792faad4d44b486d012648f35bc"

# --------------------------------------------------------------------------- #
# Embedded Assets (Self-contained, no external asset files required)
# --------------------------------------------------------------------------- #
NOSLEEP_MP4_BYTES = base64.b64decode('AAAAIGZ0eXBpc29tAAACAGlzb21pc28yYXZjMW1wNDEAAANLbW9vdgAAAGxtdmhkAAAAAAAAAAAAAAAAAAAD6AAAB9AAAQAAAQAAAAAAAAAAAAAAAAEAAAAAAAAAAAAAAAAAAAABAAAAAAAAAAAAAAAAAABAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAgAAAnZ0cmFrAAAAXHRraGQAAAADAAAAAAAAAAAAAAABAAAAAAAAB9AAAAAAAAAAAAAAAAAAAAAAAAEAAAAAAAAAAAAAAAAAAAABAAAAAAAAAAAAAAAAAABAAAAAAEAAAABAAAAAAAAkZWR0cwAAABxlbHN0AAAAAAAAAAEAAAfQAAAAAAABAAAAAAHubWRpYQAAACBtZGhkAAAAAAAAAAAAAAAAAAAoAAAAUABVxAAAAAAALWhkbHIAAAAAAAAAAHZpZGUAAAAAAAAAAAAAAABWaWRlb0hhbmRsZXIAAAABmW1pbmYAAAAUdm1oZAAAAAEAAAAAAAAAAAAAACRkaW5mAAAAHGRyZWYAAAAAAAAAAQAAAAx1cmwgAAAAAQAAAVlzdGJsAAAAuXN0c2QAAAAAAAAAAQAAAKlhdmMxAAAAAAAAAAEAAAAAAAAAAAAAAAAAAAAAAEAAQABIAAAASAAAAAAAAAABFUxhdmM2Mi4xNy4xMDAgbGlieDI2NAAAAAAAAAAAAAAAGP//AAAAL2F2Y0MBQsAe/+EAF2dCwB7ZBCbARAAAAwAEAAADACg8WLkgAQAFaMuDyyAAAAAQcGFzcAAAAAEAAAABAAAAFGJ0cnQAAAAAAAALcAAAAAAAAAAYc3R0cwAAAAAAAAABAAAACgAACAAAAAAUc3RzcwAAAAAAAAABAAAAAQAAABxzdHNjAAAAAAAAAAEAAAABAAAACgAAAAEAAAA8c3RzegAAAAAAAAAAAAAACgAAAoEAAAAKAAAACwAAAAoAAAAKAAAACgAAAAoAAAAKAAAACgAAAAoAAAAUc3RjbwAAAAAAAAABAAADewAAAGF1ZHRhAAAAWW1ldGEAAAAAAAAAIWhkbHIAAAAAAAAAAG1kaXJhcHBsAAAAAAAAAAAAAAAALGlsc3QAAAAkqXRvbwAAABxkYXRhAAAAAQAAAABMYXZmNjIuNi4xMDEAAAAIZnJlZQAAAuRtZGF0AAACYgYF//9e3EXpvebZSLeWLNgg2SPu73gyNjQgLSBjb3JlIDE2NSAtIEguMjY0L01QRUctNCBBVkMgY29kZWMgLSBDb3B5bGVmdCAyMDAzLTIwMjUgLSBodHRwOi8vd3d3LnZpZGVvbGFuLm9yZy94MjY0Lmh0bWwgLSBvcHRpb25zOiBjYWJhYz0wIHJlZj0zIGRlYmxvY2s9MTowOjAgYW5hbHlzZT0weDE6MHgxMTEgbWU9aGV4IHN1Ym1lPTcgcHN5PTEgcHN5X3JkPTEuMDA6MC4wMCBtaXhlZF9yZWY9MSBtZV9yYW5nZT0xNiBjaHJvbWFfbWU9MSB0cmVsbGlzPTEgOHg4ZGN0PTAgY3FtPTAgZGVhZHpvbmU9MjEsMTEgZmFzdF9wc2tpcD0xIGNocm9tYV9xcF9vZmZzZXQ9LTIgdGhyZWFkcz0yIGxvb2thaGVhZF90aHJlYWRzPTEgc2xpY2VkX3RocmVhZHM9MCBucj0wIGRlY2ltYXRlPTEgaW50ZXJsYWNlZD0wIGJsdXJheV9jb21wYXQ9MCBjb25zdHJhaW5lZF9pbnRyYT0wIGJmcmFtZXM9MCB3ZWlnaHRwPTAga2V5aW50PTI1MCBrZXlpbnRfbWluPTUgc2NlbmVjdXQ9NDAgaW50cmFfcmVmcmVzaD0wIHJjX2xvb2thaGVhZD00MCByYz1jcmYgbWJ0cmVlPTEgY3JmPTIzLjAgcWNvbXA9MC42MCBxcG1pbj0wIHFwbWF4PTY5IHFwc3RlcD00IGlwX3JhdGlvPTEuNDAgYXE9MToxLjAwAIAAAAAXZYiEBHyYoAA2IycnJ1111111111114AAAAAGQZo4CPhGAAAAB0GaVAI+EYAAAAAGQZpgEfCMAAAABkGagBHwjAAAAAZBmqAR8IwAAAAGQZrAEfCMAAAABkGa4BHwjAAAAAZBmwAQ8IwAAAAGQZsgP8Iw')
PHONE_HTML_TEMPLATE = '<!doctype html>\n<html lang="__LANG__">\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">\n<meta name="apple-mobile-web-app-capable" content="yes">\n<meta name="apple-mobile-web-app-title" content="PatDrop">\n<meta name="theme-color" content="#0f1117">\n<link rel="apple-touch-icon" href="/logo.png">\n<link rel="icon" href="/logo.png">\n<title>PatDrop</title>\n<style>\n*{box-sizing:border-box;-webkit-tap-highlight-color:transparent}\nhtml,body{margin:0;background:#0f1117;color:#eceef5;font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif}\nbody{padding:calc(14px + env(safe-area-inset-top)) 14px calc(34px + env(safe-area-inset-bottom));max-width:620px;margin:0 auto}\nheader{display:flex;align-items:center;gap:12px;margin:4px 2px 14px}\nheader img{width:52px;height:52px;border-radius:14px}\nheader h1{margin:0;font-size:24px;letter-spacing:.3px}\nheader p{margin:2px 0 0;color:#9aa0b4;font-size:13px}\n.pill{margin-left:auto;font-size:12px;font-weight:700;padding:7px 11px;border-radius:999px;background:#1f2330;white-space:nowrap}\n.pill.on{color:#4ade80}.pill.off{color:#f87171}\n.card{background:#181b24;border:1px solid #262b3a;border-radius:18px;padding:16px;margin:12px 0}\n.card h2{margin:0 0 10px;font-size:17px}\n.row{display:flex;align-items:center;justify-content:space-between;padding:6px 2px;font-size:15px}\n.row input{width:22px;height:22px;accent-color:#6366f1}\n.hint{color:#9aa0b4;font-size:12.5px;line-height:1.45;margin:8px 2px}\n.btn{display:block;width:100%;text-align:center;border:0;border-radius:14px;padding:14px;font-size:16px;font-weight:700;color:#fff;background:#6366f1;margin:10px 0 4px;cursor:pointer;text-decoration:none}\n.btn:active{background:#4f46e5}\n.btn.ghost{background:#232838;color:#d7dbea}\n.btn.ghost.on{background:#14532d;color:#bbf7d0}\n.btn.big{padding:20px;font-size:18px;background:linear-gradient(135deg,#6366f1,#ec4899)}\n.btn.sm{display:inline-block;width:auto;padding:10px 16px;margin:0 0 0 8px;font-size:14px}\n.file,.up{display:flex;align-items:center;gap:10px;background:#1f2330;border:1px solid #2a3042;border-radius:14px;padding:12px;margin:8px 0}\n.file.fresh{border-color:#6366f1;box-shadow:0 0 0 1px #6366f1 inset}\n.ic{font-size:26px}\n.nm{flex:1;min-width:0;word-break:break-word}\n.nm b{display:block;font-size:14.5px;font-weight:600}\n.nm small{color:#9aa0b4;font-size:12px}\n.nm small.ok{color:#4ade80}\n.dl{border:0;border-radius:10px;background:#6366f1;color:#fff;font-weight:700;padding:10px 14px;font-size:14px}\n.empty{color:#9aa0b4;font-size:14px;text-align:center;padding:18px 6px;white-space:pre-line}\n.up{display:block}\n.up .t{display:flex;justify-content:space-between;gap:8px;font-size:14px;word-break:break-all}\n.up .t span:last-child{color:#9aa0b4;white-space:nowrap}\n.bar{height:6px;border-radius:99px;background:#2a3042;margin-top:8px;overflow:hidden}\n.bar i{display:block;height:100%;width:0;background:linear-gradient(90deg,#6366f1,#ec4899);transition:width .15s}\n.up.ok .t span:last-child{color:#4ade80}.up.bad .t span:last-child{color:#f87171}\n.linkbox{display:flex;margin-top:14px}\n.linkbox input{flex:1;min-width:0;padding:12px;border-radius:12px;border:1px solid #2a3042;background:#0f1117;color:#fff;font-size:16px}\n#toast{position:fixed;left:50%;bottom:calc(22px + env(safe-area-inset-bottom));transform:translateX(-50%) translateY(120px);background:#2a3042;color:#fff;padding:12px 18px;border-radius:12px;font-size:14px;transition:transform .25s;max-width:90%;text-align:center;z-index:9}\n#toast.show{transform:translateX(-50%) translateY(0)}\n#nosleep{position:fixed;width:1px;height:1px;opacity:.01;bottom:0;left:0;pointer-events:none}\n</style>\n</head>\n<body>\n<header>\n  <img src="/logo.png" alt="">\n  <div><h1>PatDrop</h1><p id="sub"></p></div>\n  <span id="pill" class="pill off"></span>\n</header>\n\n<section class="card">\n  <h2 id="h-in"></h2>\n  <label class="row"><span id="lbl-auto"></span><input type="checkbox" id="auto" checked></label>\n  <button class="btn ghost" id="awake"></button>\n  <p class="hint" id="hint-in"></p>\n  <div id="files"></div>\n  <button class="btn ghost" id="all" style="display:none"></button>\n</section>\n\n<section class="card">\n  <h2 id="h-out"></h2>\n  <label class="btn big" for="pick" id="btn-pick"></label>\n  <input id="pick" type="file" multiple hidden>\n  <div id="ups"></div>\n  <div class="linkbox"><input id="url" type="url" inputmode="url"><button class="btn sm" id="sendurl"></button></div>\n  <p class="hint" id="hint-out"></p>\n</section>\n\n<section class="card" style="text-align:center">\n  <a class="btn ghost" href="__SHORTCUT_URL__" target="_blank" rel="noopener" id="btn-sc"></a>\n</section>\n\n<video id="nosleep" playsinline webkit-playsinline muted loop></video>\n<div id="toast"></div>\n\n<script>\n(function(){\n\'use strict\';\nvar LANG = \'__LANG__\';\nvar STR = LANG === \'tr\' ? {\n  connecting:\'● Bağlanıyor\', connected:\'● Bağlı\', offline:\'● Bağlantı yok\',\n  subInit:\'Bilgisayarla bağlanıyor…\', subOn:\'Bilgisayarla bağlı — dosya bekleniyor\', subOff:\'Bilgisayara ulaşılamıyor, tekrar deneniyor…\',\n  hIn:\'📥 Bilgisayardan gelenler\', lblAuto:\'Yeni dosyaları otomatik indir\',\n  awakeOff:\'🔆 Ekran uyanık kalsın\', awakeOn:\'🔆 Ekran uyanık kalıyor (kapatmak için dokun)\', awakeErr:\'Ekran uyanık tutma başlatılamadı\',\n  hintIn:\'Bu sayfa açık kaldığı sürece bilgisayarda PatDrop\\\'a bıraktığın dosyalar kendiliğinden iner. Safari sorarsa <b>İzin ver / İndir</b>\\\'e dokun.\',\n  allBtn:\'Hepsini indir\', empty:\'Henüz dosya yok.\\nBilgisayarda PatDrop penceresine bir dosya sürükle.\',\n  dlBtn:\'İndir\', againBtn:\'Tekrar\', started:\'  ·  ✓ İndirme başlatıldı\', fresh:\'  ·  YENİ\', newFile:\'Yeni dosya: \',\n  hOut:\'📤 Bilgisayara gönder\', pickBtn:\'Fotoğraf / Video / Dosya Seç\',\n  urlPh:\'Video linki yapıştır (YouTube, TikTok, X…)\', sendBtn:\'İndir\',\n  hintOut:\'Linki bilgisayar en yüksek kalitede indirir, seçtiğin dosyalar PatDrop klasörüne kaydedilir.\',\n  queued:\'Sırada…\', sending:\'Gönderiliyor…\', savedPc:\'✓ Bilgisayara kaydedildi\', errHttp:\'⚠ Hata \', retry:\' (tekrar için dokun)\',\n  errNet:\'⚠ Bağlantı hatası (tekrar için dokun)\', errTo:\'⚠ Zaman aşımı (tekrar için dokun)\',\n  pasteFirst:\'Önce bir link yapıştır\', linkOk:\'Link bilgisayara iletildi ✓\', linkFail:\'Gönderilemedi\', pcUnreach:\'⚠ Bilgisayara ulaşılamadı\',\n  scBtn:\'📱 1-Tık iPhone Kestirmesini Kur\'\n} : {\n  connecting:\'● Connecting\', connected:\'● Connected\', offline:\'● Disconnected\',\n  subInit:\'Connecting to your computer…\', subOn:\'Connected — waiting for files\', subOff:\'Cannot reach computer, retrying…\',\n  hIn:\'📥 From Your Computer\', lblAuto:\'Auto-download new files\',\n  awakeOff:\'🔆 Keep screen awake\', awakeOn:\'🔆 Screen staying awake (tap to turn off)\', awakeErr:\'Could not start keep-awake\',\n  hintIn:\'While this page is open, any file you drop into PatDrop on your computer downloads automatically. Tap <b>Allow / Download</b> if Safari asks.\',\n  allBtn:\'Download all\', empty:\'No files yet.\\nDrag & drop any file into PatDrop on your computer.\',\n  dlBtn:\'Download\', againBtn:\'Again\', started:\'  ·  ✓ Download started\', fresh:\'  ·  NEW\', newFile:\'New file: \',\n  hOut:\'📤 Send to Computer\', pickBtn:\'Choose Photo / Video / File\',\n  urlPh:\'Paste any video link (YouTube, TikTok, X…)\', sendBtn:\'Send\',\n  hintOut:\'Links download in highest quality on your PC; chosen files save directly to your PatDrop folder.\',\n  queued:\'Queued…\', sending:\'Uploading…\', savedPc:\'✓ Saved to computer\', errHttp:\'⚠ Error \', retry:\' (tap to retry)\',\n  errNet:\'⚠ Connection error (tap to retry)\', errTo:\'⚠ Timed out (tap to retry)\',\n  pasteFirst:\'Paste a link first\', linkOk:\'Link sent to computer ✓\', linkFail:\'Could not send\', pcUnreach:\'⚠ Could not reach computer\',\n  scBtn:\'📱 Install 1-Tap iPhone Shortcut\'\n};\n\nfunction $(i){return document.getElementById(i);}\nfunction mk(tag,cls,txt){var e=document.createElement(tag);if(cls)e.className=cls;if(txt!==undefined)e.textContent=txt;return e;}\n\n$(\'sub\').textContent=STR.subInit; $(\'pill\').textContent=STR.connecting;\n$(\'h-in\').textContent=STR.hIn; $(\'lbl-auto\').textContent=STR.lblAuto;\n$(\'awake\').textContent=STR.awakeOff; $(\'hint-in\').innerHTML=STR.hintIn;\n$(\'all\').textContent=STR.allBtn; $(\'h-out\').textContent=STR.hOut;\n$(\'btn-pick\').textContent=STR.pickBtn; $(\'url\').placeholder=STR.urlPh;\n$(\'sendurl\').textContent=STR.sendBtn; $(\'hint-out\').textContent=STR.hintOut;\n$(\'btn-sc\').textContent=STR.scBtn;\n\nvar DEV;\ntry{DEV=localStorage.getItem(\'pd_dev\');if(!DEV){DEV=Math.random().toString(36).slice(2,10);localStorage.setItem(\'pd_dev\',DEV);}}\ncatch(e){DEV=Math.random().toString(36).slice(2,10);}\nvar since=null;\ntry{var sv=sessionStorage.getItem(\'pd_since\');if(sv!==null){since=parseInt(sv,10);if(isNaN(since))since=null;}}catch(e){}\nvar triggered={};\ntry{triggered=JSON.parse(sessionStorage.getItem(\'pd_trig\')||\'{}\')||{};}catch(e){triggered={};}\nvar fresh={}, files=[], online=false, sig=\'\', awakeOn=false, lock=null;\ntry{$(\'auto\').checked=(localStorage.getItem(\'pd_auto\')!==\'0\');}catch(e){}\n$(\'auto\').onchange=function(){try{localStorage.setItem(\'pd_auto\',$(\'auto\').checked?\'1\':\'0\');}catch(e){}};\n\nfunction saveState(){try{sessionStorage.setItem(\'pd_since\',String(since));sessionStorage.setItem(\'pd_trig\',JSON.stringify(triggered));}catch(e){}}\nfunction fmt(n){if(n<1024)return n+\' B\';var u=[\'KB\',\'MB\',\'GB\',\'TB\'],i=-1;do{n/=1024;i++;}while(n>=1024&&i<3);return n.toFixed(n<10?1:0)+\' \'+u[i];}\nfunction icon(name){var e=(name.split(\'.\').pop()||\'\').toLowerCase();\n  if(\'mp4 mov m4v mkv avi webm\'.indexOf(e)>-1)return \'🎬\';\n  if(\'mp3 m4a wav aac flac ogg\'.indexOf(e)>-1)return \'🎵\';\n  if(\'jpg jpeg png gif heic webp bmp\'.indexOf(e)>-1)return \'🖼️\';\n  if(e===\'pdf\')return \'📕\';\n  if(\'zip rar 7z tar gz\'.indexOf(e)>-1)return \'🗜️\';\n  if(\'doc docx txt rtf xls xlsx ppt pptx\'.indexOf(e)>-1)return \'📄\';\n  return \'📎\';}\nvar tt=null;\nfunction toast(msg){var t=$(\'toast\');t.textContent=msg;t.className=\'show\';clearTimeout(tt);tt=setTimeout(function(){t.className=\'\';},3200);}\nfunction fetchJson(url,opts,ms){return new Promise(function(res,rej){\n  var t=setTimeout(function(){rej(new Error(\'timeout\'));},ms||8000);\n  fetch(url,opts||{}).then(function(r){clearTimeout(t);if(!r.ok)throw new Error(\'http \'+r.status);return r.json();}).then(res,rej);});}\n\nfunction setOnline(v){online=v;var p=$(\'pill\');p.className=\'pill \'+(v?\'on\':\'off\');\n  p.textContent=v?STR.connected:STR.offline;\n  $(\'sub\').textContent=v?STR.subOn:STR.subOff;}\n\nvar q=[],busy=false;\nfunction startDownload(f){\n  triggered[f.id]=1;saveState();\n  var a=document.createElement(\'a\');a.href=f.path;a.setAttribute(\'download\',f.name);a.style.display=\'none\';\n  document.body.appendChild(a);a.click();setTimeout(function(){if(a.parentNode)a.parentNode.removeChild(a);},2500);\n  sig=\'\';render();}\nfunction pump(){if(busy||!q.length)return;busy=true;var f=q.shift();startDownload(f);\n  setTimeout(function(){busy=false;pump();},1600);}\nfunction enqueue(f){q.push(f);pump();}\n\nfunction render(){\n  var s=JSON.stringify(files.map(function(f){return [f.id,f.status,!!triggered[f.id],!!fresh[f.id]];}));\n  if(s===sig)return;sig=s;\n  var box=$(\'files\');box.innerHTML=\'\';\n  if(!files.length){box.appendChild(mk(\'div\',\'empty\',STR.empty));$(\'all\').style.display=\'none\';return;}\n  $(\'all\').style.display=files.length>1?\'block\':\'none\';\n  files.forEach(function(f){\n    var r=mk(\'div\',\'file\'+(fresh[f.id]&&!triggered[f.id]?\' fresh\':\'\'));\n    r.appendChild(mk(\'div\',\'ic\',icon(f.name)));\n    var nm=mk(\'div\',\'nm\');nm.appendChild(mk(\'b\',\'\',f.name));\n    var st=fmt(f.size);var sm=mk(\'small\',triggered[f.id]?\'ok\':\'\',st+(triggered[f.id]?STR.started:(fresh[f.id]?STR.fresh:\'\')));\n    nm.appendChild(sm);r.appendChild(nm);\n    var b=mk(\'button\',\'dl\',triggered[f.id]?STR.againBtn:STR.dlBtn);\n    b.onclick=function(){startDownload(f);};\n    r.appendChild(b);box.appendChild(r);});\n}\n$(\'all\').onclick=function(){files.forEach(function(f){enqueue(f);});};\n\nfunction handle(d){\n  files=d.files||[];\n  if(since===null){since=d.seq;}\n  else{\n    var auto=$(\'auto\').checked;\n    files.forEach(function(f){\n      if(f.seq>since&&!triggered[f.id]){fresh[f.id]=1;if(auto)enqueue(f);else toast(STR.newFile+f.name);}\n    });\n    since=Math.max(since,d.seq);\n  }\n  saveState();render();}\nfunction poll(){\n  fetchJson(\'/api/poll?device=\'+encodeURIComponent(DEV)+(since!==null?\'&since=\'+since:\'\'),{cache:\'no-store\'},6000)\n   .then(function(d){setOnline(true);handle(d);},function(){setOnline(false);})\n   .then(function(){setTimeout(poll,online?1200:2500);});}\npoll();\n\nfunction setAwake(on){awakeOn=on;var b=$(\'awake\');b.className=\'btn ghost\'+(on?\' on\':\'\');\n  b.textContent=on?STR.awakeOn:STR.awakeOff;}\n$(\'awake\').onclick=function(){\n  var v=$(\'nosleep\');\n  if(awakeOn){try{v.pause();}catch(e){}if(lock){try{lock.release();}catch(e){}lock=null;}setAwake(false);return;}\n  v.src=\'/nosleep.mp4\';\n  var p=v.play();\n  if(p&&p.then){p.then(function(){setAwake(true);},function(){toast(STR.awakeErr);});}else{setAwake(true);}\n  if(navigator.wakeLock&&navigator.wakeLock.request){navigator.wakeLock.request(\'screen\').then(function(l){lock=l;},function(){});}};\ndocument.addEventListener(\'visibilitychange\',function(){\n  if(document.visibilityState===\'visible\'&&awakeOn){try{$(\'nosleep\').play();}catch(e){}}});\n\nvar upq=[],upbusy=false;\nfunction addUp(file){\n  var row=mk(\'div\',\'up\');var t=mk(\'div\',\'t\');var n=mk(\'span\',\'\',icon(file.name)+\' \'+file.name);var st=mk(\'span\',\'\',STR.queued);\n  t.appendChild(n);t.appendChild(st);row.appendChild(t);var bar=mk(\'div\',\'bar\');var i=mk(\'i\');bar.appendChild(i);row.appendChild(bar);\n  var u={file:file,row:row,bar:i,st:st};\n  row.onclick=function(){if(row.className.indexOf(\'bad\')>-1){row.className=\'up\';st.textContent=STR.queued;i.style.width=\'0\';upq.push(u);pumpUp();}};\n  $(\'ups\').insertBefore(row,$(\'ups\').firstChild);upq.push(u);}\nfunction pumpUp(){\n  if(upbusy||!upq.length)return;upbusy=true;var u=upq.shift();\n  var x=new XMLHttpRequest(),fd=new FormData();fd.append(\'file\',u.file,u.file.name);\n  function done(ok,msg){u.st.textContent=msg;u.row.className=\'up \'+(ok?\'ok\':\'bad\');if(ok)u.bar.style.width=\'100%\';upbusy=false;pumpUp();}\n  x.upload.onprogress=function(e){if(e.lengthComputable){var p=Math.round(e.loaded*100/e.total);u.bar.style.width=p+\'%\';u.st.textContent=p+\'%  (\'+fmt(e.loaded)+\' / \'+fmt(e.total)+\')\';}};\n  x.onload=function(){done(x.status>=200&&x.status<300,(x.status>=200&&x.status<300)?STR.savedPc:STR.errHttp+x.status+STR.retry);};\n  x.onerror=function(){done(false,STR.errNet);};\n  x.ontimeout=function(){done(false,STR.errTo);};\n  x.open(\'POST\',\'/download\');x.timeout=0;u.st.textContent=STR.sending;x.send(fd);}\n$(\'pick\').onchange=function(e){var fs=e.target.files;for(var k=0;k<fs.length;k++)addUp(fs[k]);e.target.value=\'\';pumpUp();};\n\n$(\'sendurl\').onclick=function(){\n  var v=$(\'url\').value.trim();if(!v){toast(STR.pasteFirst);return;}\n  var fd=new FormData();fd.append(\'url\',v);\n  fetch(\'/download\',{method:\'POST\',body:fd}).then(function(r){return r.json().then(function(d){return {ok:r.ok,d:d};});})\n   .then(function(o){if(o.ok){toast(STR.linkOk);$(\'url\').value=\'\';}else{toast(\'⚠ \'+((o.d&&o.d.error)||STR.linkFail));}},\n         function(){toast(STR.pcUnreach);});};\n})();\n</script>\n</body>\n</html>\n'

# --------------------------------------------------------------------------- #
# Translations (English default, Turkish toggleable)
# --------------------------------------------------------------------------- #
I18N = {
    "en": {
        "subtitle": "Wireless Media Downloader & Phone ↔ PC Bridge",
        "phone_wait": "○  Waiting for Phone",
        "phone_conn": "●  Phone Connected ({n})",
        "server_ok": "●  :{port}",
        "server_err": "●  Port {port} Busy",
        "connect_hdr": "Connect Phone",
        "scan_qr": "Scan with Phone Camera",
        "copy_addr": "Copy Address",
        "copied": "✓ Copied!",
        "btn_shortcut": "📱 iPhone Shortcut",
        "update_btn": "⬆ Update v{v}",
        "send_hdr": "Send to Phone",
        "drop_title": "Drag & Drop Any File Here",
        "drop_sub": "4K Video, Photo, PDF, Audio, or ZIP → lands straight on your phone",
        "btn_pick": "+ Choose Files",
        "staged_hdr": "Ready for Phone ({n})",
        "clear": "Clear",
        "no_staged": "No files staged yet. Drop files above or click '+ Choose Files'.",
        "folder_hdr": "Download Folder",
        "btn_change_dir": "Change",
        "btn_open_dir": "Open ↗",
        "startup_lbl": "Start with macOS" if IS_MAC else "Start with Windows",
        "console_hdr": "Activity Log",
        "status_bar": "Queue: {q}   •   Ready for phone: {o}   •   Phone: {p}   •   {mdns}:{port}",
        "status_wifi": "Same Wi-Fi required",
        "status_conn": "Connected",
        "status_wait": "Waiting",
        "tray_open": "Open PatDrop",
        "tray_folder": "Open Download Folder",
        "tray_quit": "Quit",
        "pick_files_title": "Select files to send to your phone",
        "pick_dir_title": "Select download folder",
        "sc_title": "Install 1-Tap iPhone Shortcut",
        "sc_desc": "Scan this QR code with your iPhone Camera to add the PatDrop Shortcut in one tap.",
        "sc_steps": "1. Scan the QR code with iPhone Camera\n2. Tap 'Add Shortcut' in Apple Shortcuts\n3. Copy any video link & tap PatDrop — downloads straight to your PC!",
        "sc_open": "Open Link ↗",
        "sc_copy": "Copy Link",
        "sc_close": "Done",
        "sc_note": "No IP typing needed — just connect your phone & computer to the same Wi-Fi.",
    },
    "tr": {
        "subtitle": "Kablosuz Medya İndirici & Telefon ↔ PC Köprüsü",
        "phone_wait": "○  Telefon Bekleniyor",
        "phone_conn": "●  Telefon Bağlı ({n})",
        "server_ok": "●  :{port}",
        "server_err": "●  Port {port} Dolu",
        "connect_hdr": "Telefonu Bağla",
        "scan_qr": "Telefon Kamerasıyla Okut",
        "copy_addr": "Adresi Kopyala",
        "copied": "✓ Kopyalandı!",
        "btn_shortcut": "📱 iPhone Kestirmesi",
        "update_btn": "⬆ Güncelle v{v}",
        "send_hdr": "Telefona Gönder",
        "drop_title": "Dosyaları Buraya Sürükle Bırak",
        "drop_sub": "4K Video, Fotoğraf, PDF, Müzik veya ZIP → anında telefonuna iner",
        "btn_pick": "+ Dosya Seç",
        "staged_hdr": "Telefona Hazır ({n})",
        "clear": "Temizle",
        "no_staged": "Henüz dosya yok. Yukarıya sürükle veya '+ Dosya Seç'e tıkla.",
        "folder_hdr": "İndirme Klasörü",
        "btn_change_dir": "Değiştir",
        "btn_open_dir": "Aç ↗",
        "startup_lbl": "macOS ile Başlat" if IS_MAC else "Windows ile Başlat",
        "console_hdr": "Aktivite Kaydı",
        "status_bar": "Kuyruk: {q}   •   Telefona hazır: {o}   •   Telefon: {p}   •   {mdns}:{port}",
        "status_wifi": "Aynı Wi-Fi gerekli",
        "status_conn": "Bağlı",
        "status_wait": "Bekleniyor",
        "tray_open": "PatDrop'u Aç",
        "tray_folder": "İndirme Klasörünü Aç",
        "tray_quit": "Çıkış",
        "pick_files_title": "Telefona gönderilecek dosyaları seç",
        "pick_dir_title": "İndirme klasörünü seç",
        "sc_title": "1-Tık iPhone Kestirmesini Kur",
        "sc_desc": "iPhone kamerasıyla bu QR kodu okutarak PatDrop Kestirmesini tek dokunuşla kur.",
        "sc_steps": "1. QR kodu iPhone kamerasıyla okut\n2. Apple Kestirmeler'de 'Kestirmeyi Ekle'ye dokun\n3. Video linkini kopyalayıp PatDrop'a bas — anında bilgisayarına insin!",
        "sc_open": "Linki Aç ↗",
        "sc_copy": "Linki Kopyala",
        "sc_close": "Tamam",
        "sc_note": "IP adresi yazmana gerek yok — telefon ve bilgisayarın aynı Wi-Fi'de olması yeterli.",
    },
}


# --------------------------------------------------------------------------- #
# Settings & Shared State
# --------------------------------------------------------------------------- #
def default_download_dir() -> str:
    return os.path.join(os.path.expanduser("~"), "Downloads", "PatDrop")


def get_settings_dir() -> str:
    if IS_WIN:
        return os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), "PatDrop")
    if IS_MAC:
        return os.path.join(os.path.expanduser("~"), "Library", "Application Support", "PatDrop")
    return os.path.join(os.path.expanduser("~"), ".config", "PatDrop")


SETTINGS_DIR = get_settings_dir()
SETTINGS_FILE = os.path.join(SETTINGS_DIR, "settings.json")


def load_settings() -> dict:
    try:
        with open(SETTINGS_FILE, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def save_settings(**changes) -> None:
    try:
        data = load_settings()
        data.update(changes)
        os.makedirs(SETTINGS_DIR, exist_ok=True)
        with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


class DownloadDir:
    def __init__(self, path: str):
        self._path = path
        self._lock = threading.Lock()

    def get(self) -> str:
        with self._lock:
            return self._path

    def set(self, path: str) -> None:
        with self._lock:
            self._path = path


_init_settings = load_settings()
download_dir = DownloadDir(_init_settings.get("download_dir") or default_download_dir())
current_lang = _init_settings.get("lang") if _init_settings.get("lang") in ("en", "tr") else "en"

url_queue: "queue.Queue[str]" = queue.Queue()
log_queue: "queue.Queue[str]" = queue.Queue()
ui_commands: "queue.Queue[str]" = queue.Queue()
stop_event = threading.Event()
server_status = {"ok": True, "error": ""}


def log(message: str) -> None:
    log_queue.put(f"[{datetime.now():%H:%M:%S}] {message}")


def human_size(num_bytes: int) -> str:
    n = float(num_bytes)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024.0 or unit == "TB":
            return f"{int(n)} {unit}" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1024.0
    return f"{n:.1f} GB"


def local_ip() -> str:
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("10.255.255.255", 1))
        ip = s.getsockname()[0]
        s.close()
        if ip and not ip.startswith("127."):
            return ip
    except Exception:
        pass
    try:
        ip = socket.gethostbyname(socket.gethostname())
        if ip:
            return ip
    except Exception:
        pass
    return "127.0.0.1"


# --------------------------------------------------------------------------- #
# mDNS / Bonjour Broadcaster (announces patdrop.local automatically on Wi-Fi)
# --------------------------------------------------------------------------- #
class MDNSBroadcaster:
    def __init__(self):
        self._zc = None
        self._info = None
        self._ip = None
        self._lock = threading.Lock()

    def start(self, ip: str) -> bool:
        with self._lock:
            self._stop_locked()
            if not ip or ip.startswith("127."):
                return False
            try:
                from zeroconf import ServiceInfo, Zeroconf

                self._zc = Zeroconf()
                self._info = ServiceInfo(
                    "_http._tcp.local.",
                    f"PatDrop._http._tcp.local.",
                    addresses=[socket.inet_aton(ip)],
                    port=PORT,
                    properties={"app": "PatDrop", "version": APP_VERSION},
                    server=f"{MDNS_HOST}.",
                )
                self._zc.register_service(self._info, allow_name_change=True)
                self._ip = ip
                log(f"mDNS active: http://{MDNS_HOST}:{PORT} -> {ip}")
                return True
            except Exception as e:
                log(f"mDNS notice (fallback to IP works fine): {e}")
                self._stop_locked()
                return False

    def update_ip(self, ip: str) -> None:
        if ip != self._ip:
            self.start(ip)

    def _stop_locked(self) -> None:
        if self._zc is not None:
            try:
                if self._info is not None:
                    self._zc.unregister_service(self._info)
            except Exception:
                pass
            try:
                self._zc.close()
            except Exception:
                pass
        self._zc = None
        self._info = None
        self._ip = None

    def stop(self) -> None:
        with self._lock:
            self._stop_locked()


mdns = MDNSBroadcaster()


# --------------------------------------------------------------------------- #
# Outbox: Files to send to phone (PC -> Phone)
# --------------------------------------------------------------------------- #
OUTBOX_LOCK = threading.Lock()
outbox_files: dict = {}
outbox_seq: int = 0
active_devices: dict = {}


def _persist_outbox() -> None:
    paths = [item["path"] for item in outbox_files.values() if os.path.isfile(item["path"])]
    save_settings(outbox=paths)


def outbox_add(paths) -> list:
    global outbox_seq
    added = []
    with OUTBOX_LOCK:
        known = {item["path"]: fid for fid, item in outbox_files.items()}
        for p in paths:
            ap = os.path.abspath(p)
            if not os.path.isfile(ap):
                continue
            fid = known[ap] if ap in known else uuid.uuid4().hex[:8]
            outbox_seq += 1
            item = {
                "id": fid,
                "path": ap,
                "name": os.path.basename(ap),
                "size": os.path.getsize(ap),
                "seq": outbox_seq,
            }
            outbox_files[fid] = item
            known[ap] = fid
            added.append(item)
        _persist_outbox()
    return added


def outbox_remove(fid: str) -> None:
    with OUTBOX_LOCK:
        if fid in outbox_files:
            del outbox_files[fid]
            _persist_outbox()


def outbox_clear() -> None:
    with OUTBOX_LOCK:
        outbox_files.clear()
        _persist_outbox()


def outbox_list() -> list:
    with OUTBOX_LOCK:
        stale = [fid for fid, it in outbox_files.items() if not os.path.isfile(it["path"])]
        for fid in stale:
            del outbox_files[fid]
        if stale:
            _persist_outbox()
        return list(outbox_files.values())


for _p in _init_settings.get("outbox", []):
    if isinstance(_p, str) and os.path.isfile(_p):
        outbox_add([_p])


# --------------------------------------------------------------------------- #
# Flask Server & Handlers
# --------------------------------------------------------------------------- #
flask_app = Flask(__name__)


def is_valid_url(url: str) -> bool:
    try:
        p = urlparse(url)
        return p.scheme in ("http", "https") and bool(p.netloc)
    except Exception:
        return False


URL_RE = re.compile(r"https?://[^\s<>\"']+", re.IGNORECASE)
TEXT_EXTS = (".txt", ".url", ".webloc", ".text", "")
MAX_TEXT_BYTES = 8192


def extract_url(text: str):
    m = URL_RE.search(text or "")
    if not m:
        return None
    url = m.group(0).rstrip(").,;]}>")
    return url if is_valid_url(url) else None


def url_from_text_upload(file_storage):
    name = (file_storage.filename or "").lower()
    ext = os.path.splitext(name)[1]
    mime = (file_storage.mimetype or "").lower()
    if not (mime.startswith("text/") or ext in TEXT_EXTS):
        return None
    stream = file_storage.stream
    try:
        head = stream.read(MAX_TEXT_BYTES + 1)
        stream.seek(0)
    except Exception:
        return None
    if len(head) > MAX_TEXT_BYTES or b"\x00" in head:
        return None
    try:
        text = head.decode("utf-8-sig")
    except UnicodeDecodeError:
        try:
            text = head.decode("utf-16")
        except Exception:
            return None
    return extract_url(text)


def unique_path(directory: str, filename: str) -> str:
    base, ext = os.path.splitext(filename)
    candidate = os.path.join(directory, filename)
    n = 1
    while os.path.exists(candidate):
        candidate = os.path.join(directory, f"{base} ({n}){ext}")
        n += 1
    return candidate


def save_uploaded_file(file_storage) -> str:
    target = download_dir.get()
    os.makedirs(target, exist_ok=True)
    original = file_storage.filename or ""
    name = secure_filename(original) or f"upload_{datetime.now():%Y%m%d_%H%M%S}"
    path = unique_path(target, name)
    file_storage.save(path)
    return path


@flask_app.route("/", methods=["GET"])
def index_route():
    page = PHONE_HTML_TEMPLATE.replace("__LANG__", current_lang).replace("__SHORTCUT_URL__", SHORTCUT_URL)
    return Response(page, mimetype="text/html; charset=utf-8")


@flask_app.route("/logo.png", methods=["GET"])
def logo_png_route():
    img = make_logo(128)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return Response(buf.getvalue(), mimetype="image/png")


@flask_app.route("/nosleep.mp4", methods=["GET"])
def nosleep_route():
    return Response(NOSLEEP_MP4_BYTES, mimetype="video/mp4")


@flask_app.route("/api/poll", methods=["GET"])
def poll_route():
    dev = request.args.get("device", "unknown")
    now = time.time()
    active_devices[dev] = now
    stale = [d for d, t in active_devices.items() if now - t > 8]
    for d in stale:
        active_devices.pop(d, None)

    items = outbox_list()
    files_payload = [
        {"id": it["id"], "name": it["name"], "size": it["size"], "seq": it["seq"], "path": f"/files/{it['id']}"}
        for it in items
    ]
    return jsonify({"seq": outbox_seq, "files": files_payload, "devices": len(active_devices)})


@flask_app.route("/files/<fid>", methods=["GET"])
def download_file_route(fid):
    with OUTBOX_LOCK:
        item = outbox_files.get(fid)
    if not item or not os.path.isfile(item["path"]):
        return jsonify({"status": "error", "error": "File not found"}), 404
    log(f"Sending to phone: {item['name']} ({human_size(item['size'])})")
    return send_file(item["path"], as_attachment=True, download_name=item["name"], conditional=True)


@flask_app.route("/latest", methods=["GET"])
def latest_file_route():
    items = outbox_list()
    if not items:
        return jsonify({"status": "error", "error": "No files available"}), 404
    latest = items[-1]
    log(f"Sending latest file to phone: {latest['name']}")
    return send_file(latest["path"], as_attachment=True, download_name=latest["name"], conditional=True)


@flask_app.route("/outbox/add", methods=["POST"])
def outbox_add_route():
    if request.remote_addr not in ("127.0.0.1", "::1"):
        return jsonify({"status": "error", "error": "Local only"}), 403
    data = request.get_json(silent=True) or {}
    paths = data.get("paths") or []
    added = outbox_add([p for p in paths if isinstance(p, str)])
    for it in added:
        log(f"Ready for phone: {it['name']} ({human_size(it['size'])})")
    return jsonify({"status": "added", "count": len(added)})


@flask_app.route("/ui/show", methods=["POST"])
def ui_show_route():
    if request.remote_addr not in ("127.0.0.1", "::1"):
        return jsonify({"status": "error", "error": "Local only"}), 403
    ui_commands.put("show")
    return jsonify({"status": "ok"})


@flask_app.route("/ui/quit", methods=["POST"])
def ui_quit_route():
    if request.remote_addr not in ("127.0.0.1", "::1"):
        return jsonify({"status": "error", "error": "Local only"}), 403
    ui_commands.put("quit")
    return jsonify({"status": "ok"})


@flask_app.route("/download", methods=["POST"])
def download_route():
    try:
        uploads = [f for f in request.files.values() if f and f.filename]
        if not uploads and request.files:
            uploads = list(request.files.values())
        if uploads:
            for f in uploads:
                link = url_from_text_upload(f)
                if link:
                    url_queue.put(link)
                    log(f"Incoming link queued: {link}")
                    return jsonify({"status": "queued"}), 200
            saved = []
            for f in uploads:
                try:
                    path = save_uploaded_file(f)
                    saved.append(os.path.basename(path))
                    log(f"File received from phone & saved: {path}")
                except Exception as e:
                    log(f"Error: could not save file '{f.filename}': {e}")
                    return jsonify({"status": "error", "error": "Could not save file"}), 500
            return jsonify({"status": "saved", "files": saved}), 200

        url = request.form.get("url")
        if url is None:
            data = request.get_json(silent=True)
            url = data.get("url") if isinstance(data, dict) else None
        if not isinstance(url, str) or not url.strip():
            log("Rejected request: no file or 'url' found.")
            return jsonify({"status": "error", "error": "File or 'url' required"}), 400
        url = extract_url(url) or url.strip()
        if not is_valid_url(url):
            log(f"Rejected request: invalid URL: {url}")
            return jsonify({"status": "error", "error": "Invalid URL"}), 400

        url_queue.put(url)
        log(f"Incoming link queued: {url}")
        return jsonify({"status": "queued"}), 200
    except Exception as e:
        log(f"Server error: {e}")
        return jsonify({"status": "error", "error": "Internal server error"}), 500


class ServerThread(threading.Thread):
    def __init__(self):
        super().__init__(daemon=True, name="flask-server")
        self.server = None

    def run(self):
        try:
            self.server = make_server(HOST, PORT, flask_app, threaded=True)
            server_status["ok"] = True
            server_status["error"] = ""
            log(f"Server listening on {HOST}:{PORT}")
            self.server.serve_forever()
        except OSError as e:
            server_status["ok"] = False
            server_status["error"] = str(e)
            log(f"ERROR: Could not bind port {PORT}: {e}")
        except Exception as e:
            server_status["ok"] = False
            server_status["error"] = str(e)
            log(f"ERROR: Server crashed: {e}")

    def stop(self):
        if self.server is not None:
            self.server.shutdown()


# --------------------------------------------------------------------------- #
# X / Twitter Fallback Downloader (photos & GIFs)
# --------------------------------------------------------------------------- #
TWEET_RE = re.compile(
    r"https?://(?:www\.|mobile\.)?(?:twitter|x|fxtwitter|vxtwitter)\.com/([^/]+)/status/(\d+)(?:/(?:photo|video)/(\d+))?",
    re.I,
)
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"


def is_twitter_url(url: str) -> bool:
    return bool(TWEET_RE.match(url))


def _http_get(url: str, timeout: int = 30) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def _fetch_tweet_json(tweet_id: str) -> dict:
    approx = (int(tweet_id) / 1e15) * math.pi
    tokens = [re.sub(r"(0+|\.)", "", f"{approx:.12f}"), "a", "!"]
    last = None
    for tok in tokens:
        try:
            url = f"https://cdn.syndication.twimg.com/tweet-result?id={tweet_id}&lang=en&token={tok}"
            data = json.loads(_http_get(url).decode("utf-8"))
            if data and (data.get("mediaDetails") or data.get("photos") or data.get("video")):
                return data
            last = data
        except Exception as e:
            last = e
    raise RuntimeError(f"Could not read tweet media ({last})")


def _download_file(url: str, path: str) -> None:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as r, open(path, "wb") as f:
        while True:
            if stop_event.is_set():
                raise yt_dlp.utils.DownloadCancelled("Application closing")
            chunk = r.read(1024 * 256)
            if not chunk:
                break
            f.write(chunk)


def download_tweet_media(url: str, target: str) -> list:
    m = TWEET_RE.match(url)
    user, tweet_id, index = m.group(1), m.group(2), m.group(3)
    data = _fetch_tweet_json(tweet_id)
    media = data.get("mediaDetails") or []
    if not media:
        raise RuntimeError("No downloadable photo or video found in this post.")
    if index and 1 <= int(index) <= len(media):
        picks = [(int(index), media[int(index) - 1])]
    else:
        picks = list(enumerate(media, 1))
    os.makedirs(target, exist_ok=True)
    saved = []
    for n, item in picks:
        if item.get("type") in ("video", "animated_gif"):
            variants = [
                v for v in item.get("video_info", {}).get("variants", []) if v.get("content_type") == "video/mp4"
            ]
            if not variants:
                continue
            best = max(variants, key=lambda v: v.get("bitrate", 0))
            src, ext = best["url"], ".mp4"
        else:
            base = item["media_url_https"]
            ext = os.path.splitext(base.split("?")[0])[1] or ".jpg"
            src = f"{base.split('?')[0]}?format={ext.lstrip('.')}&name=orig"
        path = unique_path(target, f"{user}_{tweet_id}_{n}{ext}")
        log(f"Downloading media {n}/{len(media)} -> {os.path.basename(path)}")
        _download_file(src, path)
        saved.append(path)
    if not saved:
        raise RuntimeError("No downloadable media found in this post.")
    return saved


# --------------------------------------------------------------------------- #
# yt-dlp Worker
# --------------------------------------------------------------------------- #
class YDLLogger:
    def debug(self, msg):
        if not msg.startswith("[debug]") and not msg.startswith("[download]"):
            log(msg)

    def info(self, msg):
        pass

    def warning(self, msg):
        log(f"Warning: {msg}")

    def error(self, msg):
        log(f"Error: {msg}")


class DownloadWorker(threading.Thread):
    def __init__(self):
        super().__init__(daemon=True, name="download-worker")
        self._last_report = 0.0

    def _progress_hook(self, d):
        if stop_event.is_set():
            raise yt_dlp.utils.DownloadCancelled("Application closing")

        status = d.get("status")
        name = os.path.basename(d.get("filename", "") or "")
        if status == "downloading":
            now = time.monotonic()
            if now - self._last_report < 1.0:
                return
            self._last_report = now
            done = d.get("downloaded_bytes") or 0
            total = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
            pct = f"{done * 100 / total:5.1f}%" if total else "?"
            speed = d.get("speed")
            speed_s = f"{speed / 1048576:.2f} MB/s" if speed else "-"
            eta = d.get("eta")
            eta_s = f"{int(eta) // 60:02d}:{int(eta) % 60:02d}" if eta is not None else "--:--"
            log(f"Downloading... {pct} @ {speed_s} (ETA: {eta_s})  [{name}]")
        elif status == "finished":
            log(f"Finished downloading: {name} (post-processing)")

    @staticmethod
    def _ffmpeg_path():
        found = shutil.which("ffmpeg")
        if found:
            return found
        try:
            import imageio_ffmpeg
            return imageio_ffmpeg.get_ffmpeg_exe()
        except Exception:
            return None

    def _download(self, url: str):
        target = download_dir.get()
        os.makedirs(target, exist_ok=True)
        opts = {
            "format": "bv*+ba/b",
            "format_sort": ["res", "fps", "vcodec:h264", "acodec:aac", "br"],
            "merge_output_format": "mp4",
            "outtmpl": os.path.join(target, "%(title)s.%(ext)s"),
            "noplaylist": True,
            "windowsfilenames": IS_WIN,
            "retries": 5,
            "fragment_retries": 5,
            "concurrent_fragment_downloads": 16,
            "http_chunk_size": 10 * 1024 * 1024,
            "socket_timeout": 20,
            "color": "never",
            "quiet": True,
            "no_warnings": False,
            "noprogress": True,
            "logger": YDLLogger(),
            "progress_hooks": [self._progress_hook],
        }
        ffmpeg = self._ffmpeg_path()
        if ffmpeg:
            opts["ffmpeg_location"] = ffmpeg
        else:
            log("Warning: ffmpeg not found - max quality merging may be limited.")

        host = (urlparse(url).hostname or "").lower()
        if "youtube.com" not in host and "youtu.be" not in host:
            try:
                from yt_dlp.networking.impersonate import ImpersonateTarget
                opts["impersonate"] = ImpersonateTarget("chrome")
            except Exception:
                pass

        log(f"Starting download: {url}\n    -> Saving to: {target}")
        with yt_dlp.YoutubeDL(opts) as ydl:
            ydl.download([url])
        log(f"Done: {url}")

    def run(self):
        while not stop_event.is_set():
            try:
                url = url_queue.get(timeout=0.5)
            except queue.Empty:
                continue
            try:
                self._download(url)
            except yt_dlp.utils.DownloadCancelled:
                log("Download cancelled.")
            except yt_dlp.utils.DownloadError as e:
                if is_twitter_url(url):
                    try:
                        log("No video stream found - trying X photo/GIF media fallback...")
                        for path in download_tweet_media(url, download_dir.get()):
                            log(f"Done: {path}")
                        continue
                    except Exception as e2:
                        log(f"Error: media fallback failed: {e2}")
                log(f"Download failed (invalid link or unsupported media): {e}")
            except OSError as e:
                log(f"File system error: {e}")
            except Exception as e:
                log(f"Unexpected error: {type(e).__name__}: {e}")
            finally:
                url_queue.task_done()


# --------------------------------------------------------------------------- #
# Cross-Platform OS Integration (Startup, Open Folder, Single Instance)
# --------------------------------------------------------------------------- #
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
MAC_PLIST = os.path.join(os.path.expanduser("~"), "Library", "LaunchAgents", "com.patdrop.app.plist")


def startup_command_parts() -> list:
    if getattr(sys, "frozen", False):
        return [sys.executable, "--minimized"]
    if IS_WIN:
        pyw = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
        interp = pyw if os.path.exists(pyw) else sys.executable
        return [interp, os.path.abspath(__file__), "--minimized"]
    return [sys.executable, os.path.abspath(__file__), "--minimized"]


def is_startup_enabled() -> bool:
    if IS_WIN:
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as k:
                winreg.QueryValueEx(k, APP_NAME)
                return True
        except Exception:
            return False
    if IS_MAC:
        return os.path.exists(MAC_PLIST)
    return False


def set_startup(enabled: bool) -> bool:
    if IS_WIN:
        try:
            import winreg
            parts = startup_command_parts()
            cmd = " ".join(f'"{p}"' if not p.startswith("--") else p for p in parts)
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as k:
                if enabled:
                    winreg.SetValueEx(k, APP_NAME, 0, winreg.REG_SZ, cmd)
                else:
                    try:
                        winreg.DeleteValue(k, APP_NAME)
                    except FileNotFoundError:
                        pass
            return True
        except Exception as e:
            log(f"Error: could not update Windows startup: {e}")
            return False
    if IS_MAC:
        try:
            if enabled:
                os.makedirs(os.path.dirname(MAC_PLIST), exist_ok=True)
                args_xml = "\n".join(f"        <string>{p}</string>" for p in startup_command_parts())
                plist = (
                    '<?xml version="1.0" encoding="UTF-8"?>\n'
                    '<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" '
                    '"http://www.apple.com/DTDs/PropertyList-1.0.dtd">\n'
                    '<plist version="1.0"><dict>\n'
                    '    <key>Label</key><string>com.patdrop.app</string>\n'
                    '    <key>ProgramArguments</key><array>\n'
                    f'{args_xml}\n'
                    '    </array>\n'
                    '    <key>RunAtLoad</key><true/>\n'
                    '</dict></plist>\n'
                )
                with open(MAC_PLIST, "w", encoding="utf-8") as f:
                    f.write(plist)
            else:
                if os.path.exists(MAC_PLIST):
                    os.remove(MAC_PLIST)
            return True
        except Exception as e:
            log(f"Error: could not update macOS LaunchAgent: {e}")
            return False
    return False


def open_path_in_os(path: str) -> None:
    os.makedirs(path, exist_ok=True)
    if IS_WIN:
        os.startfile(path)
    elif IS_MAC:
        subprocess.Popen(["open", path])
    else:
        subprocess.Popen(["xdg-open", path])


# --------------------------------------------------------------------------- #
# Logo & QR Rendering
# --------------------------------------------------------------------------- #
def make_logo(size: int = 256) -> Image.Image:
    S = 4
    s = size * S
    h = Image.linear_gradient("L").resize((s, s))
    v = h.rotate(90)
    diag = ImageChops.add(h, v, scale=2)
    bg = ImageOps.colorize(diag, black=(67, 56, 202), white=(244, 63, 150), mid=(147, 51, 234)).convert("RGBA")

    mask = Image.new("L", (s, s), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, s - 1, s - 1), radius=int(s * 0.225), fill=255)
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    img.paste(bg, (0, 0), mask)

    gloss = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    ImageDraw.Draw(gloss).ellipse((-s * 0.25, -s * 0.75, s * 1.25, s * 0.55), fill=(255, 255, 255, 38))
    gloss.putalpha(ImageChops.multiply(gloss.getchannel("A"), mask))
    img = Image.alpha_composite(img, gloss)

    def ell(d, cx, cy, rx, ry, fill=255):
        d.ellipse((s * (cx - rx), s * (cy - ry), s * (cx + rx), s * (cy + ry)), fill=fill)

    paw = Image.new("L", (s, s), 0)
    pd = ImageDraw.Draw(paw)
    ell(pd, 0.225, 0.445, 0.075, 0.10)
    ell(pd, 0.775, 0.445, 0.075, 0.10)
    ell(pd, 0.385, 0.285, 0.085, 0.115)
    ell(pd, 0.615, 0.285, 0.085, 0.115)
    ell(pd, 0.50, 0.675, 0.255, 0.215)
    ell(pd, 0.345, 0.60, 0.10, 0.09)
    ell(pd, 0.655, 0.60, 0.10, 0.09)

    shadow = Image.new("RGBA", (s, s), (30, 10, 70, 0))
    shadow.putalpha(paw.point(lambda x: int(x * 0.38)))
    shadow = shadow.transform(shadow.size, Image.AFFINE, (1, 0, 0, 0, 1, -s * 0.018))
    shadow = shadow.filter(ImageFilter.GaussianBlur(s * 0.022))
    img = Image.alpha_composite(img, shadow)

    tint = ImageOps.colorize(
        Image.linear_gradient("L").resize((s, s)), black=(255, 255, 255), white=(236, 226, 255)
    ).convert("RGBA")
    tint.putalpha(paw)
    img = Image.alpha_composite(img, tint)

    arrow = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    ad = ImageDraw.Draw(arrow)
    col = (109, 40, 217, 255)
    cx = s / 2
    ad.rounded_rectangle((cx - s * 0.04, s * 0.535, cx + s * 0.04, s * 0.68), radius=int(s * 0.02), fill=col)
    ad.polygon([(cx - s * 0.125, s * 0.655), (cx + s * 0.125, s * 0.655), (cx, s * 0.795)], fill=col)
    img = Image.alpha_composite(img, arrow)

    img.putalpha(ImageChops.multiply(img.getchannel("A"), mask))
    return img.resize((size, size), Image.LANCZOS)


def make_qr_image(url: str, size: int = 168) -> Image.Image:
    qr = qrcode.QRCode(box_size=6, border=2, error_correction=qrcode.constants.ERROR_CORRECT_M)
    qr.add_data(url)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#11131a", back_color="#ffffff").convert("RGBA")
    mask = Image.new("L", img.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, img.size[0] - 1, img.size[1] - 1), radius=16, fill=255)
    rounded = Image.new("RGBA", img.size, (0, 0, 0, 0))
    rounded.paste(img, (0, 0), mask)
    return rounded.resize((size, size), Image.LANCZOS)


# --------------------------------------------------------------------------- #
# GUI Application (v3.1 Modern 2-Column Dashboard)
# --------------------------------------------------------------------------- #
ACCENT = "#6366f1"
ACCENT_HOVER = "#4f46e5"
PINK = "#ec4899"
PINK_HOVER = "#db2777"
BG = "#0c0e14"
CARD = "#141822"
CARD2 = "#1c2130"
BORDER = "#252b3d"
MUTED = "#8b93a7"

_AppBase = ctk.CTk
if HAS_DND:
    class _AppBase(ctk.CTk, TkinterDnD.DnDWrapper):
        pass


class App(_AppBase):
    def __init__(self):
        super().__init__()
        if HAS_DND:
            try:
                self.TkdndVersion = TkinterDnD._require(self)
            except Exception:
                self.TkdndVersion = None
        else:
            self.TkdndVersion = None

        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        self.title(f"PatDrop v{APP_VERSION}")
        self.geometry("820x580")
        self.minsize(740, 520)
        self.configure(fg_color=BG)

        self.my_ip = local_ip()
        self.phone_url = f"http://{self.my_ip}:{PORT}"
        self._shortcut_modal = None
        self._latest_version = None
        self._mono_font = "Menlo" if IS_MAC else "Consolas"

        # Window icon & logo
        self._logo_pil = make_logo(256)
        self.logo_img = ctk.CTkImage(self._logo_pil, size=(38, 38))
        try:
            os.makedirs(SETTINGS_DIR, exist_ok=True)
            if IS_WIN:
                ico = os.path.join(SETTINGS_DIR, "patdrop.ico")
                self._logo_pil.save(ico, sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
                self.iconbitmap(ico)
            else:
                self._tk_icon = ImageTk.PhotoImage(self._logo_pil.resize((64, 64), Image.LANCZOS))
                self.iconphoto(True, self._tk_icon)
        except Exception:
            pass

        self._build_header()
        self._build_dashboard()
        self._build_statusbar()
        self.apply_language()

        # Background services
        self.server_thread = ServerThread()
        self.worker_thread = DownloadWorker()
        self.server_thread.start()
        self.worker_thread.start()
        threading.Thread(target=mdns.start, args=(self.my_ip,), daemon=True).start()
        threading.Thread(target=self._check_for_updates, daemon=True).start()

        log(f"PatDrop v{APP_VERSION} started. Address: {self.phone_url}  (or http://{MDNS_HOST}:{PORT})")
        self.after(100, self.drain_log_queue)
        self.after(1000, self.refresh_status)
        self.after(5000, self.check_ip_change)
        self.protocol("WM_DELETE_WINDOW", self.hide_to_tray)
        self.ui_commands = ui_commands
        self.tray = None
        self.start_tray(self._logo_pil)
        self.after(150, self.poll_ui_commands)
        if "--minimized" in sys.argv:
            self.after(50, self.withdraw)

    def tr(self, key: str, **kw) -> str:
        text = I18N.get(current_lang, I18N["en"]).get(key, key)
        return text.format(**kw) if kw else text

    # ---- Layout
    def _build_header(self):
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=16, pady=(12, 6))

        left = ctk.CTkFrame(header, fg_color="transparent")
        left.pack(side="left")

        ctk.CTkLabel(left, image=self.logo_img, text="").pack(side="left")
        titles = ctk.CTkFrame(left, fg_color="transparent")
        titles.pack(side="left", padx=(10, 0))

        title_row = ctk.CTkFrame(titles, fg_color="transparent")
        title_row.pack(anchor="w")
        ctk.CTkLabel(title_row, text="PatDrop", font=ctk.CTkFont(size=20, weight="bold")).pack(side="left")
        ctk.CTkLabel(
            title_row, text=f"v{APP_VERSION}", corner_radius=6, fg_color=CARD2,
            text_color="#a5b4fc", font=ctk.CTkFont(size=10, weight="bold"), padx=6, pady=1,
        ).pack(side="left", padx=(8, 0), pady=(2, 0))

        self.subtitle_lbl = ctk.CTkLabel(titles, text="", font=ctk.CTkFont(size=11), text_color=MUTED)
        self.subtitle_lbl.pack(anchor="w")

        right_box = ctk.CTkFrame(header, fg_color="transparent")
        right_box.pack(side="right")

        self.update_btn = ctk.CTkButton(
            right_box, text="", height=30, width=112, corner_radius=10,
            fg_color="#16a34a", hover_color="#15803d", font=ctk.CTkFont(size=11, weight="bold"),
            command=lambda: webbrowser.open(RELEASES_URL),
        )
        # Shown only when a newer GitHub release is detected

        self.shortcut_btn = ctk.CTkButton(
            right_box, text="", height=30, width=136, corner_radius=10,
            fg_color=PINK, hover_color=PINK_HOVER, font=ctk.CTkFont(size=11, weight="bold"),
            command=self.open_shortcut_modal,
        )
        self.shortcut_btn.pack(side="left", padx=(0, 8))

        self.lang_switch = ctk.CTkSegmentedButton(
            right_box,
            values=["EN", "TR"],
            width=76,
            height=30,
            corner_radius=10,
            fg_color=CARD2,
            selected_color=ACCENT,
            selected_hover_color=ACCENT_HOVER,
            unselected_color=CARD2,
            unselected_hover_color="#2a3042",
            font=ctk.CTkFont(size=11, weight="bold"),
            command=self.on_lang_change,
        )
        self.lang_switch.set(current_lang.upper())
        self.lang_switch.pack(side="left", padx=(0, 8))

        self.phone_badge = ctk.CTkLabel(
            right_box, text="", corner_radius=10, fg_color=CARD2,
            text_color=MUTED, font=ctk.CTkFont(size=11, weight="bold"), padx=10, pady=5,
        )
        self.phone_badge.pack(side="left", padx=(0, 6))

        self.server_badge = ctk.CTkLabel(
            right_box, text="", corner_radius=10, fg_color=CARD2,
            text_color="#4ade80", font=ctk.CTkFont(size=11, weight="bold"), padx=10, pady=5,
        )
        self.server_badge.pack(side="left")

    def _build_dashboard(self):
        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=16, pady=(2, 4))
        body.grid_columnconfigure(0, weight=0, minsize=244)
        body.grid_columnconfigure(1, weight=1)
        body.grid_rowconfigure(0, weight=1)

        # ---- Left Sidebar: Connect Phone + Download Folder & Startup
        sidebar = ctk.CTkFrame(body, fg_color=CARD, corner_radius=14, border_width=1, border_color=BORDER)
        sidebar.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        sidebar.grid_propagate(False)
        sidebar.configure(width=244)

        self.connect_hdr_lbl = ctk.CTkLabel(
            sidebar, text="", font=ctk.CTkFont(size=13, weight="bold"), text_color="#e2e8f0"
        )
        self.connect_hdr_lbl.pack(anchor="w", padx=14, pady=(12, 2))

        self.scan_lbl = ctk.CTkLabel(sidebar, text="", font=ctk.CTkFont(size=11), text_color=MUTED)
        self.scan_lbl.pack(anchor="w", padx=14, pady=(0, 8))

        qr_wrap = ctk.CTkFrame(sidebar, fg_color="#ffffff", corner_radius=12)
        qr_wrap.pack(pady=(0, 8))
        qr_raw = make_qr_image(self.phone_url, size=168)
        self.qr_img = ctk.CTkImage(light_image=qr_raw, dark_image=qr_raw, size=(168, 168))
        self.qr_label = ctk.CTkLabel(qr_wrap, image=self.qr_img, text="")
        self.qr_label.pack(padx=5, pady=5)

        self.ip_lbl = ctk.CTkLabel(
            sidebar, text=self.phone_url, font=ctk.CTkFont(family=self._mono_font, size=11, weight="bold"),
            text_color="#93c5fd",
        )
        self.ip_lbl.pack(pady=(0, 4))

        self.copy_btn = ctk.CTkButton(
            sidebar, text="", width=180, height=28, corner_radius=8,
            fg_color=CARD2, hover_color="#2a3146", border_width=1, border_color=BORDER,
            font=ctk.CTkFont(size=11, weight="bold"), command=self.copy_address,
        )
        self.copy_btn.pack(pady=(0, 10))

        # Divider
        ctk.CTkFrame(sidebar, height=1, fg_color=BORDER).pack(fill="x", padx=14, pady=(2, 10))

        # Download Folder section inside sidebar
        self.folder_hdr_lbl = ctk.CTkLabel(
            sidebar, text="", font=ctk.CTkFont(size=12, weight="bold"), text_color="#e2e8f0"
        )
        self.folder_hdr_lbl.pack(anchor="w", padx=14, pady=(0, 2))

        self.dir_label = ctk.CTkLabel(
            sidebar, text=self._short_path(download_dir.get()), anchor="w", justify="left",
            wraplength=216, text_color="#93c5fd", font=ctk.CTkFont(size=10),
        )
        self.dir_label.pack(anchor="w", padx=14, pady=(0, 8))

        dir_btns = ctk.CTkFrame(sidebar, fg_color="transparent")
        dir_btns.pack(fill="x", padx=14, pady=(0, 10))
        dir_btns.grid_columnconfigure(0, weight=1)
        dir_btns.grid_columnconfigure(1, weight=1)

        self.change_dir_btn = ctk.CTkButton(
            dir_btns, text="", height=28, corner_radius=8,
            fg_color=ACCENT, hover_color=ACCENT_HOVER, font=ctk.CTkFont(size=11, weight="bold"),
            command=self.change_folder,
        )
        self.change_dir_btn.grid(row=0, column=0, sticky="ew", padx=(0, 4))

        self.open_dir_btn = ctk.CTkButton(
            dir_btns, text="", height=28, corner_radius=8,
            fg_color=CARD2, hover_color="#2a3146", border_width=1, border_color=ACCENT,
            font=ctk.CTkFont(size=11, weight="bold"), command=self.open_folder,
        )
        self.open_dir_btn.grid(row=0, column=1, sticky="ew", padx=(4, 0))

        # Auto-start switch pinned neatly at bottom of sidebar
        self.startup_var = ctk.BooleanVar(value=is_startup_enabled())
        self.startup_sw = ctk.CTkSwitch(
            sidebar, text="", variable=self.startup_var, progress_color=ACCENT,
            font=ctk.CTkFont(size=11), command=self.toggle_startup,
        )
        self.startup_sw.pack(anchor="w", padx=14, pady=(4, 12))

        # ---- Right Main Column: Send to Phone (Top) + Activity Log (Bottom)
        right = ctk.CTkFrame(body, fg_color="transparent")
        right.grid(row=0, column=1, sticky="nsew")
        right.grid_columnconfigure(0, weight=1)
        right.grid_rowconfigure(0, weight=0)
        right.grid_rowconfigure(1, weight=1)

        # Top Card: PC -> Phone Drop Zone + Staged Files
        send_card = ctk.CTkFrame(right, fg_color=CARD, corner_radius=14, border_width=1, border_color=BORDER)
        send_card.grid(row=0, column=0, sticky="ew", pady=(0, 10))

        send_hdr = ctk.CTkFrame(send_card, fg_color="transparent")
        send_hdr.pack(fill="x", padx=14, pady=(10, 6))
        self.send_hdr_lbl = ctk.CTkLabel(
            send_hdr, text="", font=ctk.CTkFont(size=13, weight="bold"), text_color="#e2e8f0"
        )
        self.send_hdr_lbl.pack(side="left")

        self.drop_box = ctk.CTkFrame(
            send_card, fg_color="#0f121b", corner_radius=11, border_width=2, border_color="#2f374f"
        )
        self.drop_box.pack(fill="x", padx=14, pady=(0, 8))

        drop_row = ctk.CTkFrame(self.drop_box, fg_color="transparent")
        drop_row.pack(fill="x", padx=14, pady=12)

        drop_text = ctk.CTkFrame(drop_row, fg_color="transparent")
        drop_text.pack(side="left", fill="x", expand=True)
        self.drop_title_lbl = ctk.CTkLabel(
            drop_text, text="", anchor="w", font=ctk.CTkFont(size=13, weight="bold")
        )
        self.drop_title_lbl.pack(anchor="w")
        self.drop_sub_lbl = ctk.CTkLabel(
            drop_text, text="", anchor="w", font=ctk.CTkFont(size=11), text_color=MUTED
        )
        self.drop_sub_lbl.pack(anchor="w", pady=(2, 0))

        self.pick_btn = ctk.CTkButton(
            drop_row, text="", width=118, height=32, corner_radius=9,
            fg_color=ACCENT, hover_color=ACCENT_HOVER, font=ctk.CTkFont(size=11, weight="bold"),
            command=self.add_files,
        )
        self.pick_btn.pack(side="right", padx=(10, 0))

        if getattr(self, "TkdndVersion", None):
            try:
                self.drop_box.drop_target_register(DND_FILES)
                self.drop_box.dnd_bind("<<Drop>>", self.on_drop)
                self.drop_box.dnd_bind("<<DropEnter>>", lambda e: self.drop_box.configure(border_color=PINK))
                self.drop_box.dnd_bind("<<DropLeave>>", lambda e: self.drop_box.configure(border_color="#2f374f"))
            except Exception:
                pass

        list_header = ctk.CTkFrame(send_card, fg_color="transparent")
        list_header.pack(fill="x", padx=14, pady=(0, 3))
        self.staged_label = ctk.CTkLabel(
            list_header, text="", font=ctk.CTkFont(size=11, weight="bold"), text_color=MUTED
        )
        self.staged_label.pack(side="left")

        self.clear_outbox_btn = ctk.CTkButton(
            list_header, text="", width=56, height=22, corner_radius=6,
            fg_color="transparent", hover_color=CARD2, text_color=MUTED,
            font=ctk.CTkFont(size=11), command=self.clear_outbox,
        )
        self.clear_outbox_btn.pack(side="right")

        self.outbox_frame = ctk.CTkScrollableFrame(send_card, height=84, fg_color=CARD2, corner_radius=9)
        self.outbox_frame.pack(fill="x", padx=14, pady=(0, 12))
        self._outbox_snapshot = None

        # Bottom Card: Activity Log (expands cleanly + smooth mouse wheel scroll)
        log_card = ctk.CTkFrame(right, fg_color=CARD, corner_radius=14, border_width=1, border_color=BORDER)
        log_card.grid(row=1, column=0, sticky="nsew")

        log_bar = ctk.CTkFrame(log_card, fg_color="transparent")
        log_bar.pack(fill="x", padx=14, pady=(10, 4))
        self.console_hdr_lbl = ctk.CTkLabel(
            log_bar, text="", font=ctk.CTkFont(size=13, weight="bold"), text_color="#e2e8f0"
        )
        self.console_hdr_lbl.pack(side="left")
        self.clear_console_btn = ctk.CTkButton(
            log_bar, text="", width=58, height=22, corner_radius=6,
            fg_color=CARD2, hover_color="#2a3146", text_color=MUTED,
            font=ctk.CTkFont(size=11), command=self.clear_console,
        )
        self.clear_console_btn.pack(side="right")

        self.console = ctk.CTkTextbox(
            log_card, corner_radius=10, wrap="word", fg_color="#0a0c12",
            border_width=1, border_color=BORDER, font=ctk.CTkFont(family=self._mono_font, size=11),
            activate_scrollbars=True,
        )
        self.console.pack(fill="both", expand=True, padx=14, pady=(0, 12))
        self.console.tag_config("err", foreground="#f87171")
        self.console.tag_config("ok", foreground="#4ade80")
        self.console.tag_config("link", foreground="#60a5fa")
        self.console.tag_config("phone", foreground="#c084fc")
        self.console.configure(state="disabled")

        # Bind mouse-wheel explicitly on CTkTextbox & its inner tk.Text so
        # CTkScrollableFrame's global bind_all cannot hijack wheel scrolling.
        self._bind_console_scroll()

    def _bind_console_scroll(self):
        # On Windows, disabled tk.Text widgets don't receive focus on click, so
        # <MouseWheel> goes to the focused widget instead. Using bind_all with
        # pointer hit-testing makes wheel scrolling work seamlessly on hover.
        self.bind_all("<MouseWheel>", self._on_global_wheel, add="+")
        self.bind_all("<Button-4>", self._on_global_wheel_linux_up, add="+")
        self.bind_all("<Button-5>", self._on_global_wheel_linux_down, add="+")

    def _pointer_over_console(self, event) -> bool:
        try:
            if not self.console.winfo_viewable():
                return False
            rx = self.console.winfo_rootx()
            ry = self.console.winfo_rooty()
            rw = self.console.winfo_width()
            rh = self.console.winfo_height()
            return (rx <= event.x_root <= rx + rw) and (ry <= event.y_root <= ry + rh)
        except Exception:
            return False

    def _scroll_console_units(self, units: int):
        inner = getattr(self.console, "_textbox", None)
        if inner is not None:
            inner.yview_scroll(units, "units")
        return "break"

    def _on_global_wheel_linux_up(self, event):
        if self._pointer_over_console(event):
            return self._scroll_console_units(-3)

    def _on_global_wheel_linux_down(self, event):
        if self._pointer_over_console(event):
            return self._scroll_console_units(3)

    def _on_global_wheel(self, event):
        if not self._pointer_over_console(event):
            return
        delta = getattr(event, "delta", 0)
        if delta == 0:
            return "break"
        if IS_MAC:
            units = int(-1 * delta)
        else:
            steps = int(-1 * (delta / 120))
            if steps == 0:
                steps = -1 if delta > 0 else 1
            units = steps * 3
        return self._scroll_console_units(units)

    def _short_path(self, path: str, max_len: int = 44) -> str:
        if len(path) <= max_len:
            return path
        return "…" + path[-(max_len - 1):]

    def _build_statusbar(self):
        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.pack(fill="x", padx=18, pady=(0, 8))
        self.status = ctk.CTkLabel(bar, text="", anchor="w", text_color=MUTED, font=ctk.CTkFont(size=10))
        self.status.pack(side="left")
        self.wifi_hint_lbl = ctk.CTkLabel(bar, text="", anchor="e", text_color="#64748b", font=ctk.CTkFont(size=10))
        self.wifi_hint_lbl.pack(side="right")

    # ---- Language Switching
    def on_lang_change(self, val: str):
        global current_lang
        current_lang = "tr" if val == "TR" else "en"
        save_settings(lang=current_lang)
        self.apply_language()
        log(f"Language switched to {val}.")

    def apply_language(self):
        self.subtitle_lbl.configure(text=self.tr("subtitle"))
        self.connect_hdr_lbl.configure(text=self.tr("connect_hdr"))
        self.scan_lbl.configure(text=self.tr("scan_qr"))
        self.copy_btn.configure(text=self.tr("copy_addr"))
        self.shortcut_btn.configure(text=self.tr("btn_shortcut"))
        self.send_hdr_lbl.configure(text=self.tr("send_hdr"))
        self.drop_title_lbl.configure(text=self.tr("drop_title"))
        self.drop_sub_lbl.configure(text=self.tr("drop_sub"))
        self.pick_btn.configure(text=self.tr("btn_pick"))
        self.clear_outbox_btn.configure(text=self.tr("clear"))
        self.folder_hdr_lbl.configure(text=self.tr("folder_hdr"))
        self.change_dir_btn.configure(text=self.tr("btn_change_dir"))
        self.open_dir_btn.configure(text=self.tr("btn_open_dir"))
        self.startup_sw.configure(text=self.tr("startup_lbl"))
        self.console_hdr_lbl.configure(text=self.tr("console_hdr"))
        self.clear_console_btn.configure(text=self.tr("clear"))
        self.wifi_hint_lbl.configure(text=self.tr("status_wifi"))
        if self._latest_version:
            self.update_btn.configure(text=self.tr("update_btn", v=self._latest_version))
        self._outbox_snapshot = None
        self.refresh_outbox()

    # ---- Silent GitHub Update Checker
    @staticmethod
    def _parse_version(ver: str) -> tuple:
        nums = re.findall(r"\d+", ver or "")
        return tuple(int(n) for n in nums) if nums else (0,)

    def _check_for_updates(self):
        try:
            req = urllib.request.Request(
                RELEASES_API,
                headers={"User-Agent": f"PatDrop/{APP_VERSION}", "Accept": "application/vnd.github+json"},
            )
            with urllib.request.urlopen(req, timeout=6) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            tag = (data.get("tag_name") or "").lstrip("vV").strip()
            if tag and self._parse_version(tag) > self._parse_version(APP_VERSION):
                self._latest_version = tag
                self.after(0, lambda v=tag: self._show_update_badge(v))
        except Exception:
            pass

    def _show_update_badge(self, version: str):
        try:
            self.update_btn.configure(text=self.tr("update_btn", v=version))
            self.update_btn.pack(side="left", padx=(0, 8), before=self.shortcut_btn)
            log(f"New PatDrop update available: v{version} — click 'Update' to download.")
        except Exception:
            pass

    # ---- 1-Tap iPhone Shortcut QR Modal
    def open_shortcut_modal(self):
        if self._shortcut_modal is not None and self._shortcut_modal.winfo_exists():
            self._shortcut_modal.lift()
            self._shortcut_modal.focus_force()
            return
        win = ctk.CTkToplevel(self)
        self._shortcut_modal = win
        win.title(self.tr("sc_title"))
        win.geometry("430x540")
        win.resizable(False, False)
        win.configure(fg_color=BG)
        win.transient(self)
        win.grab_set()

        ctk.CTkLabel(win, text=self.tr("sc_title"), font=ctk.CTkFont(size=19, weight="bold")).pack(pady=(20, 6))
        ctk.CTkLabel(
            win, text=self.tr("sc_desc"), wraplength=370, text_color="#cbd5e1", font=ctk.CTkFont(size=12)
        ).pack(pady=(0, 14))

        qr_box = ctk.CTkFrame(win, fg_color="#ffffff", corner_radius=14)
        qr_box.pack(pady=(0, 12))
        sc_qr_raw = make_qr_image(SHORTCUT_URL, size=224)
        win._sc_qr_img = ctk.CTkImage(light_image=sc_qr_raw, dark_image=sc_qr_raw, size=(224, 224))
        ctk.CTkLabel(qr_box, image=win._sc_qr_img, text="").pack(padx=6, pady=6)

        ctk.CTkLabel(
            win, text=self.tr("sc_steps"), justify="left", wraplength=370,
            text_color="#e2e8f0", font=ctk.CTkFont(size=12),
        ).pack(padx=24, pady=(0, 8))

        ctk.CTkLabel(
            win, text=self.tr("sc_note"), wraplength=370, text_color="#4ade80",
            font=ctk.CTkFont(size=11, weight="bold"),
        ).pack(padx=24, pady=(0, 14))

        row = ctk.CTkFrame(win, fg_color="transparent")
        row.pack(pady=(0, 16))
        ctk.CTkButton(
            row, text=self.tr("sc_open"), width=116, height=34, corner_radius=9,
            fg_color=ACCENT, hover_color=ACCENT_HOVER, font=ctk.CTkFont(size=12, weight="bold"),
            command=lambda: webbrowser.open(SHORTCUT_URL),
        ).pack(side="left", padx=5)
        sc_copy_btn = ctk.CTkButton(
            row, text=self.tr("sc_copy"), width=116, height=34, corner_radius=9,
            fg_color=CARD2, hover_color="#2a3146", font=ctk.CTkFont(size=12, weight="bold"),
        )
        sc_copy_btn.configure(command=lambda b=sc_copy_btn: self.copy_shortcut_link(b))
        sc_copy_btn.pack(side="left", padx=5)
        ctk.CTkButton(
            row, text=self.tr("sc_close"), width=86, height=34, corner_radius=9,
            fg_color=CARD2, hover_color="#2a3146", font=ctk.CTkFont(size=12),
            command=win.destroy,
        ).pack(side="left", padx=5)

    def copy_shortcut_link(self, btn=None):
        self.clipboard_clear()
        self.clipboard_append(SHORTCUT_URL)
        log("iPhone Shortcut link copied to clipboard.")
        if btn is not None and btn.winfo_exists():
            btn.configure(text=self.tr("copied"))
            self.after(1500, lambda: btn.winfo_exists() and btn.configure(text=self.tr("sc_copy")))

    # ---- Live IP Auto-Detection
    def check_ip_change(self):
        new_ip = local_ip()
        if new_ip != self.my_ip:
            self.my_ip = new_ip
            self.phone_url = f"http://{self.my_ip}:{PORT}"
            qr_raw = make_qr_image(self.phone_url, size=168)
            self.qr_img = ctk.CTkImage(light_image=qr_raw, dark_image=qr_raw, size=(168, 168))
            self.qr_label.configure(image=self.qr_img)
            self.ip_lbl.configure(text=self.phone_url)
            threading.Thread(target=mdns.update_ip, args=(new_ip,), daemon=True).start()
            log(f"Network changed — updated address: {self.phone_url}")
        self.after(5000, self.check_ip_change)

    # ---- Event Handlers & Actions
    def on_drop(self, event):
        try:
            self.drop_box.configure(border_color="#2f374f")
            paths = self.tk.splitlist(event.data)
            added = outbox_add(paths)
            for it in added:
                log(f"Ready for phone: {it['name']} ({human_size(it['size'])})")
            self.refresh_outbox()
        except Exception as e:
            log(f"Drag & drop error: {e}")

    def add_files(self):
        paths = filedialog.askopenfilenames(title=self.tr("pick_files_title"))
        if paths:
            added = outbox_add(paths)
            for it in added:
                log(f"Ready for phone: {it['name']} ({human_size(it['size'])})")
            self.refresh_outbox()

    def remove_outbox_file(self, fid):
        outbox_remove(fid)
        self.refresh_outbox()

    def clear_outbox(self):
        outbox_clear()
        self.refresh_outbox()

    def refresh_outbox(self):
        items = outbox_list()
        snap = (current_lang, tuple(it["id"] for it in items))
        self.staged_label.configure(text=self.tr("staged_hdr", n=len(items)))
        if snap == self._outbox_snapshot:
            return
        self._outbox_snapshot = snap
        for w in self.outbox_frame.winfo_children():
            w.destroy()
        if not items:
            ctk.CTkLabel(
                self.outbox_frame, text=self.tr("no_staged"), text_color=MUTED, font=ctk.CTkFont(size=11)
            ).pack(anchor="w", padx=6, pady=6)
            return
        for it in reversed(items):
            row = ctk.CTkFrame(self.outbox_frame, fg_color="transparent")
            row.pack(fill="x", pady=1)
            ctk.CTkLabel(
                row, text=f"📄 {it['name']}   ({human_size(it['size'])})", anchor="w", font=ctk.CTkFont(size=11)
            ).pack(side="left", fill="x", expand=True, padx=4)
            ctk.CTkButton(
                row, text="✕", width=24, height=20, corner_radius=6, fg_color="transparent",
                hover_color="#7f1d1d", text_color="#f87171", font=ctk.CTkFont(size=11, weight="bold"),
                command=lambda f=it["id"]: self.remove_outbox_file(f),
            ).pack(side="right")

    def copy_address(self):
        self.clipboard_clear()
        self.clipboard_append(self.phone_url)
        log(f"Address copied: {self.phone_url}")
        self.copy_btn.configure(text=self.tr("copied"))
        self.after(1500, lambda: self.copy_btn.configure(text=self.tr("copy_addr")))

    def change_folder(self):
        path = filedialog.askdirectory(initialdir=download_dir.get(), title=self.tr("pick_dir_title"))
        if path:
            path = os.path.normpath(path)
            download_dir.set(path)
            save_settings(download_dir=path)
            self.dir_label.configure(text=self._short_path(path))
            log(f"Download folder changed: {path}")

    def open_folder(self):
        try:
            open_path_in_os(download_dir.get())
        except Exception as e:
            log(f"Error: could not open folder: {e}")

    def toggle_startup(self):
        want = self.startup_var.get()
        if set_startup(want):
            log("Auto-start " + ("ENABLED." if want else "DISABLED."))
        else:
            self.startup_var.set(not want)

    def clear_console(self):
        self.console.configure(state="normal")
        self.console.delete("1.0", "end")
        self.console.configure(state="disabled")

    def refresh_status(self):
        now = time.time()
        connected = sum(1 for t in active_devices.values() if now - t <= 8)
        if connected > 0:
            self.phone_badge.configure(text=self.tr("phone_conn", n=connected), text_color="#4ade80")
        else:
            self.phone_badge.configure(text=self.tr("phone_wait"), text_color=MUTED)

        if server_status["ok"]:
            self.server_badge.configure(text=self.tr("server_ok", port=PORT), text_color="#4ade80")
        else:
            self.server_badge.configure(text=self.tr("server_err", port=PORT), text_color="#f87171")

        self.status.configure(
            text=self.tr(
                "status_bar",
                q=url_queue.qsize(),
                o=len(outbox_list()),
                p=self.tr("status_conn") if connected > 0 else self.tr("status_wait"),
                mdns=MDNS_HOST,
                port=PORT,
            )
        )
        self.refresh_outbox()
        self.after(1000, self.refresh_status)

    def append_console(self, text: str):
        low = text.lower()
        tag = None
        if "error" in low or "failed" in low or "rejected" in low or "hata" in low:
            tag = "err"
        elif "done" in low or "finished" in low or "started" in low or "saved" in low or "mdns active" in low:
            tag = "ok"
        elif "link" in low or "url" in low:
            tag = "link"
        elif "phone" in low or "telefon" in low:
            tag = "phone"
        self.console.configure(state="normal")
        self.console.insert("end", text + "\n", tag)
        self.console.see("end")
        self.console.configure(state="disabled")

    def drain_log_queue(self):
        try:
            for _ in range(200):
                self.append_console(log_queue.get_nowait())
        except queue.Empty:
            pass
        self.after(100, self.drain_log_queue)

    # ---- System Tray / Menu Bar
    def start_tray(self, logo):
        try:
            menu = pystray.Menu(
                pystray.MenuItem(lambda item: self.tr("tray_open"), lambda icon=None, item=None: self.ui_commands.put("show"), default=True),
                pystray.MenuItem(lambda item: self.tr("tray_folder"), lambda icon=None, item=None: self.ui_commands.put("folder")),
                pystray.Menu.SEPARATOR,
                pystray.MenuItem(lambda item: self.tr("tray_quit"), lambda icon=None, item=None: self.ui_commands.put("quit")),
            )
            self.tray = pystray.Icon(APP_NAME, logo.resize((64, 64)), APP_NAME, menu)

            def _tray_setup(icon):
                for _ in range(10):
                    try:
                        icon.visible = True
                        return
                    except Exception:
                        time.sleep(1.0)

            self.tray.run_detached(setup=_tray_setup)
        except Exception as e:
            log(f"Tray icon notice: {e}")
            self.tray = None

    def show_window(self):
        self.deiconify()
        try:
            self.state("normal")
        except Exception:
            pass
        self.lift()
        try:
            self.attributes("-topmost", True)
            self.after(200, lambda: self.attributes("-topmost", False))
        except Exception:
            pass
        self.focus_force()

    def poll_ui_commands(self):
        try:
            while True:
                cmd = self.ui_commands.get_nowait()
                if cmd == "show":
                    self.show_window()
                elif cmd == "folder":
                    self.open_folder()
                elif cmd == "quit":
                    self.on_close()
                    return
        except queue.Empty:
            pass
        self.after(150, self.poll_ui_commands)

    def hide_to_tray(self):
        self.withdraw()
        log("PatDrop is running in the background (system tray).")

    def on_close(self):
        stop_event.set()
        try:
            mdns.stop()
        except Exception:
            pass
        try:
            if self.tray:
                self.tray.stop()
        except Exception:
            pass
        try:
            self.server_thread.stop()
        except Exception:
            pass
        self.worker_thread.join(timeout=3)
        self.server_thread.join(timeout=3)
        self.destroy()


# --------------------------------------------------------------------------- #
# Single Instance & Explorer Send-To
# --------------------------------------------------------------------------- #
def send_to_running_instance(paths) -> None:
    body = json.dumps({"paths": [os.path.abspath(p) for p in paths]}).encode("utf-8")
    req = urllib.request.Request(
        f"http://127.0.0.1:{PORT}/outbox/add", data=body, headers={"Content-Type": "application/json"}
    )
    try:
        urllib.request.urlopen(req, timeout=5).read()
    except Exception:
        outbox_add(paths)
        try:
            target = [sys.executable] if getattr(sys, "frozen", False) else [sys.executable, os.path.abspath(__file__)]
            subprocess.Popen(target)
        except Exception:
            pass


_lock_handle = None


def already_running() -> bool:
    global _lock_handle
    if IS_WIN:
        _lock_handle = ctypes.windll.kernel32.CreateMutexW(None, False, "PatDropSingleInstance")
        return ctypes.windll.kernel32.GetLastError() == 183
    try:
        import fcntl
        os.makedirs(SETTINGS_DIR, exist_ok=True)
        _lock_handle = open(os.path.join(SETTINGS_DIR, "patdrop.lock"), "w")
        fcntl.flock(_lock_handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        return False
    except Exception:
        return True


if __name__ == "__main__":
    if "--send" in sys.argv:
        files = [a for a in sys.argv[sys.argv.index("--send") + 1:] if not a.startswith("--")]
        send_to_running_instance(files)
        sys.exit(0)
    if already_running():
        if "--minimized" not in sys.argv:
            try:
                req = urllib.request.Request(f"http://127.0.0.1:{PORT}/ui/show", data=b"", method="POST")
                urllib.request.urlopen(req, timeout=2).read()
            except Exception:
                pass
        sys.exit(0)
    App().mainloop()
