import subprocess
import os
import json  # ← NECESARIO para procesar la salida de ffprobe
from pathlib import Path

# ============ FUNCIONES DE INFORMACIÓN ============

def obtener_info_video(video):
    """
    Obtiene TODA la información importante del video
    
    Retorna: diccionario con: ancho, alto, codec, pix_fmt, duracion
    """
    comando = [
        "ffprobe",
        "-v", "error",
        "-select_streams", "v:0",
        "-show_entries", 
        "stream=width,height,codec_name,pix_fmt,avg_frame_rate",
        "-show_entries", "format=duration",
        "-of", "json",  # Salida en JSON para fácil procesamiento
        video
    ]
    
    resultado = subprocess.run(comando, capture_output=True, text=True)
    datos = json.loads(resultado.stdout)  # Convertir JSON a diccionario
    
    info = {}
    
    # Extraer datos del stream de video
    if 'streams' in datos and len(datos['streams']) > 0:
        stream = datos['streams'][0]
        info['ancho'] = int(stream.get('width', 0))
        info['alto'] = int(stream.get('height', 0))
        info['codec'] = stream.get('codec_name', 'unknown')
        info['pix_fmt'] = stream.get('pix_fmt', 'unknown')
        
        # Calcular framerate
        if 'avg_frame_rate' in stream:
            num, den = stream['avg_frame_rate'].split('/')
            info['fps'] = float(num) / float(den) if float(den) > 0 else 0
    
    # Extraer duración
    if 'format' in datos and 'duration' in datos['format']:
        info['duracion'] = float(datos['format']['duration'])
    
    return info

def obtener_duracion(video):
    """Obtiene la duración del video en segundos (método simple)"""
    comando = [
        "ffprobe",
        "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        video
    ]
    
    resultado = subprocess.run(comando, capture_output=True, text=True)
    duracion = float(resultado.stdout.strip())
    return duracion

# ============ FUNCIONES DE CÁLCULO ============

def calcular_clips(duracion_total, duracion_x_clip=60):
    """
    Calcula los clips dividiendo la duración total en segmentos
    
    ¿Por qué while? Porque no sabemos cuántos clips saldrán hasta calcular
    """
    clips = []
    tiempo_actual = 0
    
    while tiempo_actual < duracion_total:
        fin = min(tiempo_actual + duracion_x_clip, duracion_total)
        clips.append((tiempo_actual, fin))
        tiempo_actual = fin
    
    return clips

# ============ FUNCIONES DE CORTE ============

def cortar_video_simple(archivo_entrada, inicio, fin, archivo_salida, modo_crop=True):
    """
    Método SIMPLE: solo corta y recorta, sin normalización
    Útil cuando el video ya está en formato compatible
    """
    # Obtener dimensiones
    info = obtener_info_video(archivo_entrada)
    ancho = info['ancho']
    alto = info['alto']
    
    # Calcular crop simple
    if modo_crop:
        ancho_nuevo = int(alto * 9 / 16)
        if ancho_nuevo > ancho:
            alto_nuevo = int(ancho * 16 / 9)
            x = 0
            y = (alto - alto_nuevo) // 2
            ancho_nuevo = ancho
        else:
            x = (ancho - ancho_nuevo) // 2
            y = 0
            alto_nuevo = alto
        
        filtro = f"crop={ancho_nuevo}:{alto_nuevo}:{x}:{y}"
    else:
        filtro = "scale=608:1080:force_original_aspect_ratio=decrease,pad=608:1080:(ow-iw)/2:(oh-ih)/2"
    
    # Comando SIMPLE (sin normalización)
    comando = [
        "ffmpeg",
        "-i", archivo_entrada,
        "-ss", str(inicio),
        "-to", str(fin),
        "-vf", filtro,
        "-c:v", "libx264",
        "-c:a", "copy",  # Intentar copiar el audio
        "-y",
        archivo_salida
    ]
    
    subprocess.run(comando, check=True, capture_output=True)
    print(f"   ✅ Clip generado (método simple)")

def cortar_video_universal(archivo_entrada, inicio, fin, archivo_salida, modo_crop=True):
    """
    Versión ROBUSTA: funciona con CUALQUIER video porque normaliza primero
    
    Estrategia: 
    1. Convierte a formato estándar (yuv420p, h264)
    2. Aplica el filtro de crop/scale
    3. Guarda en formato compatible
    """
    try:
        # 1. Obtener información del video
        info = obtener_info_video(archivo_entrada)
        ancho = info['ancho']
        alto = info['alto']
        pix_fmt = info['pix_fmt']
        
        print(f"   📐 Video: {ancho}x{alto}, {pix_fmt}, {info['codec']}")
        
        # 2. Asegurar dimensiones pares (crítico para la mayoría de códecs)
        if ancho % 2 != 0:
            ancho -= 1
            print(f"   ⚠️ Ajustando ancho a {ancho} (debe ser par)")
        if alto % 2 != 0:
            alto -= 1
            print(f"   ⚠️ Ajustando alto a {alto} (debe ser par)")
        
        # 3. Calcular el filtro de crop/scale
        if modo_crop:
            # Calculamos el crop para formato vertical (9:16)
            ancho_nuevo = int(alto * 9 / 16)
            
            # Asegurar que sea par
            if ancho_nuevo % 2 != 0:
                ancho_nuevo -= 1
            
            if ancho_nuevo > ancho:
                # Video muy vertical: recortar alto
                alto_nuevo = int(ancho * 16 / 9)
                if alto_nuevo % 2 != 0:
                    alto_nuevo -= 1
                x = 0
                y = (alto - alto_nuevo) // 2
                ancho_nuevo = ancho
            else:
                # Recortar centro horizontal
                x = (ancho - ancho_nuevo) // 2
                y = 0
                alto_nuevo = alto
            
            # Asegurar que x sea par (requisito para algunos códecs)
            if x % 2 != 0:
                x -= 1
            if y % 2 != 0:
                y -= 1
            
            filtro = f"crop={ancho_nuevo}:{alto_nuevo}:{x}:{y}"
            print(f"   ✂️ Recortando a: {ancho_nuevo}x{alto_nuevo}")
        
        else:
            # Redimensionar con letterbox (mantener aspecto)
            filtro = "scale=608:1080:force_original_aspect_ratio=decrease,pad=608:1080:(ow-iw)/2:(oh-ih)/2"
            print(f"   📦 Redimensionando a 608x1080")
        
        # 4. Construir comando ROBUSTO
        comando = [
            "ffmpeg",
            "-i", archivo_entrada,
            "-ss", str(inicio),
            "-to", str(fin),
            
            # 🔑 CLAVE: Normalizar el formato de píxeles (evita errores)
            "-pix_fmt", "yuv420p",  # Formato más compatible
            
            # 🔑 CLAVE: Aplicar filtro
            "-vf", filtro,
            
            # 🔑 CLAVE: Codificar con perfil compatible
            "-c:v", "libx264",      # Códec universal
            "-profile:v", "baseline",  # Compatible con todos los reproductores
            "-level", "3.0",        # Nivel de compatibilidad
            
            # Configuración de calidad
            "-crf", "23",           # Calidad (18-28, menor = mejor)
            "-preset", "medium",    # Balance velocidad/calidad
            
            # Audio: copiar o convertir si es necesario
            "-c:a", "aac",          # Audio en formato universal
            "-b:a", "128k",         # Bitrate de audio
            
            # Sobrescribir y guardar
            "-y",
            archivo_salida
        ]
        
        # 5. Ejecutar con manejo de errores mejorado
        resultado = subprocess.run(comando, check=True, capture_output=True, text=True)
        print(f"   ✅ Clip generado exitosamente")
        
    except subprocess.CalledProcessError as e:
        print(f"   ❌ ERROR en FFmpeg:")
        print(f"   Código de error: {e.returncode}")
        
        # Mostrar el error más relevante
        if e.stderr:
            lineas_error = e.stderr.split('\n')
            print("   Últimas líneas del error:")
            for linea in lineas_error[-5:]:
                if linea.strip():
                    print(f"   {linea}")
        
        # Si falla, intentar con una versión MÁS SIMPLE (sin normalización)
        print("   🔄 Intentando método alternativo (sin normalización)...")
        cortar_video_simple(archivo_entrada, inicio, fin, archivo_salida, modo_crop)

def procesar_video(video, carpeta_salida, duracion_clip=60, modo_crop=True):
    """
    Función PRINCIPAL: orquesta todo el proceso
    
    video: ruta del archivo de entrada
    carpeta_salida: donde guardar los clips
    duracion_clip: duración máxima de cada clip (por defecto 60 segundos)
    modo_crop: True = recortar, False = redimensionar
    """
    print(f"📹 Procesando: {video}")
    
    # 1. Obtener duración total del video
    duracion_total = obtener_duracion(video)
    print(f"⏱️ Duración total: {duracion_total:.2f} segundos")
    
    # 2. Calcular los clips (lista de tuplas: inicio, fin)
    clips = calcular_clips(duracion_total, duracion_clip)
    print(f"📊 Se generarán {len(clips)} clips")
    
    # 3. Crear carpeta de salida si no existe
    Path(carpeta_salida).mkdir(parents=True, exist_ok=True)
    
    # 4. Procesar cada clip
    archivos_generados = []
    nombre_base = Path(video).stem
    
    for i, (inicio, fin) in enumerate(clips, 1):
        nombre_salida = f"{nombre_base}_clip_{i:02d}.mp4"
        ruta_salida = Path(carpeta_salida) / nombre_salida
        
        print(f"\n✂️ Cortando clip {i}/{len(clips)}: {inicio:.1f}s - {fin:.1f}s")
        
        # 🔑 ¡AQUÍ ESTÁ EL CAMBIO CLAVE!
        # Usamos cortar_video_universal en lugar de cortar_video
        cortar_video_universal(video, inicio, fin, str(ruta_salida), modo_crop)
        archivos_generados.append(ruta_salida)
    
    print(f"\n✅ ¡Completado! Se generaron {len(archivos_generados)} clips en {carpeta_salida}")
    return archivos_generados

# ============ EJECUCIÓN PRINCIPAL ============

if __name__ == "__main__":
    # Cambia esta ruta por la de tu video
    video_prueba = "C:/Users/ADMIN/Desktop/vide cut/guerra.mp4"
    carpeta_salida = "./output"
    
    if os.path.exists(video_prueba):
        try:
            procesar_video(video_prueba, carpeta_salida, modo_crop=True)
        except Exception as e:
            print(f"\n❌ Error general: {e}")
            print("\n💡 Sugerencias:")
            print("   - ¿FFmpeg está instalado? Prueba: ffmpeg -version")
            print("   - ¿El video está dañado? Prueba con otro video")
            print("   - ¿Tienes permisos de escritura en la carpeta?")
    else:
        print("❌ No encontré el video. Cambia la ruta en el código.")
        print("💡 Sugerencia: usa la ruta completa, ej: C:/Users/ADMIN/Videos/mi_video.mp4")