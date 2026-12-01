"""
Rsv WinPack - instalador de aplicaciones con winget
Requisitos:  pip install customtkinter
Ejecutar:    python rsv_winpack.py   (pide permisos de administrador solo)
"""
import ctypes
import json
import os
import queue
import re
import shutil
import subprocess
import sys
import threading
import urllib.request
import webbrowser
from tkinter import messagebox

import customtkinter as ctk

APP_NAME = "Rsv WinPack"
VERSION = "v0.1.2 Dev"

BASE_DIR = os.path.dirname(
    os.path.abspath(sys.executable if getattr(sys, "frozen", False) else __file__)
)
CATALOGO_LOCAL = os.path.join(BASE_DIR, "catalogo.json")            # catalogo oficial
CATALOGO_USUARIO = os.path.join(BASE_DIR, "catalogo_usuario.json")  # apps agregadas a mano


def ruta_recurso(nombre):
    """Busca un archivo junto al programa y, si no esta, dentro del .exe (_MEIPASS)."""
    for base in (BASE_DIR, getattr(sys, "_MEIPASS", BASE_DIR)):
        ruta = os.path.join(base, nombre)
        if os.path.exists(ruta):
            return ruta
    return os.path.join(BASE_DIR, nombre)


def poner_icono(ventana):
    """Icono de la ventana y de la barra de tareas (rsv.ico)."""
    ico = ruta_recurso("rsv.ico")
    if not os.path.exists(ico):
        return
    try:
        ventana.iconbitmap(ico)
        # CustomTkinter vuelve a poner su icono por defecto al abrir: lo repetimos.
        ventana.after(250, lambda: ventana.iconbitmap(ico))
    except Exception:
        pass

# Espacio para el desarrollador: URL "raw" de un catalogo.json (por ejemplo en GitHub).
# Si la pones, la app descarga ahi las apps nuevas cada vez que abre, sin recompilar.
CATALOGO_URL = ""

# Colores
BG = "#0f0f13"
FILA = "#17171d"
DONAR_URL = "https://paypal.me/rampagesv"

MORADO = "#7c5cff"
NARANJA = "#ff8a5c"
TEXTO_SUAVE = "#a79bb8"


# ----------------------------------------------------------------------------
# Administrador
# ----------------------------------------------------------------------------
def es_admin():
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def relanzar_como_admin():
    exe = sys.executable
    if getattr(sys, "frozen", False):
        params = " ".join(f'"{a}"' for a in sys.argv[1:])
    else:
        pyw = exe.replace("python.exe", "pythonw.exe")
        exe = pyw if os.path.exists(pyw) else exe
        params = " ".join(f'"{a}"' for a in [os.path.abspath(__file__)] + sys.argv[1:])
    ctypes.windll.shell32.ShellExecuteW(None, "runas", exe, params, None, 1)


# ----------------------------------------------------------------------------
# Catalogo
# ----------------------------------------------------------------------------
def aplanar(datos):
    """Acepta listas dentro de listas y se queda solo con las apps (diccionarios)."""
    for item in datos:
        if isinstance(item, list):
            yield from aplanar(item)
        elif isinstance(item, dict):
            yield item


def leer_json(ruta):
    try:
        with open(ruta, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, json.JSONDecodeError):
        return []
    return list(aplanar(data)) if isinstance(data, list) else []


def leer_remoto(url):
    if not url:
        return []
    try:
        with urllib.request.urlopen(url, timeout=5) as r:
            data = json.loads(r.read().decode("utf-8"))
    except Exception:
        return []
    return list(aplanar(data)) if isinstance(data, list) else []


def preparar_catalogo():
    """Si falta catalogo.json junto al programa, copia el que viene dentro del .exe."""
    if os.path.exists(CATALOGO_LOCAL):
        return
    origen = os.path.join(getattr(sys, "_MEIPASS", BASE_DIR), "catalogo.json")
    if os.path.exists(origen):
        try:
            shutil.copy(origen, CATALOGO_LOCAL)
        except OSError:
            pass


def cargar_catalogo():
    """Une catalogo local + remoto + del usuario. Si se repite el id, gana el ultimo."""
    apps = {}
    for fuente in (leer_json(CATALOGO_LOCAL), leer_remoto(CATALOGO_URL), leer_json(CATALOGO_USUARIO)):
        for app in fuente:
            clave = app.get("id") or app.get("nombre")
            if clave and app.get("nombre"):
                apps[clave] = app
    return list(apps.values())


# ----------------------------------------------------------------------------
# Ventana "Agregar app manualmente"
# ----------------------------------------------------------------------------
class DialogoAgregar(ctk.CTkToplevel):
    def __init__(self, master, al_guardar):
        super().__init__(master)
        self.title("Agregar app manualmente")
        self.geometry("420x330")
        self.configure(fg_color=BG)
        self.resizable(False, False)
        self.al_guardar = al_guardar
        self.after(150, self.focus_force)
        poner_icono(self)

        ctk.CTkLabel(self, text="Nombre").pack(anchor="w", padx=24, pady=(20, 0))
        self.e_nombre = ctk.CTkEntry(self, width=372, placeholder_text="Ej: GIMP")
        self.e_nombre.pack(padx=24)

        ctk.CTkLabel(self, text="ID de winget  o  enlace (https://...)").pack(anchor="w", padx=24, pady=(12, 0))
        self.e_id = ctk.CTkEntry(self, width=372, placeholder_text="Ej: GIMP.GIMP.3")
        self.e_id.pack(padx=24)

        ctk.CTkLabel(self, text="Categoria").pack(anchor="w", padx=24, pady=(12, 0))
        self.e_cat = ctk.CTkEntry(self, width=372, placeholder_text="Ej: Media")
        self.e_cat.pack(padx=24)

        ctk.CTkButton(self, text="Guardar", fg_color=MORADO, hover_color="#6747e6",
                      command=self.guardar).pack(pady=22)

    def guardar(self):
        nombre = self.e_nombre.get().strip()
        valor = self.e_id.get().strip()
        cat = self.e_cat.get().strip() or "Otras"
        if not nombre or not valor:
            messagebox.showwarning(APP_NAME, "Escribe el nombre y el ID o enlace.", parent=self)
            return
        if valor.lower().startswith("http"):
            app = {"nombre": nombre, "tipo": "link", "url": valor, "cat": cat}
        else:
            app = {"nombre": nombre, "id": valor, "cat": cat}

        lista = [a for a in leer_json(CATALOGO_USUARIO) if a.get("nombre") != nombre]
        lista.append(app)
        with open(CATALOGO_USUARIO, "w", encoding="utf-8") as f:
            json.dump(lista, f, ensure_ascii=False, indent=2)
        self.al_guardar()
        self.destroy()


# ----------------------------------------------------------------------------
# App principal
# ----------------------------------------------------------------------------
class RsvWinPack(ctk.CTk):
    def __init__(self):
        super().__init__()
        ctk.set_appearance_mode("dark")
        self.title(f"{APP_NAME} {VERSION}")
        self.geometry("980x720")
        self.minsize(820, 560)
        self.configure(fg_color=BG)
        poner_icono(self)

        self.filas = []            # una por app: dict(app, var, barra, estado)
        self.cola = queue.Queue()  # eventos del hilo instalador -> interfaz
        self.instalando = False
        self.total_trabajo = 0
        self.hechas = 0

        self.construir_cabecera()
        self.lista = ctk.CTkScrollableFrame(self, fg_color=BG)
        self.lista.pack(fill="both", expand=True, padx=20, pady=(0, 8))
        self.construir_pie()
        self.cargar_filas()
        self.after(100, self.procesar_cola)

    # ---- interfaz ---------------------------------------------------------
    def cargar_logo(self, tam):
        ruta = ruta_recurso("rsv_logo.png")
        if not os.path.exists(ruta):
            return None
        try:
            from PIL import Image
            img = Image.open(ruta)
            return ctk.CTkImage(light_image=img, dark_image=img, size=(tam, tam))
        except Exception:
            return None

    def construir_cabecera(self):
        cab = ctk.CTkFrame(self, fg_color="#121217", corner_radius=0)
        cab.pack(fill="x")

        ctk.CTkButton(
            cab, text="\u2665  Donar", width=120, height=36,
            fg_color="#14532d", hover_color="#166534", text_color="#4ade80",
            border_width=1, border_color="#22c55e", font=("Segoe UI", 14, "bold"),
            command=lambda: webbrowser.open(DONAR_URL)
        ).place(relx=1.0, x=-24, y=24, anchor="ne")
        marca = ctk.CTkFrame(cab, fg_color="transparent")
        marca.pack(anchor="w", padx=20, pady=10)
        self.logo_img = self.cargar_logo(68)  # guardar referencia para que no se borre
        if self.logo_img:
            ctk.CTkLabel(marca, image=self.logo_img, text="").pack(side="left")
        textos = ctk.CTkFrame(marca, fg_color="transparent")
        textos.pack(side="left", padx=(14, 0))
        ctk.CTkLabel(textos, text=APP_NAME, font=("Segoe UI", 28, "bold")).pack(anchor="w")
        ctk.CTkLabel(textos, text=VERSION, text_color="#b06ab3", font=("Segoe UI", 13)).pack(anchor="w")

        fila = ctk.CTkFrame(self, fg_color="transparent")
        fila.pack(fill="x", padx=24, pady=(14, 6))
        ctk.CTkLabel(fila, text="Aplicaciones seleccionadas", font=("Segoe UI", 22, "bold")).pack(side="left")
        ctk.CTkButton(fila, text="Ninguna", width=80, fg_color="#23232b", hover_color="#2e2e38",
                      command=lambda: self.marcar_todo(False)).pack(side="right", padx=(6, 0))
        ctk.CTkButton(fila, text="Todas", width=80, fg_color="#23232b", hover_color="#2e2e38",
                      command=lambda: self.marcar_todo(True)).pack(side="right")

        self.lbl_resumen = ctk.CTkLabel(self, text="", text_color=TEXTO_SUAVE, font=("Segoe UI", 14))
        self.lbl_resumen.pack(anchor="w", padx=24, pady=(0, 6))

    def construir_pie(self):
        pie = ctk.CTkFrame(self, fg_color="transparent")
        pie.pack(fill="x", padx=20, pady=(0, 16))
        pie.grid_columnconfigure((0, 1), weight=1, uniform="b")

        self.btn_agregar = ctk.CTkButton(
            pie, text="+  Agregar App Manualmente", height=46, fg_color="transparent",
            border_width=1, border_color="#3a3a46", hover_color="#1d1d25",
            command=lambda: DialogoAgregar(self, self.cargar_filas))
        self.btn_agregar.grid(row=0, column=0, sticky="ew", padx=(0, 8))


        self.btn_instalar = ctk.CTkButton(
            pie, text="Instalar Seleccionados", height=46, fg_color=MORADO, hover_color="#6747e6",
            font=("Segoe UI", 14, "bold"), command=self.instalar_seleccionados)
        self.btn_instalar.grid(row=0, column=1, sticky="ew", padx=(8, 0))

    def cargar_filas(self):
        for w in self.lista.winfo_children():
            w.destroy()
        self.filas.clear()

        categorias = {}
        for app in cargar_catalogo():
            categorias.setdefault(app.get("cat", "Otras"), []).append(app)

        for cat, apps in categorias.items():
            ctk.CTkLabel(self.lista, text=cat.upper(), text_color=TEXTO_SUAVE,
                         font=("Segoe UI", 12, "bold")).pack(anchor="w", padx=6, pady=(14, 4))
            for app in apps:
                self.crear_fila(app)
        self.actualizar_resumen()

    def crear_fila(self, app):
        marco = ctk.CTkFrame(self.lista, fg_color=FILA, corner_radius=8, height=44)
        marco.pack(fill="x", pady=2)
        marco.grid_columnconfigure(1, weight=1)

        var = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(marco, text="", variable=var, width=24, checkbox_width=22, checkbox_height=22,
                        fg_color="#22c55e", hover_color="#16a34a",
                        command=self.actualizar_resumen).grid(row=0, column=0, padx=(12, 6), pady=10)

        ctk.CTkLabel(marco, text=app["nombre"], font=("Segoe UI", 15, "bold"), width=210,
                     anchor="w").grid(row=0, column=1, sticky="w")

        barra = ctk.CTkProgressBar(marco, height=6, progress_color=MORADO, fg_color="#2a2a33")
        barra.set(0)
        barra.grid(row=0, column=2, sticky="ew", padx=12)
        marco.grid_columnconfigure(2, weight=2)

        estado = ctk.CTkLabel(marco, text="Pendiente", text_color=TEXTO_SUAVE, width=190, anchor="w")
        estado.grid(row=0, column=3, padx=(0, 12))

        self.filas.append({"app": app, "var": var, "barra": barra, "estado": estado})

    def marcar_todo(self, valor):
        if self.instalando:
            return
        for f in self.filas:
            f["var"].set(valor)
        self.actualizar_resumen()

    def actualizar_resumen(self):
        if self.instalando:
            pct = int(100 * self.hechas / max(1, self.total_trabajo))
            n = self.total_trabajo
            self.lbl_resumen.configure(text=f"{n} apps en cola  •  {pct}% completado")
        else:
            n = sum(1 for f in self.filas if f["var"].get())
            self.lbl_resumen.configure(text=f"{n} apps listas para instalar")

    # ---- instalacion ------------------------------------------------------
    def instalar_seleccionados(self):
        if self.instalando:
            return
        indices = [i for i, f in enumerate(self.filas) if f["var"].get()]
        if not indices:
            messagebox.showinfo(APP_NAME, "Marca al menos una aplicacion.")
            return
        if any(self.filas[i]["app"].get("tipo", "winget") == "winget" for i in indices) and not shutil.which("winget"):
            messagebox.showerror(
                APP_NAME,
                "No se encontro winget.\nInstala 'App Installer' desde Microsoft Store y vuelve a abrir.")
            return

        self.instalando = True
        self.total_trabajo = len(indices)
        self.hechas = 0
        for btn in (self.btn_instalar, self.btn_agregar):
            btn.configure(state="disabled")
        for i in indices:
            self.filas[i]["estado"].configure(text="En cola...", text_color=TEXTO_SUAVE)
            self.filas[i]["barra"].configure(progress_color=MORADO)
            self.filas[i]["barra"].set(0)
        self.actualizar_resumen()
        threading.Thread(target=self.trabajo, args=(indices,), daemon=True).start()

    def trabajo(self, indices):
        """Hilo: instala una app a la vez (Windows Installer no soporta varias en paralelo)."""
        for i in indices:
            app = self.filas[i]["app"]
            self.cola.put(("estado", i, "Preparando...", None))
            ok, mensaje = self.instalar_app(app, i)
            self.cola.put(("fin", i, ok, mensaje))
        self.cola.put(("todo",))

    def instalar_app(self, app, i):
        if app.get("tipo", "winget") == "link":
            url = app.get("url", "")
            if not url:
                return False, "Falta el enlace"
            webbrowser.open(url)
            return True, "Enlace abierto"

        cmd = ["winget", "install", "--id", app["id"], "-e", "--silent",
               "--accept-package-agreements", "--accept-source-agreements",
               "--disable-interactivity"]
        cmd += app.get("args", [])
        try:
            p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                 text=True, encoding="utf-8", errors="replace",
                                 creationflags=subprocess.CREATE_NO_WINDOW)
        except FileNotFoundError:
            return False, "winget no encontrado"

        ya_instalada = False
        ultima = ""
        for linea in p.stdout:
            l = linea.strip()
            if not l:
                continue
            bajo = l.lower()
            if "descarg" in bajo or "download" in bajo:
                self.cola.put(("estado", i, "Descargando...", None))
            elif "instalando" in bajo or "installing" in bajo or "starting package install" in bajo:
                self.cola.put(("estado", i, "Instalando...", None))
            m = re.search(r"(\d{1,3})\s*%", l)
            if m:
                self.cola.put(("progreso", i, min(100, int(m.group(1))) / 100, None))
            if "already installed" in bajo or "ya est" in bajo and "instalad" in bajo:
                ya_instalada = True
            ultima = l
        codigo = p.wait()

        if codigo == 0:
            return True, "Listo"
        if ya_instalada:
            return True, "Ya instalada"
        return False, f"Error ({codigo})"

    def procesar_cola(self):
        try:
            while True:
                ev = self.cola.get_nowait()
                tipo = ev[0]
                if tipo == "estado":
                    self.filas[ev[1]]["estado"].configure(text=ev[2], text_color="#e5e5ef")
                elif tipo == "progreso":
                    self.filas[ev[1]]["barra"].set(ev[2])
                elif tipo == "fin":
                    _, i, ok, mensaje = ev
                    fila = self.filas[i]
                    fila["barra"].set(1)
                    fila["barra"].configure(progress_color="#22c55e" if ok else "#ef4444")
                    fila["estado"].configure(text=mensaje, text_color="#22c55e" if ok else "#ef4444")
                    self.hechas += 1
                    self.actualizar_resumen()
                elif tipo == "todo":
                    self.instalando = False
                    for btn in (self.btn_instalar, self.btn_agregar):
                        btn.configure(state="normal")
                    self.lbl_resumen.configure(text=f"Terminado  •  {self.hechas} apps procesadas")
        except queue.Empty:
            pass
        self.after(100, self.procesar_cola)


def main():
    if os.name != "nt":
        print("Rsv WinPack solo funciona en Windows.")
        return
    if not es_admin():
        relanzar_como_admin()
        return
    preparar_catalogo()
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("RampageSv.RsvWinPack")
    except Exception:
        pass
    RsvWinPack().mainloop()


if __name__ == "__main__":
    try:
        main()
    except Exception:
        import traceback
        with open(os.path.join(BASE_DIR, "error.log"), "w", encoding="utf-8") as f:
            f.write(traceback.format_exc())
        raise
