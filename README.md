<div align="center">

<img src="docs/screenshots/01-title.png" alt="FÁMULO — pantalla de título estilo Game Boy en verde monocromo" width="420">

# 🎮 Bestiario del Valle Brezo

**Un mini-RPG captura-monstruos estilo Game Boy que vive entero dentro de tu terminal: 160x144 píxeles, verde monocromo y chiptune generado al vuelo.**

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=flat-square&logo=python&logoColor=white)
![truecolor](https://img.shields.io/badge/ANSI-truecolor-89A257?style=flat-square)
![terminal](https://img.shields.io/badge/terminal-game-222222?style=flat-square&logo=gnometerminal&logoColor=white)
![MIT](https://img.shields.io/badge/Licencia-MIT-green?style=flat-square)

</div>

---

## Qué es esto

**Bestiario del Valle Brezo** (título en pantalla: **FÁMULO**) es un RPG de captura de criaturas inspirado en los clásicos de Game Boy, renderizado por completo en la terminal con la inconfundible **paleta verde monocroma de 5 tonos** y resolución nativa de **160x144 píxeles** (dibujada con medio bloque `▀` y color ANSI verdadero). Exploras un mundo al estilo Pokémon clásico, capturas *fámulos* originales con tu cepo, los registras en un bestiario automático, entrenas tu equipo y retas a entrenadores y al líder de gimnasio. Todo con arte 100% original y música chiptune sintetizada en directo.

## 📖 La historia

Comienzas tu aventura en **Villa Brezo**: el **Prof. Arcón** te espera en su laboratorio para entregarte tu primer fámulo. Desde ahí recorres la **Senda Raíz**, la **Cueva Eco** y **Ciudad Eco**, capturando criaturas, completando tu bestiario y midiéndote en combate con tu rival **Darío**, los entrenadores **Lira** y **Mauro**, y finalmente la líder de gimnasio **Helia**. Cada zona tiene su propia música y su propio ecosistema de fámulos por descubrir.

## 🎮 Cómo se juega

| Acción | Teclas |
|--------|--------|
| Moverse | `W` `A` `S` `D` o flechas |
| Aceptar / Acción (A) | `Z` / `J` / `Espacio` / `Enter` |
| Cancelar / Atrás (B) | `X` / `K` / `Retroceso` |
| Menú (Start) | `Tab` / `P` |
| Salir | `Q` |

## 🚀 Cómo ejecutar

```bash
python3 game.py
```

Opcionalmente puedes instalarlo como comando `gb-game`:

```bash
pip install .
gb-game
```

> Requiere **Python 3.10+** y una terminal con **color verdadero (truecolor)** y al menos **160 columnas x 74 filas**. La primera ejecución genera la banda sonora chiptune (unos segundos) y la cachea; las siguientes son inmediatas. El audio usa `afplay` (macOS); puedes desactivarlo con `--no-audio`. Sin dependencias externas.

## 📸 Captura

<div align="center">

<img src="docs/screenshots/02-play.png" alt="Interior del laboratorio en el overworld estilo Game Boy con caja de diálogo" width="420">

</div>

## 🛠️ Bajo el capó

- 🐍 **Python 3.10+** sin dependencias externas (solo librería estándar).
- 🖥️ **Render en terminal** con secuencias ANSI de color verdadero (truecolor) y medio bloque `▀`, mapeando un framebuffer de 160x144 a la paleta GB+ de 5 tonos verdes. Entrada en modo *raw* con `termios` / `tty`.
- 🐾 **Captura de criaturas** (fámulos) con cepo, bestiario automático (vistos/capturados) y gestión de equipo.
- ⚔️ **Combates por turnos** contra NPCs, rivales, entrenadores y líder de gimnasio, con animaciones de ataque, evoluciones y fanfarrias.
- 🎵 **Sintetizador chiptune de 4 canales** (dos cuadradas, triangular y ruido) con envolventes ADSR, música distinta por zona, exportado a WAV y reproducido con `afplay`.
- 💾 **Guardado en disco** (`save.json`) para retomar la partida; mapas en `gb/maps.json` y datos/sprites/quests modularizados en el paquete `gb/`.
- 📦 Empaquetado con `pyproject.toml` / setuptools.

## 📦 Créditos

Creado por [@gavilanbe](https://github.com/gavilanbe) — uno de sus juegos hobby, parte de su colección de pequeños juegos de terminal. Arte, criaturas y música, todo original. 💚

## 📄 Licencia

Distribuido bajo la licencia [MIT](LICENSE).
