"""
Chat Recorder v2.0 - Univerzális AI Chat Rögzítő
Támogatott platformok: Claude, Gemini, ChatGPT, Grok
GUI felület - nem kell parancssor!
"""

import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox
import threading
import time
import os
import hashlib

try:
    from pywinauto.application import Application
    import pywinauto
    PYWINAUTO_OK = True
except ImportError:
    PYWINAUTO_OK = False

# ── Ismert AI platformok ─────────────────────────────────────────────────────
AI_PLATFORMOK = {
    "Claude":   ["Claude", "claude.ai"],
    "Gemini":   ["Gemini", "gemini.google.com", "Google Gemini"],
    "ChatGPT":  ["ChatGPT", "chatgpt.com", "chat.openai.com"],
    "Grok":     ["Grok", "grok.x.com", "x.com/i/grok"],
}

CEL_MAPPA = os.path.join(os.path.expanduser("~"), "AI_Naplo")
os.makedirs(CEL_MAPPA, exist_ok=True)

# ── Hash alapú duplikáció szűrés ─────────────────────────────────────────────
def szoveg_hash(szoveg):
    return hashlib.md5(szoveg.strip().encode("utf-8")).hexdigest()

def fajlbol_ismert_hashek(fajl_ut):
    ismert = set()
    if not os.path.exists(fajl_ut):
        return ismert
    try:
        with open(fajl_ut, "r", encoding="utf-8") as f:
            for sor in f.read().splitlines():
                if len(sor.strip()) > 20:
                    ismert.add(szoveg_hash(sor))
    except Exception:
        pass
    return ismert

def szoveg_tisztitas(elemek):
    sorok = []
    for e in elemek:
        try:
            szoveg = e.window_text().strip()
            if len(szoveg) >= 5:
                sorok.append(szoveg)
        except Exception:
            continue
    return sorok

def uj_sorok_kiszurese(sorok, ismert_hashek):
    uj = []
    for sor in sorok:
        h = szoveg_hash(sor)
        if h not in ismert_hashek:
            uj.append(sor)
            ismert_hashek.add(h)
    return uj

def ablakok_listazasa():
    ablakok = []
    if not PYWINAUTO_OK:
        return ablakok
    try:
        desktop = pywinauto.Desktop(backend="uia")
        for ablak in desktop.windows():
            try:
                cim = ablak.window_text().strip()
                if cim and len(cim) > 2:
                    ablakok.append(cim)
            except Exception:
                continue
    except Exception:
        pass
    return ablakok

def platform_detektalo(ablakok):
    """Automatikusan felismeri melyik AI platform van nyitva."""
    talalatok = []
    for ablak_cim in ablakok:
        for platform, kulcsszavak in AI_PLATFORMOK.items():
            for kulcs in kulcsszavak:
                if kulcs.lower() in ablak_cim.lower():
                    if platform not in [t[0] for t in talalatok]:
                        talalatok.append((platform, ablak_cim))
    return talalatok

# ── GUI Alkalmazás ───────────────────────────────────────────────────────────
class ChatRecorderApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Chat Recorder v2.0 - AI Beszélgetés Rögzítő")
        self.root.geometry("700x550")
        self.root.resizable(True, True)
        self.root.configure(bg="#1e1e2e")

        self.rogzites_aktiv = False
        self.rogzito_szal = None
        self.ismert_hashek = set()
        self.mentes_fajl = ""
        self.figyelt_ablak_cim = ""

        self._gui_felepites()
        self._ablakok_frissitese()

    def _gui_felepites(self):
        # ── Fejléc ──
        fejlec = tk.Frame(self.root, bg="#313244", pady=10)
        fejlec.pack(fill="x")
        tk.Label(fejlec, text="🎙 Chat Recorder v2.0",
                 font=("Segoe UI", 16, "bold"),
                 bg="#313244", fg="#cdd6f4").pack()
        tk.Label(fejlec, text="Claude · Gemini · ChatGPT · Grok",
                 font=("Segoe UI", 9),
                 bg="#313244", fg="#6c7086").pack()

        # ── Platform jelzők ──
        platform_keret = tk.Frame(self.root, bg="#1e1e2e", pady=5)
        platform_keret.pack(fill="x", padx=15)
        self.platform_cimkek = {}
        for platform in AI_PLATFORMOK:
            szin = "#45475a"
            c = tk.Label(platform_keret, text=f"  {platform}  ",
                        font=("Segoe UI", 9, "bold"),
                        bg=szin, fg="#cdd6f4",
                        padx=8, pady=3, relief="flat")
            c.pack(side="left", padx=3)
            self.platform_cimkek[platform] = c

        # ── Ablak választó ──
        valaszto_keret = tk.LabelFrame(self.root, text=" Ablak kiválasztása ",
                                        bg="#1e1e2e", fg="#cdd6f4",
                                        font=("Segoe UI", 9))
        valaszto_keret.pack(fill="x", padx=15, pady=5)

        ablak_sor = tk.Frame(valaszto_keret, bg="#1e1e2e")
        ablak_sor.pack(fill="x", padx=5, pady=5)

        self.ablak_combo = ttk.Combobox(ablak_sor, width=55,
                                         font=("Segoe UI", 9))
        self.ablak_combo.pack(side="left", padx=(0,5))

        tk.Button(ablak_sor, text="🔄 Frissít",
                  command=self._ablakok_frissitese,
                  bg="#313244", fg="#cdd6f4",
                  font=("Segoe UI", 9), relief="flat",
                  padx=8).pack(side="left")

        # ── Projekt név ──
        projekt_keret = tk.Frame(self.root, bg="#1e1e2e")
        projekt_keret.pack(fill="x", padx=15, pady=3)
        tk.Label(projekt_keret, text="Fájlnév:",
                 bg="#1e1e2e", fg="#cdd6f4",
                 font=("Segoe UI", 9)).pack(side="left")
        self.projekt_entry = tk.Entry(projekt_keret, width=30,
                                       bg="#313244", fg="#cdd6f4",
                                       font=("Segoe UI", 9),
                                       insertbackground="white")
        self.projekt_entry.insert(0, "naplo")
        self.projekt_entry.pack(side="left", padx=5)
        tk.Label(projekt_keret, text=f"→ {CEL_MAPPA}\\",
                 bg="#1e1e2e", fg="#6c7086",
                 font=("Segoe UI", 8)).pack(side="left")

        # ── Gombok ──
        gomb_keret = tk.Frame(self.root, bg="#1e1e2e")
        gomb_keret.pack(pady=8)

        self.start_gomb = tk.Button(gomb_keret, text="▶  RÖGZÍTÉS INDÍTÁSA",
                                     command=self._rogzites_indit,
                                     bg="#a6e3a1", fg="#1e1e2e",
                                     font=("Segoe UI", 11, "bold"),
                                     padx=20, pady=8, relief="flat")
        self.start_gomb.pack(side="left", padx=5)

        self.stop_gomb = tk.Button(gomb_keret, text="⏹  LEÁLLÍTÁS",
                                    command=self._rogzites_leapit,
                                    bg="#f38ba8", fg="#1e1e2e",
                                    font=("Segoe UI", 11, "bold"),
                                    padx=20, pady=8, relief="flat",
                                    state="disabled")
        self.stop_gomb.pack(side="left", padx=5)

        tk.Button(gomb_keret, text="📁 Mappa megnyitása",
                  command=self._mappa_megnyitas,
                  bg="#313244", fg="#cdd6f4",
                  font=("Segoe UI", 9), relief="flat",
                  padx=10, pady=8).pack(side="left", padx=5)

        # ── Státusz ──
        self.statusz_var = tk.StringVar(value="⏸ Várakozás...")
        statusz_cimke = tk.Label(self.root,
                                  textvariable=self.statusz_var,
                                  bg="#1e1e2e", fg="#f9e2af",
                                  font=("Segoe UI", 9, "bold"))
        statusz_cimke.pack()

        # ── Log ablak ──
        log_keret = tk.LabelFrame(self.root, text=" Napló ",
                                   bg="#1e1e2e", fg="#cdd6f4",
                                   font=("Segoe UI", 9))
        log_keret.pack(fill="both", expand=True, padx=15, pady=5)

        self.log_szoveg = scrolledtext.ScrolledText(
            log_keret, height=8,
            bg="#181825", fg="#cdd6f4",
            font=("Consolas", 9),
            insertbackground="white",
            state="disabled"
        )
        self.log_szoveg.pack(fill="both", expand=True, padx=5, pady=5)

    def _log(self, uzenet):
        self.log_szoveg.configure(state="normal")
        self.log_szoveg.insert("end", f"{time.strftime('%H:%M:%S')} — {uzenet}\n")
        self.log_szoveg.see("end")
        self.log_szoveg.configure(state="disabled")

    def _ablakok_frissitese(self):
        ablakok = ablakok_listazasa()
        self.ablak_combo["values"] = ablakok

        # Platform detektálás
        talalatok = platform_detektalo(ablakok)
        for platform, cimke in self.platform_cimkek.items():
            talalva = any(t[0] == platform for t in talalatok)
            cimke.configure(bg="#a6e3a1" if talalva else "#45475a",
                           fg="#1e1e2e" if talalva else "#cdd6f4")

        # Auto-kiválasztás ha csak 1 AI platform van nyitva
        if len(talalatok) == 1:
            self.ablak_combo.set(talalatok[0][1])
            self._log(f"✓ Automatikusan felismerve: {talalatok[0][0]}")
        elif len(talalatok) > 1:
            self._log(f"⚠ Több AI platform nyitva: {', '.join(t[0] for t in talalatok)}")

        if ablakok:
            self._log(f"🔍 {len(ablakok)} ablak találva")

    def _rogzites_indit(self):
        ablak_cim = self.ablak_combo.get().strip()
        projekt_nev = self.projekt_entry.get().strip() or "naplo"

        if not ablak_cim:
            messagebox.showwarning("Hiba", "Válassz ki egy ablakot!")
            return

        self.figyelt_ablak_cim = ablak_cim
        self.mentes_fajl = os.path.join(CEL_MAPPA, f"{projekt_nev}.txt")
        self.ismert_hashek = fajlbol_ismert_hashek(self.mentes_fajl)
        self.rogzites_aktiv = True

        self.start_gomb.configure(state="disabled")
        self.stop_gomb.configure(state="normal")
        self.statusz_var.set("🔴 RÖGZÍTÉS FOLYAMATBAN...")

        self._log(f"▶ Rögzítés indítva: {ablak_cim[:50]}")
        self._log(f"📄 Mentési fájl: {self.mentes_fajl}")

        self.rogzito_szal = threading.Thread(
            target=self._rogzito_ciklus, daemon=True)
        self.rogzito_szal.start()

    def _rogzites_leapit(self):
        self.rogzites_aktiv = False
        self.start_gomb.configure(state="normal")
        self.stop_gomb.configure(state="disabled")
        self.statusz_var.set("⏸ Leállítva")
        self._log("⏹ Rögzítés leállítva")

    def _rogzito_ciklus(self):
        while self.rogzites_aktiv:
            try:
                app = Application(backend="uia").connect(
                    title_re=f".*{self.figyelt_ablak_cim[:25]}.*",
                    timeout=5
                )
                win = app.window(
                    title_re=f".*{self.figyelt_ablak_cim[:25]}.*")
                elemek = win.descendants(control_type="Text")
                sorok = szoveg_tisztitas(elemek)
                uj_sorok = uj_sorok_kiszurese(sorok, self.ismert_hashek)

                if uj_sorok:
                    with open(self.mentes_fajl, "a", encoding="utf-8") as f:
                        f.write("\n".join(uj_sorok) + "\n")
                    self.root.after(0, self._log,
                                    f"✓ {len(uj_sorok)} új sor mentve")

            except Exception:
                pass

            time.sleep(10)

    def _mappa_megnyitas(self):
        os.startfile(CEL_MAPPA)


# ── Indítás ──────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    root = tk.Tk()
    app = ChatRecorderApp(root)
    root.mainloop()
