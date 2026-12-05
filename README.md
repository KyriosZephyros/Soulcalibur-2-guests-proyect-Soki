# Personaje Soki para SoulCalibur II Recomp

Mod que agrega a **Soki (Hideyasu Yuki)**, de *Onimusha: Dawn of Dreams*, como personaje nuevo en
[SoulCalibur II Recomp](https://github.com/tmcleroy/soulcalibur2-recomp) 1.0.0, en su propio lugar de la selección
(personaje 16), sin reemplazar a nadie.

<p align="center">
  <img src="docs/soki_full.png" height="320" alt="Soki con Lamentation">
  <img src="docs/retratos_soki.png" height="160" alt="Retratos de Soki">
</p>

- **Modelo propio:** Soki con su armadura y su espada Lamentation, sacado de *Dawn of Dreams* y ajustado en Blender.
- **Animaciones propias:** postura, guardia, salto, ataques y pose del Museum, extraídas de los archivos de *Dawn of Dreams* y adaptadas al esqueleto de SC2 (las presentaciones y victorias usan por ahora las de Mitsurugi y Nightmare).
- **Voces y menús:** voces de Soki, retrato, ícono y animaciones de la selección de personaje.
- **Moveset:** usa la base de Nightmare (estilo de espada grande), con comandos nuevos y movimientos de Mitsurugi y Yoshimitsu.
- **Caminata:** las piernas de Mitsurugi (espejadas) con el torso y los brazos de Soki.

> Estado: **en desarrollo** (instalador v168, exe v57). Ver el [registro de cambios](CHANGELOG.md).

## Moveset actual

| Comando | Movimiento | Animación |
|---|---|---|
| A | Corte horizontal | DoD `wp1000_06_080` |
| A,A | 2º corte | DoD `wp1000_06_081` |
| A,A,A / A,A,A,A | 3º y 4º corte (comandos nuevos) | DoD `06_082` / `06_083` |
| A,A,B | Golpe B (pega en el cuadro 21) | DoD `06_082` |
| A,A,A,A,B / …,B,B | B y 2º B (comandos nuevos) | DoD `06_084` / `06_123` |
| B mantenido (en esos B) | **B cargado**: carga mientras se mantiene B, con el efecto de carga, y golpea al soltar | DoD `06_082` |
| A,A,(pausa),B | B tardío | DoD `06_082` |
| 6A | Corte adelante | DoD `pl1000_04_087` |
| 4,6,A | Whirlwind (2 golpes; el 2º derriba) | DoD `pl1000_04_104` |
| Salto en diagonal, A | Corte en el aire | DoD `pl1000_04_109` |
| 4,4,K | Patada que lanza al rival hacia atrás | DoD `pl1000_04_089` |
| 6B / 6B,B | Mist Thrust (agarre si conecta) | Mitsurugi |
| 6A+B | Autumn Requiem (agarre si conecta) | Mitsurugi |
| 2A+B | Cold Stitch | Mitsurugi |
| Paso lateral, A,A | Double Scythe | Mitsurugi |
| B+G (desde la izquierda) | Gates of Hell | Mitsurugi |
| Evil Eye, Double Grounder… | | DoD `pl1000_04_086`, `04_105`, `04_122` |
| B, A | Ninja Blade Rush (en prueba) | Yoshimitsu `Y313` |

![Ataques](docs/gifs/soki_B_v97.gif)

## Instalar

Necesitas **SoulCalibur II Recomp 1.0.0** funcionando y Python 3.

1. **Exe del mod:** descomprime `exe/soki_exe_v57.zip` y reemplaza `soulcalibur2.exe` en la carpeta del juego
   (guarda el original). Es el runtime del recomp con el [parche de Soki](runtime/soki_runtime_1.0.0.patch).
2. **Datos de Soki:** en PowerShell, desde la carpeta de este repositorio:
   ```powershell
   python .\instalador\soki_instalar.py
   ```
   Debe decir `Listo (v168)`. Escribe Soki en `%APPDATA%\Soulcalibur II\guest\guests-root.olk` y guarda tu archivo
   anterior como `guests-root.SINSOKI.olk`.
3. Para quitarlo: `python .\instalador\soki_instalar.py --quitar`.

## Cómo funciona

- **Datos:** Soki va en el bloque 26 del archivo de invitados (`guests-root.olk`) del recomp. El instalador agrega sus
  piezas (modelo, armas, movimientos, sonidos, menús) al final del archivo y apunta las tablas de personajes y de menús a ellas.
- **Movimientos:** el archivo de movimientos (`e28`) es el de Nightmare, con las animaciones reemplazadas por las de Soki
  (`herramientas/soki_pelea.py`, `soki_movs.py`) y comandos nuevos escritos en el lenguaje de scripts del juego
  (`herramientas/vm/`: desensamblador, ensamblador y comandos). Detalles en [docs/notas_comandos.md](docs/notas_comandos.md).
- **Runtime:** el parche del exe pone el arma en la mano derecha de Soki, ajusta la mano izquierda al mango, carga sus
  voces y escribe el [registro del juego](docs/registro.md) para depurar.

## Contenido

| Carpeta | Qué hay |
|---|---|
| `instalador/` | `soki_instalar.py` y los datos de Soki (`soki_datos/*.bin`) |
| `exe/` | El exe del recomp con el parche de Soki (v57) |
| `runtime/` | El parche del runtime contra SoulCalibur II Recomp 1.0.0 |
| `herramientas/` | Scripts de Python que generan los datos (rutas fijas de mi entorno: hay que ajustarlas) |
| `modelo/` | Modelo de Soki y de Lamentation (`.vmx`) |
| `docs/` | Notas técnicas, registro del juego, GIFs y capturas |

## Créditos y aviso

Mod de fans sin fines de lucro, hecho por **Kal** ([KyriosZephyros](https://github.com/KyriosZephyros)).
*SoulCalibur II* es de Bandai Namco y *Onimusha: Dawn of Dreams* de Capcom; los modelos, animaciones y sonidos
pertenecen a sus dueños. Basado en [SoulCalibur II Recomp](https://github.com/tmcleroy/soulcalibur2-recomp).
Necesitas tus propias copias del juego para que el mod funcione, el mod seguira sujeto a cambios.
