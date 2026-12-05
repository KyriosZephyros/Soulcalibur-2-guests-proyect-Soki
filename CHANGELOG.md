# Registro de cambios

Versiones del instalador (`soki_instalar.py`, "Listo (vNN)") y del exe (`soki_exe_vNN`). Desde la v83 van una por una;
las anteriores están resumidas por etapas.

## v102 a v168 — 2026-12-03 a 2026-12-05 (exe v54 a v57)
Resumen por temas (detalle en el historial de la conversación de desarrollo).
- **Exe v57:** consulta de script nueva (atrás y luego adelante dentro de N cuadros) para comandos como 4,6,A.
- **Comandos nuevos:** Whirlwind en 4,6,A (2 golpes, el 2º derriba; se quitó 6A,A); 6A con DoD `04_087`; salto en
  diagonal + A con `04_109`; 4,4,K con `04_089` (más rápida, pie derecho, empuja al rival hacia atrás).
- **Movimientos de Mitsurugi:** Mist Thrust (6B y 6B,B, con agarre al conectar), Autumn Requiem (6A+B, con agarre),
  Cold Stitch (2A+B), Double Scythe (paso lateral A,A, a los dos lados), Gates of Hell (B+G desde la izquierda) y su
  intento de agarre. Todos terminan pasando suave a la postura de Soki.
- **Agarres:** posiciones y orientación arregladas (Autumn Requiem ya no cambia de lado ni deja a Soki de espaldas; el
  final de los agarres queda mirando al rival). La orientación del cuerpo va en los huesos raíz, no en el giro de la raíz.
- **Guardia y agachado:** la espada no cambia de pose al agacharse y levantarse.
- **Caminata y carrera:** piernas de Mitsurugi espejadas, balanceo del torso, brazos que siguen al pecho, pies apoyados
  en el suelo y sonido de pasos.
- **Voces:** las copias de sonidos de Nightmare en otros bancos llevan lo mismo que su original (antes se mezclaban
  frases); planilla `voces_excel.py` para revisar y elegir las voces; los trajes conservan sus texturas.
- **Victorias:** las poses de victoria de Mitsurugi siguen con su animación de respiración en vez de quedar congeladas.

## v101 — 2026-12-03
- **B normal más rápido:** A,A,B y los dos B de A,A,A,A,B,B pegan en el cuadro 21 en vez del 31 (usan el ataque 0x7c de
  Nightmare; los cuadros del script, 10 antes) y la animación dura 10 cuadros menos.
- **B cargado solo con B mantenido:** hacen falta 16 cuadros seguidos (antes 14: un toque normal ya contaba).
- A,A,A,A,B → B cambia en el cuadro 30, después del golpe del primer B.

## v100 — 2026-12-03
- **B cargado que carga:** mientras se mantiene B, Soki queda arriba cargando (vuelve al cuadro 16 de su animación en
  el 26); al soltar, baja el golpe. El 2º argumento de "ir a registro" es el cuadro con que empieza (descubierto en el exe).
- El efecto de carga de Nightmare (sonido, voz y brillo) sale siempre al llegar arriba.

## v99 — 2026-12-03
- **Arreglo:** el primer B de A,A,A,A,B,B no pegaba: el 2º B lo cortaba en el cuadro 30, antes de su golpe (31-35).
- B cargado: la pausa arriba empieza antes; se le agrega el bloque de efectos de carga de Nightmare.

## v98 — 2026-12-03
- **Ninja Blade Rush** (en prueba): registro nuevo con la animación Y313 de Yoshimitsu, su avance y su giro, y su script
  adaptado a Nightmare; sale con B, A.
- Espacio: el B tardío y 6A,A se guardan a media tasa (como el B de Nightmare) para no pasar el tamaño máximo del archivo.

## v97 — 2026-12-03
- **B cargado nuevo** (registro propio): B mantenido en A,A,B, A,A,(pausa),B y A,A,A,A,B,B; reemplaza la postura de Nightmare.
- B normales con el ritmo de la v95, pero con una curva suave y la vuelta a la guardia a la velocidad de DoD.

## v96 — 2026-12-03
- B con "golpe fuerte": sube, pausa arriba y baja a la velocidad de *Dawn of Dreams* (antes todo estirado y lento).

## v95 — 2026-12-03
- 6A solo termina el giro del Whirlwind y vuelve a la postura.

## v94 — 2026-12-03
- El primer golpe de A,A pega (la animación 256 es el 1er golpe real).
- Las animaciones guardadas a media tasa (386) se alinean en cuadros del juego: el B ya no se ralentiza.
- 6A,A: ventana de 1 a 30.

## v93 — 2026-12-03
- Los golpes se alinean con los cuadros en que el juego hace pegar el ataque (tabla de ataques de Nightmare), con la
  punta de la espada por delante en esos cuadros.

## v90 – v92 — 2026-12-03
- **Lenguaje de scripts del juego entendido** (máquina de pila, 42 opcodes, nativas): desensamblador y ensamblador.
- **Comandos nuevos:** A,A,A; A,A,A,A; A,A,A,A,B; A,A,A,A,B,B; 6A,A (2º giro del Whirlwind).
- Continuaciones sin salto: los primeros cuadros de cada golpe salen de la pose del anterior.

## v89 — 2026-12-03
- Museum: el perfil de Soki con la pose `pl1000_04_016`.

## v83 – v88 — 2026-12-02 / 03
- Reinstalación sobre SoulCalibur II Recomp 1.0.0 (el exe pasa a la v48 – v53).
- **Agarre de la espada:** el juego posa a Soki con el esqueleto de su modelo (medido en el juego); el arma va en la
  mano derecha (exe v50: padre 9) y la mano izquierda se ajusta al mango (exe v51).
- Guardia al caminar adelante y atrás.

## v52 – v82 — 2026-11-29 / 30
- Animaciones de pelea de *Dawn of Dreams* en el moveset de Nightmare: postura, guardia (también agachado), salto,
  ataques A, B, Evil Eye, Double Grounder, Soul Charge.
- Intro y poses de victoria (de Mitsurugi por ahora).

## v20 – v51 — 2026-11-28
- Soki carga y pelea en su propio lugar (personaje 16, bloque 26), con su modelo, armadura y Lamentation.
- Menús: retrato, ícono, animaciones de la selección de personaje, voces de Soki (selección, VS, intro, victoria).

## v9 – v18 — 2026-11-27
- Primeras versiones del instalador: Soki agregado al archivo de invitados del recomp.

## Exe (runtime)
- **v53:** versión actual (arma en la mano derecha, ajuste de la mano izquierda, registro de movimientos).
- **v54 diag:** como la v53, pero además guarda las matrices de los huesos para depurar.
- **v48 – v52:** reinstalación sobre 1.0.0, agarre y mano izquierda.
