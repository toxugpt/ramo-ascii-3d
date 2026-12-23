# Flores que nunca se marchitan

Arte generativo ASCII en 3D: un ramo de rosas y lirios que gira 360° con una mariposa animada. La web reproduce el vídeo generado con Python; no necesita servidor.

## Publicación
En Settings → Pages → Build and deployment → Source, selecciona **GitHub Actions**. En Actions, ejecuta el workflow **Build and deploy ASCII bouquet** si no se ha ejecutado correctamente. El workflow renderiza 120 fotogramas, genera un MP4 optimizado y publica la web.

URL prevista: https://toxugpt.github.io/ramo-ascii-3d/

## Generar localmente
```bash
pip install numpy pillow
python ramo_ascii.py --preview preview.png
python ramo_ascii.py --gif ramo_ascii.gif --frames 120
ffmpeg -i ramo_ascii.gif -vf "fps=25,format=yuv420p" -c:v libx264 -crf 20 -movflags +faststart -an ramo.mp4
python -m http.server 8000
```

Abre http://localhost:8000. Para ver ASCII animado directamente en terminal: `python ramo_ascii.py --terminal`.
