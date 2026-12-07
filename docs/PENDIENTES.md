# NexoEmulator — Lista de pendientes

Lo tachado ya está hecho. Las ideas nuevas de Andrew se anotan aquí apenas las dice (con fecha).
Última actualización: 2026-12-07.

## 🔥 Ahora (lo siguiente)

### Ventana integrada (Hyprland anidado) — convertir la prueba en definitivo
La prueba funcionó (2026-12-05): Android a **200 Hz** dentro de una ventana con la barra acoplada.
- [x] ~~Que el lanzador «NexoEmulator» abra la ventana integrada en vez del modo actual~~ (2026-12-05, falta que Andrew lo pruebe)
- [x] ~~Adaptar el mapeador (hoy busca la ventana «Waydroid»; ahora es la ventana anidada y Android no ocupa todo el ancho: el cursor propio y los clics tienen que descontar la barra)~~ (2026-12-05, falta que Andrew lo pruebe)
- [x] ~~Nombre e ícono propios para la ventana~~ (2026-12-07: la barra de Caelestia muestra «NexoEmulator»; ícono por aquamarine.desktop. El título interno «aquamarine» está fijo en la librería)
- [ ] **Cursor** (Andrew, 2026-12-05): sobre Android desaparece; sobre la barra aparece otro cursor distinto al de Caelestia → ya se le pasa el tema `sweet-cursors` al Hyprland de dentro; falta confirmar que se ve sobre Android
- [x] ~~Pantalla completa de la ventana entera (la barra se oculta) y botón de la barra~~ (2026-12-05, falta que Andrew lo pruebe)
- [x] ~~Cerrar la ventana = cerrar el emulador (como ahora)~~ (2026-12-05, falta que Andrew lo pruebe)
- [x] ~~Copiar/pegar entre el escritorio y el emulador~~ (2026-12-07: puente de portapapeles) — falta que Andrew instale `python-pyclip` para que llegue hasta Android
- [x] ~~Botones de la barra que hablan con Hyprland (pantalla completa, cerrar, captura) apuntando a la ventana nueva~~ (2026-12-05, falta que Andrew lo pruebe)
- [ ] Decidir: ¿se mantiene la barra flotante actual como alternativa? (si no, retirarla)

### Panel de configuración en la barra (Andrew, 2026-12-05) — estilo BlueStacks / MSI Afterburner
- [x] ~~**Contador de FPS** del juego, opcional en pantalla~~ (2026-12-05: esquina superior izquierda, mide los FPS reales de la capa del juego)
- [x] ~~Panel ⚙ en la barra: densidad (DPI), volumen, frecuencia, info del sistema~~ (2026-12-05, primera versión)
- [x] ~~Tamaño de ventana (720p/900p/1080p) y límite de FPS~~ (2026-12-07)
- [x] ~~Contador de FPS en la posición que elija el usuario: esquinas superiores/inferiores y centro arriba/abajo (Andrew, 2026-12-05)~~ (hecho, falta que Andrew lo pruebe)
- [x] ~~Sensibilidad del mapeador en el panel: velocidad del cursor y cámara del juego abierto (Andrew, 2026-12-05)~~ (hecho, falta que Andrew lo pruebe)
- [x] ~~Mejorar la interfaz del panel: secciones con navegación lateral estilo BlueStacks (Andrew, 2026-12-05)~~ (hecho, falta que Andrew lo pruebe)
- [ ] Rendimiento: más opciones por definir con Andrew
- [x] ~~Ratón libre con el mapeador encendido, sin F1 (⚙ → Controles o F10 → Ajustes) (Andrew, 2026-12-07)~~ (falta que Andrew lo pruebe)
- [x] ~~Editor del mapeador (F10) acoplado: ya no tapa el juego (captura achicada + panel al lado) (Andrew, 2026-12-07)~~ (falta que Andrew lo pruebe)
- [ ] Editor del mapeador: más opciones como BlueStacks (Andrew, 2026-12-07 — «eso luego»)
- [x] ~~Accesos rápidos en ⚙ → Sistema: ajustes de Android, capturas, instalar APK~~ (2026-12-07)

## 📋 Te toca a ti (necesitan contraseña)
- [x] ~~Quitar el aviso «problema interno con el dispositivo»~~ — Andrew ya corrió arreglar-huella.sh; la causa real es la comprobación VINTF de Android (HALs de Waydroid): el lanzador ahora cierra el aviso solo al arrancar (falta verlo en vivo)
- [x] ~~Animación de arranque instalada~~
- [ ] Compartir Descargas con Android (botón «Instalar APK»): `bash ~/Documentos/NexoEmulator/tools/share-downloads.sh`
- [x] ~~Quitar DE RAÍZ el aviso «problema interno»~~ (2026-12-05: matrices VINTF corregidas — DRM opcional, SELinux 0, cualquier kernel 5.0-9.99. Confirmado por Andrew)
- [ ] Reactivar el servicio: `sudo systemctl enable --now waydroid-container`
- [ ] Instalar `python-pyclip` (copiar/pegar hasta Android): `sudo pacman -S python-pyclip`
- [ ] Recuperar la carpeta Descargas (la estropeó share-downloads.sh al correrlo dos veces; ya arreglado): `sudo chown andrew:andrew ~/Descargas`
- [x] ~~DBL va bien con libhoudini~~

## 🧩 Más adelante
- [ ] Botones de la barra: Andrew decide qué quitar o añadir
- [ ] Instalar desde el launcher también los datos OBB de los .xapk (hoy solo desde el PC)
- [ ] Launcher — detalles pendientes de la revisión: lista desordenada un instante en ráfagas de instalación; íconos que no se refrescan al actualizar una app; cuadrícula apretada en ventanas muy estrechas; dos «Ajustes» con Android en español; la fila salta al marcar «Juego»; contraste del color de acento como texto
- [ ] Prueba inestable `HomeScreenTest.showsInstalledSettingsApp` (depende del orden)
- [ ] Servicio de Discord con ruta fija; buscar Discord de Flatpak/Snap
- [ ] Revisión de código y fusionar la rama `ventana-integrada` (incluye `fase1b-instalar-apk` y `barra-lateral`) en `main`
- [ ] NexoHub: los cambios del mapeador siguen sin commit (como todo NexoHub)
- [ ] Hoja de ruta original: fase 2 (diagnóstico), 3 (botón Jugar), 4 (asistente de instalación), 5 (biblioteca), 7 (paquete AUR)
- [ ] El asistente de instalación debe aplicar solo: matriz VINTF (aviso «problema interno»), huellas completas, animación de arranque, reglas de Hyprland (opaca, modo juego) — que ningún usuario vea avisos raros (Andrew, 2026-12-05)

## 🚫 No se puede
- COD Mobile (Andrew, 2026-12-07): abre y se cierra solo. Su protección (Tencent) detecta el emulador (`GetEmulatorQualityLevel` → `exit Game Call`, sin error). No se intenta esconderlo: es saltarse el antitrampas y arriesga baneo. Opciones: móvil o GameLoop (Windows).

## ✅ Hecho
- ~~Waydroid instalado (Android 13 con Google Play) y traducción ARM~~
- ~~Identidad de Pixel 7~~ (falta el paso de las huellas, arriba)
- ~~DBL en horizontal y a pantalla completa~~
- ~~Mapeador de NexoHub en Waydroid: esquive con deslizar (A/D), mapas por juego, mapa vacío automático para juegos nuevos~~
- ~~Cursor propio del mapeador (joystick + clic a la vez sin cortes) y F1 para ocultar el ratón~~
- ~~Tecla Super pegada (dos veces) y joystick tras pausar~~
- ~~Honor of Kings: abre (libhoudini) y clics como toques~~
- ~~Launcher de Android: temas rojo/rosa oscuro y claro, ajustes (mostrar apps, marcar juegos), botón «Instalar APK», fondo de pantalla del tema, F11 ya no lo cierra~~
- ~~Lanzador «NexoEmulator»: abre el inicio, pantalla completa, cerrar la ventana cierra todo~~
- ~~Android ya no se congela por inactividad~~
- ~~Presencia de Discord («Jugando a NexoEmulator — juego»)~~
- ~~Volumen de Android con Ctrl+Alt+↑/↓/M~~
- ~~Velocidad del cursor del mapeador (F10 → Ajustes)~~
- ~~Instalar APK/XAPK/APKS/APKM con doble clic desde el PC~~
- ~~Quitar apps de teléfono y desactivar 18 servicios inútiles para jugar~~
- ~~Animación de arranque propia (generada; falta instalarla, arriba)~~
- ~~Barra lateral estilo BlueStacks (versión ventana flotante) y emulador opaco en ventana~~
- ~~Prueba de ventana integrada: Sway (60 Hz, descartado) → Hyprland anidado (200 Hz, funciona)~~
- ~~Ventana integrada definitiva: lanzador nuevo, barra acoplada que se oculta en pantalla completa, mapeador dentro~~
- ~~El escritorio se bloqueaba mientras se jugaba (Andrew, 2026-12-05): el emulador enciende el inhibidor de Caelestia mientras está abierto~~
- ~~Aviso si el servicio de Waydroid está apagado; sin el aviso rojo de start-hyprland en la ventana~~
- ~~La ventana del emulador se transparentaba en modo ventana (opacidad 0.95 de Caelestia): forzada a 1.0~~
- ~~Elegir si el emulador abre en pantalla completa o en ventana (⚙ → Pantalla) (Andrew, 2026-12-05)~~
