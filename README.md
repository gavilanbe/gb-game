# 🎮 Bestiario del Valle Brezo

Un mini-RPG estilo Game Boy que vive entero dentro de tu terminal. Explora el Valle Brezo, captura fámulos con tu cepo, entrena tu equipo y reta a los líderes... todo con estética verde monocroma de 160x144 píxeles y música chiptune generada al vuelo. 🌿

## ✨ Características

- 🗺️ Mundo explorable al estilo Pokémon clásico: Villa Brezo, Senda Raíz, la Cueva Eco y Ciudad Eco, con vista 10x9 que sigue al jugador.
- 🐾 Captura criaturas (fámulos) originales con un cepo, registra cada especie en un bestiario automático y arma tu equipo.
- ⚔️ Combates por turnos con NPCs, rivales (Darío), entrenadores (Lira, Mauro) y líder de gimnasio (Helia), con animaciones de ataque y fanfarrias.
- 🎨 Render propio con paleta GB+ de 5 tonos verdes, sprites 16x16 y arte 100% original (criaturas, mapas y personajes inventados).
- 🎵 Sintetizador chiptune de 4 canales (cuadrada, cuadrada, triangular y ruido) que compone música distinta por zona y efectos de sonido en directo.
- 💾 Sistema de guardado en disco para retomar la partida donde la dejaste.
- 🐍 Cero dependencias externas: solo Python estándar de la terminal.

## 🚀 Cómo jugar / ejecutar

Necesitas Python 3.10 o superior y una terminal que soporte color real (truecolor). El audio usa `afplay`, incluido en macOS.

```bash
# Clona el repositorio
git clone https://github.com/gavilanbe/gb-game.git
cd gb-game

# Lánzalo directamente
python3 game.py

# (opcional) instálalo como comando 'gb-game'
pip install .
gb-game
```

## 🎮 Controles

| Acción            | Teclas                          |
|-------------------|---------------------------------|
| Moverse           | `W` `A` `S` `D` o flechas       |
| Aceptar / Acción  | `Z` / `J` / `Espacio` / `Enter` |
| Cancelar / Atrás  | `X` / `K` / `Retroceso`         |
| Menú (Start)      | `Tab` / `P`                     |
| Salir             | `Q`                             |

## 🛠️ Tecnología

- 🐍 **Python 3.10+** sin dependencias externas (solo librería estándar).
- 🖥️ Render en terminal con secuencias ANSI de color verdadero (truecolor) y entrada en modo raw (`termios` / `tty`).
- 🎼 Audio chiptune sintetizado a mano (ondas cuadrada/triangular/ruido + ADSR), exportado a WAV y reproducido con `afplay`.
- 📦 Empaquetado con `pyproject.toml` / setuptools; assets snapeados a la paleta GB+ desde sprites de referencia.

## 📦 Parte de mi colección de juegos

Este es uno de mis juegos hobby. Forma parte de una colección de pequeños juegos que voy publicando por diversión. ¡Gracias por jugar! 💚
