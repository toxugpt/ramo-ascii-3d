# Dalias eternas

Escultura ASCII 3D interactiva en tiempo real, sin vídeo, imágenes ni dependencias externas. Siete dalias procedurales, envoltorio, lazo y mariposa animada. Canvas 2D con proyección tridimensional y z-buffer.

- Arrastrar: rotar el ramo.
- Pellizcar o rueda: zoom; también botones +/−.
- Tocar flores: expansión animada de pétalos.
- Tocar la mariposa: cambia su vuelo.
- Pausar giro y restablecer vista.
- Teclado: flechas, +/− y espacio.

Abrir index.html directamente o ejecutar `python -m http.server 8000`. La versión Python original se conserva en ramo_ascii.py como archivo histórico (render anterior de rosas y lirios); la web nueva utiliza JavaScript para interacción en vivo.

GitHub Pages: Settings → Pages → Source → GitHub Actions. El workflow publica index.html directamente.
https://toxugpt.github.io/ramo-ascii-3d/
