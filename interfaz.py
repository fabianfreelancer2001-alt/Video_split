# interfaz.py - La interfaz gráfica con CustomTkinter

import customtkinter as ctk
from tkinter import filedialog, messagebox
import threading
import os
from pathlib import Path

# Importamos nuestras funciones del "cerebro"
from main import procesar_video

# ============ CONFIGURACIÓN DE LA APARIENCIA ============

# Configurar el tema de CustomTkinter
ctk.set_appearance_mode("dark")  # "dark" o "light"
ctk.set_default_color_theme("blue")  # "blue", "green", "dark-blue"

# ============ CLASE PRINCIPAL DE LA INTERFAZ ============

class CortadorVideoApp:
    def __init__(self):
        """Constructor: configura la ventana principal"""
        
        # 1. Crear la ventana
        self.ventana = ctk.CTk()
        self.ventana.title("✂️ Cortador de Videos para Shorts")
        self.ventana.geometry("700x600")
        self.ventana.resizable(False, False)
        
        # 2. Variables para almacenar rutas
        self.ruta_video = ctk.StringVar()
        self.ruta_salida = ctk.StringVar(value="./output")
        self.duracion_clip = ctk.IntVar(value=60)
        self.modo_crop = ctk.BooleanVar(value=True)
        
        # 3. Crear los widgets (elementos de la interfaz)
        self.crear_widgets()
        
        # 4. Variable para controlar si está procesando
        self.procesando = False
        
    def crear_widgets(self):
        """Crea todos los elementos visuales de la interfaz"""
        
        # ============ TÍTULO ============
        titulo = ctk.CTkLabel(
            self.ventana,
            text="✂️ Cortador de Videos para Shorts",
            font=("Arial", 24, "bold")
        )
        titulo.pack(pady=20)
        
        # ============ FRAME PRINCIPAL ============
        # Un frame contenedor para organizar mejor
        frame_principal = ctk.CTkFrame(self.ventana)
        frame_principal.pack(padx=20, pady=10, fill="both", expand=True)
        
        # ============ 1. SELECCIONAR VIDEO ============
        # Etiqueta
        lbl_video = ctk.CTkLabel(
            frame_principal,
            text="📹 Video de entrada:",
            font=("Arial", 14, "bold")
        )
        lbl_video.grid(row=0, column=0, padx=10, pady=10, sticky="w")
        
        # Campo de texto (muestra la ruta)
        self.txt_video = ctk.CTkEntry(
            frame_principal,
            textvariable=self.ruta_video,
            placeholder_text="Selecciona un video...",
            width=400
        )
        self.txt_video.grid(row=0, column=1, padx=10, pady=10, sticky="ew")
        
        # Botón para examinar
        btn_video = ctk.CTkButton(
            frame_principal,
            text="Examinar",
            command=self.seleccionar_video,
            width=100
        )
        btn_video.grid(row=0, column=2, padx=10, pady=10)
        
        # ============ 2. CARPETA DE SALIDA ============
        # Etiqueta
        lbl_salida = ctk.CTkLabel(
            frame_principal,
            text="📁 Carpeta de salida:",
            font=("Arial", 14, "bold")
        )
        lbl_salida.grid(row=1, column=0, padx=10, pady=10, sticky="w")
        
        # Campo de texto
        self.txt_salida = ctk.CTkEntry(
            frame_principal,
            textvariable=self.ruta_salida,
            placeholder_text="Carpeta donde guardar los clips...",
            width=400
        )
        self.txt_salida.grid(row=1, column=1, padx=10, pady=10, sticky="ew")
        
        # Botón para examinar
        btn_salida = ctk.CTkButton(
            frame_principal,
            text="Examinar",
            command=self.seleccionar_carpeta,
            width=100
        )
        btn_salida.grid(row=1, column=2, padx=10, pady=10)
        
        # ============ 3. OPCIONES ============
        # Frame para opciones (dentro del principal)
        frame_opciones = ctk.CTkFrame(frame_principal)
        frame_opciones.grid(row=2, column=0, columnspan=3, padx=10, pady=20, sticky="ew")
        
        # Duración del clip
        lbl_duracion = ctk.CTkLabel(
            frame_opciones,
            text="⏱️ Duración por clip (segundos):",
            font=("Arial", 12)
        )
        lbl_duracion.grid(row=0, column=0, padx=10, pady=10)
        
        # Input numérico para duración
        self.spin_duracion = ctk.CTkEntry(
            frame_opciones,
            textvariable=self.duracion_clip,
            width=80
        )
        self.spin_duracion.grid(row=0, column=1, padx=10, pady=10)
        
        # Checkbox para modo crop
        self.chk_crop = ctk.CTkCheckBox(
            frame_opciones,
            text="Recortar (crop) para hacerlo vertical",
            variable=self.modo_crop,
            font=("Arial", 12)
        )
        self.chk_crop.grid(row=0, column=2, padx=20, pady=10)
        
        # ============ 4. ÁREA DE LOGS ============
        # Etiqueta
        lbl_logs = ctk.CTkLabel(
            frame_principal,
            text="📋 Progreso:",
            font=("Arial", 14, "bold")
        )
        lbl_logs.grid(row=3, column=0, columnspan=3, padx=10, pady=(10, 5), sticky="w")
        
        # Área de texto para mostrar el progreso
        self.txt_logs = ctk.CTkTextbox(
            frame_principal,
            height=150,
            font=("Consolas", 11)
        )
        self.txt_logs.grid(row=4, column=0, columnspan=3, padx=10, pady=5, sticky="ew")
        
        # ============ 5. BARRA DE PROGRESO ============
        self.barra_progreso = ctk.CTkProgressBar(
            frame_principal,
            mode="determinate"
        )
        self.barra_progreso.grid(row=5, column=0, columnspan=3, padx=10, pady=10, sticky="ew")
        self.barra_progreso.set(0)  # Iniciar en 0%
        
        # ============ 6. BOTONES DE ACCIÓN ============
        frame_botones = ctk.CTkFrame(frame_principal)
        frame_botones.grid(row=6, column=0, columnspan=3, padx=10, pady=10, sticky="ew")
        
        # Botón de "Cortar" (principal)
        self.btn_cortar = ctk.CTkButton(
            frame_botones,
            text="✂️ CORTAR",
            command=self.iniciar_procesamiento,
            font=("Arial", 16, "bold"),
            height=45,
            fg_color="#2ecc71",  # Verde
            hover_color="#27ae60"
        )
        self.btn_cortar.pack(side="left", padx=10, fill="x", expand=True)
        
        # Botón de "Limpiar logs"
        btn_limpiar = ctk.CTkButton(
            frame_botones,
            text="🗑️ Limpiar",
            command=self.limpiar_logs,
            height=45,
            fg_color="#e74c3c",  # Rojo
            hover_color="#c0392b"
        )
        btn_limpiar.pack(side="left", padx=10, fill="x", expand=True)
        
        # Configurar expansión de columnas
        frame_principal.grid_columnconfigure(1, weight=1)
        
    # ============ MÉTODOS DE LA INTERFAZ ============
    
    def seleccionar_video(self):
        """Abre un diálogo para seleccionar el video"""
        archivo = filedialog.askopenfilename(
            title="Seleccionar video",
            filetypes=[
                ("Videos", "*.mp4 *.avi *.mov *.mkv *.flv *.wmv"),
                ("Todos los archivos", "*.*")
            ]
        )
        if archivo:
            self.ruta_video.set(archivo)
            self.agregar_log(f"📹 Video seleccionado: {os.path.basename(archivo)}")
    
    def seleccionar_carpeta(self):
        """Abre un diálogo para seleccionar la carpeta de salida"""
        carpeta = filedialog.askdirectory(
            title="Seleccionar carpeta de salida"
        )
        if carpeta:
            self.ruta_salida.set(carpeta)
            self.agregar_log(f"📁 Carpeta de salida: {carpeta}")
    
    def agregar_log(self, mensaje):
        """Agrega un mensaje al área de logs"""
        self.txt_logs.insert("end", mensaje + "\n")
        self.txt_logs.see("end")  # Desplazar al final
        self.ventana.update()  # Actualizar la interfaz
    
    def limpiar_logs(self):
        """Limpia el área de logs"""
        self.txt_logs.delete("0.0", "end")
    
    def actualizar_progreso(self, valor, texto=None):
        """Actualiza la barra de progreso y opcionalmente el texto"""
        self.barra_progreso.set(valor)
        if texto:
            self.agregar_log(texto)
        self.ventana.update()
    
    def iniciar_procesamiento(self):
        """
        Valida los datos y comienza el procesamiento en un hilo separado
        """
        # 1. Validar que no esté ya procesando
        if self.procesando:
            self.agregar_log("⚠️ Ya está procesando un video...")
            return
        
        # 2. Validar que haya un video seleccionado
        ruta_video = self.ruta_video.get()
        if not ruta_video or not os.path.exists(ruta_video):
            messagebox.showerror("Error", "Por favor, selecciona un video válido.")
            return
        
        # 3. Validar la duración del clip
        duracion = self.duracion_clip.get()
        if duracion <= 0:
            messagebox.showerror("Error", "La duración del clip debe ser mayor a 0.")
            return
        
        # 4. Validar carpeta de salida
        ruta_salida = self.ruta_salida.get()
        if not ruta_salida:
            messagebox.showerror("Error", "Por favor, selecciona una carpeta de salida.")
            return
        
        # 5. Crear la carpeta de salida si no existe
        Path(ruta_salida).mkdir(parents=True, exist_ok=True)
        
        # 6. Limpiar logs y preparar la interfaz
        self.limpiar_logs()
        self.barra_progreso.set(0)
        self.procesando = True
        self.btn_cortar.configure(text="⏳ Procesando...", state="disabled")
        
        self.agregar_log("=" * 50)
        self.agregar_log("🚀 INICIANDO PROCESAMIENTO")
        self.agregar_log(f"📹 Video: {os.path.basename(ruta_video)}")
        self.agregar_log(f"📁 Salida: {ruta_salida}")
        self.agregar_log(f"⏱️ Duración por clip: {duracion} segundos")
        self.agregar_log(f"📐 Modo: {'Recortar (crop)' if self.modo_crop.get() else 'Redimensionar (letterbox)'}")
        self.agregar_log("-" * 50)
        
        # 7. Ejecutar el procesamiento en un hilo separado
        # (para que la interfaz no se congele)
        hilo = threading.Thread(
            target=self.ejecutar_procesamiento,
            args=(ruta_video, ruta_salida, duracion, self.modo_crop.get()),
            daemon=True
        )
        hilo.start()
    
    def ejecutar_procesamiento(self, video, salida, duracion, modo_crop):
        """
        Ejecuta el procesamiento del video (esto corre en un hilo)
        """
        try:
            # Aquí es donde llamamos a nuestra función del cerebro
            # Pero necesitamos capturar su salida para mostrar el progreso
            
            # Redirigir la salida de print a nuestra interfaz
            import sys
            from io import StringIO
            
            # Guardar la salida original
            original_stdout = sys.stdout
            sys.stdout = StringIO()
            
            # Llamar a la función de procesamiento
            archivos = procesar_video(video, salida, duracion, modo_crop)
            
            # Recuperar la salida
            output = sys.stdout.getvalue()
            sys.stdout = original_stdout
            
            # Mostrar la salida en los logs
            for linea in output.split('\n'):
                if linea.strip():
                    self.agregar_log(linea)
            
            # Actualizar barra de progreso
            self.barra_progreso.set(1.0)
            
            # Mensaje de éxito
            self.agregar_log("-" * 50)
            self.agregar_log(f"✅ ¡PROCESO COMPLETADO!")
            self.agregar_log(f"📊 Se generaron {len(archivos)} clips en {salida}")
            
            # Mostrar mensaje emergente
            messagebox.showinfo(
                "Proceso completado",
                f"✅ ¡Se generaron {len(archivos)} clips correctamente!\n\n"
                f"📁 Carpeta: {salida}"
            )
            
        except Exception as e:
            # En caso de error
            self.agregar_log(f"❌ ERROR: {str(e)}")
            messagebox.showerror("Error", f"Ocurrió un error:\n\n{str(e)}")
            
        finally:
            # Restaurar la interfaz
            self.procesando = False
            self.btn_cortar.configure(text="✂️ CORTAR", state="normal")
    
    def ejecutar(self):
        """Inicia la aplicación"""
        self.ventana.mainloop()

# ============ PUNTO DE ENTRADA ============

if __name__ == "__main__":
    app = CortadorVideoApp()
    app.ejecutar()