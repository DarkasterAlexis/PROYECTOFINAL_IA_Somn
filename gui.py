import tkinter as tk
from tkinter import ttk, messagebox
from PIL import Image, ImageTk
import cv2
import threading
import time
from datetime import datetime
from config import EAR_THRESHOLD, CONSEC_FRAMES, WEBCAM_INDEX
from detector_mediapipe import procesar_frame
from alarma import AlarmPlayer
from logger import init_log, log_event


class App:
    def __init__(self, root):
        self.root = root
        self.root.title("Detector de Somnolencia - MediaPipe GUI")
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

        # **Cambiar el color del título de la ventana (solo en Windows)**
        try:
            from ctypes import windll, byref, sizeof, c_int
            # Define los colores
            COLOR_TITLE_BAR = 19 # Índice para la barra de título activa
            COLOR_INACTIVE_TITLE_BAR = 20 # Índice para la barra de título inactiva
            COLOR = 0x00202080 # Azul oscuro en formato BGR (0x00BBGGRR)
            #Cambiar color titulo barra
            hwnd = windll.user32.GetParent(self.root.winfo_id())  # Obtener el HWND de la ventana
            windll.dwmapi.DwmSetWindowAttribute(hwnd, 35, byref(c_int(COLOR)), sizeof(c_int)) #Activa
            windll.dwmapi.DwmSetWindowAttribute(hwnd, 36, byref(c_int(COLOR)), sizeof(c_int)) #Inactiva
        except:
            # Si no estás en Windows, o falla por alguna razón, simplemente ignora el error
            pass


        # Estilo Moderno
        self.style = ttk.Style()
        self.style.theme_use('clam')  # Usar un tema base compatible

        # Modificar los estilos para un look más moderno y tecnológico
        self.style.configure('TLabel', background="#1D1C1D", foreground='#ECEFF4', font=('Helvetica', 10))
        self.style.configure('TButton', background='#5E81AC', foreground='#ECEFF4', font=('Helvetica', 10),
                             padding=6, relief='flat')
        self.style.map('TButton', background=[('active', '#81A1C1')])
        self.style.configure('TFrame', background="#1D1C1D")
        self.style.configure('TScale', background='#2E3440')  # Fondo de la escala
        self.style.configure('Horizontal.TScale', background='#4C566A', troughcolor='#3B4252', sliderlength=20)  # Estilo para escala horizontal
        self.style.map('Horizontal.TScale', background=[('active', "#0D0E10")]) # Color active slider
        self.style.configure('Alarm.TLabel', foreground='#BF616A')

        # Variables de control
        self.ear_thresh = tk.DoubleVar(value=EAR_THRESHOLD)
        self.consec_frames = tk.IntVar(value=CONSEC_FRAMES)
        self.running = False
        self.cam = None
        self.video_thread = None
        self.stop_event = threading.Event()

        # Estado de detección
        self.counter = 0
        self.alarm_active = False
        self.min_ear = 1.0
        self.alarm_player = AlarmPlayer()
        self.alert_start = None

        # UI layout
        self._build_ui()
        init_log()

    def _build_ui(self):
        frm = ttk.Frame(self.root)
        frm.pack(padx=8, pady=8)

        # Video display
        self.canvas = tk.Label(frm, background="#000000")  # Fondo negro para el canvas
        self.canvas.grid(row=0, column=0, columnspan=3, pady=10)

        # Sliders and buttons
        ttk.Label(frm, text="EAR umbral").grid(row=1, column=0, sticky="w")
        self.ear_slider = ttk.Scale(frm, from_=0.10, to=0.40, orient="horizontal",
                                    variable=self.ear_thresh, command=self._on_slider)
        self.ear_slider.grid(row=2, column=0, sticky="ew", padx=4)

        ttk.Label(frm, text="Frames consecutivos").grid(row=1, column=1, sticky="w")
        self.frames_slider = ttk.Scale(frm, from_=5, to=120, orient="horizontal",
                                       variable=self.consec_frames, command=self._on_slider)
        self.frames_slider.grid(row=2, column=1, sticky="ew", padx=4)

        # Iconos para los botones
        try:
            self.start_icon = tk.PhotoImage(file="play.png")
            self.pause_icon = tk.PhotoImage(file="pause.png")  # Asegúrate de tener pause.png
        except tk.TclError:
            self.start_icon = None
            self.pause_icon = None

        self.start_btn = ttk.Button(frm, text="Iniciar", command=self.start, image=self.start_icon, compound="left")
        self.start_btn.grid(row=3, column=0, pady=6, sticky="ew")

        self.stop_btn = ttk.Button(frm, text="Pausar", command=self.stop, state="disabled", image=self.pause_icon, compound="left")
        self.stop_btn.grid(row=3, column=1, pady=6, sticky="ew")

        self.status_lbl = ttk.Label(frm, text="Estado: Detenido")
        self.status_lbl.grid(row=3, column=2, padx=6)

        # Info labels
        self.ear_lbl = ttk.Label(frm, text="EAR: -")
        self.ear_lbl.grid(row=4, column=0, sticky="w", pady=(6, 0))
        self.cnt_lbl = ttk.Label(frm, text="Contador: 0")
        self.cnt_lbl.grid(row=4, column=1, sticky="w", pady=(6, 0))
        self.alarm_lbl = ttk.Label(frm, text="Alarma: OFF", style='Alarm.TLabel')  # Usa el estilo Alarm.TLabel
        self.alarm_lbl.grid(row=4, column=2, sticky="w", pady=(6, 0))

    def _on_slider(self, _=None):
        pass

    def start(self):
        if self.running:
            return
        try:
            self.cam = cv2.VideoCapture(WEBCAM_INDEX)
            if not self.cam.isOpened():
                messagebox.showerror("Error", "No se pudo abrir la cámara.")
                return
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo abrir la cámara: {e}")
            return

        self.running = True
        self.stop_event.clear()
        self.start_btn.config(state="disabled")
        self.stop_btn.config(state="normal")
        self.status_lbl.config(text="Estado: Ejecutando")
        self.video_thread = threading.Thread(target=self._video_loop, daemon=True)
        self.video_thread.start()

    def stop(self):
        if not self.running:
            return
        self.stop_event.set()
        self.running = False
        self.start_btn.config(state="normal")
        self.stop_btn.config(state="disabled")
        self.status_lbl.config(text="Estado: Pausado")
        # Stop alarma si estaba activa
        if self.alarm_active:
            self.alarm_player.stop()
            self.alarm_active = False
            if self.alert_start:
                fin = datetime.now()
                dur = (fin - self.alert_start).total_seconds()
                log_event(self.alert_start, fin, dur, self.min_ear)
                self.alert_start = None
                self.min_ear = 1.0
            self.alarm_lbl.config(text="Alarma: OFF")

        # liberar cam después de unir el thread
        if self.video_thread and self.video_thread.is_alive():
            self.video_thread.join(timeout=1.0)
        if self.cam:
            self.cam.release()
            self.cam = None

    def _video_loop(self):
        while not self.stop_event.is_set():
            ret, frame = self.cam.read()
            if not ret:
                break

            # reducimos tamaño para performance
            frame = cv2.resize(frame, (640, 360))
            result = procesar_frame(frame)
            ear = result["ear"]
            frame_out = result["frame"]

            # lógica de somnolencia
            if ear is None:
                self.counter = 0
            else:
                # actualizar UI labels (usar after para thread-safe)
                self.root.after(0, self.ear_lbl.config, {"text": f"EAR: {ear:.3f}"})
                if ear < float(self.ear_thresh.get()):
                    self.counter += 1
                    self.min_ear = min(self.min_ear, ear)
                else:
                    # si la alarma estaba activa y ahora se recuperó -> log y stop
                    if self.alarm_active:
                        self.alarm_player.stop()
                        self.alarm_active = False
                        fin = datetime.now()
                        dur = (fin - self.alert_start).total_seconds() if self.alert_start else 0.0
                        log_event(self.alert_start, fin, dur, self.min_ear)
                        self.alert_start = None
                        self.min_ear = 1.0
                        self.root.after(0, self.alarm_lbl.config, {"text": "Alarma: OFF"})
                    self.counter = 0

                # si supera frames consecutivos -> activar alarma
                if self.counter >= int(self.consec_frames.get()) and not self.alarm_active:
                    self.alarm_active = True
                    self.alert_start = datetime.now()
                    self.alarm_player.start()
                    self.root.after(0, self.alarm_lbl.config, {"text": "Alarma: ON"})

            # actualizar contador label
            self.root.after(0, self.cnt_lbl.config, {"text": f"Contador: {self.counter}"})

            # convertir BGR->RGB y mostrar en label
            img_rgb = cv2.cvtColor(frame_out, cv2.COLOR_BGR2RGB)
            img_pil = Image.fromarray(img_rgb)
            imgtk = ImageTk.PhotoImage(image=img_pil)
            # para que no lo recoja el GC, guardarlo
            self.canvas.imgtk = imgtk
            self.canvas.config(image=imgtk)

            # pequeña pausa para no saturar CPU
            time.sleep(0.02)

        # cleanup al salir del loop
        if self.cam:
            self.cam.release()

    def _on_close(self):
        # parar la captura y cerrar aplicación
        self.stop_event.set()
        if self.alarm_active:
            self.alarm_player.stop()
        if self.video_thread and self.video_thread.is_alive():
            self.video_thread.join(timeout=1.0)
        if self.cam:
            self.cam.release()
        self.root.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    # Establecer icono de ventana (opcional)
    try:
        root.iconbitmap("icono.ico") # Reemplaza "icono.ico" con la ruta a tu icono
    except:
        pass
    root.geometry("800x600")  # Tamaño inicial de la ventana
    root.configure(bg='#1D1C1D')  # Color de fondo de la ventana principal
    app = App(root)
    root.mainloop()