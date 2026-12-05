# Comandos de SC2 (para agregar Ninja Blade Rush a Soki)

## Datos de movimiento (pieza 28, parte 0)
- Cabecera: u16 @2 = nº de movimientos (Nightmare 2113, Yoshimitsu 1974, Mitsurugi 2033); u16 @0x2a = 572 (tabla C).
- @0x30: 8 u32 = inicio de secciones: A movimientos (96 B c/u), B script, C (tabla, 572 entradas), D, E…
- Registro de movimiento (96 B): u16 @0 = animación (0xffff ninguna); @0x50 u32 = offset del script en B;
  @0x54 u32, @0x58 u16 (crece con el índice: ¿ataque?), @0x5a u16.
- id de movimiento en el juego = (banco << 12) | índice; banco → struct de 0xa4 B en [jugador+0x2764] + banco*0xa4:
  +0x30 = registros, +0x34 = script (B), +0x38 = otra tabla.
- 0x3E310(jugador, id) = puntero al script del movimiento (B + reg[0x50]).

## Intérprete del script: 0x9A900(jugador, script) → 0x9A0B0
- Máquina de pila; opcode = byte & 0x7f (0..0x3c), tabla de saltos en 0x9A804; operandos de 16 bits big-endian.
- 0x3CF6E4 = pila; 0x3CF6D8 = variables (0x3CF2D8 + byte0_del_script*0x200).
- Siguiente paso: desensamblar los 61 opcodes, decodificar el script neutral de Yoshimitsu, encontrar la
  comprobación del input bA (Ninja Blade Rush = registro 350, animación Y313; B = registro 188/305, Y133)
  y la equivalente en Nightmare; después: agregar registro + animación + datos de ataque + rama en el script.

## Nightmare (registro de Practice)
- A 319 (reg 282), A,A 256, A,A,B 409, Evil Eye 493, Double Grounder 319→111→115, Soul Charge 400,
  B 255 (Splitter), [B] → 298/286/287 (NLS), Quick Spin Slash 343, 432 ¿2A+B o A+B?

## v90: el script entendido (vm/sc2vm.py, vm/comandos.py)
- Opcodes: 9/11 imm16, 10 ld var, 25 st var, 12-24 aritmética, 31-36 comparaciones, 37 call(nativa, argc) (tabla
  0x337020, 37 nativas), 40 jz, 41 jnz, 42 jmp, 2 end, 8 abort; bit 7 = empujar el resultado. Saltos desde el inicio.
- Nativa 1 = consulta (0xDACA0, switch en el primer argumento): (6, botones) apretado ahora (1 = A, 2 = B, por
  bA de Yoshimitsu: B 0-8 + A -> 350); (8, a, b) cuadro de la animación entre a y b; (8, f) en el cuadro f.
- Nativa 7 = ir al registro (destino, 0, cuadro) / (destino, 0x7800) / (destino).
- Cadena A de Nightmare: 282 (319) -A 1-15-> 393 (256, conector, pasa solo a 558 en 1-21) -> 558 (409) -B 1-30-> 395
  (386) / -B 31-48-> 559 (197). Evil Eye 571 (493) desde 282 con (2, 0x1008) en 1-9.
- Bancos en la parte 0: 4 x 0xa4 (+0x30 registros, +0x34 scripts, +0x38, +0x3c); los bancos 1-3 son vistas de la
  tabla del 0 (índices 2069, 571, 1577). Registros nuevos al final de la tabla del 0 (lo demás se corre).
- v90: A,A,A = registro 2113 (copia de 558, anim 508 = 06_082), A,A,A,A = 2114 (anim 509 = 06_083).
- v91: 6A,A = registro 2115 (copia de 286, anim 04_104 cuadros 30+); 6A (343) = 04_104 cuadros 0-35 y vuelta a la postura. 286 ya tenía 6[A] (A sostenido 17 cuadros, consulta 32) -> 207.
- v93: cuadros activos de cada golpe = tabla de ataques (banco +0x38, 96 B; registro +0x58 = índice, 0x1000 = otra tabla): u16 27/28 = primer/último cuadro (319: 16-20, 409: 22-27, 386: 31-35, 197: 41-44, 343: 12-18, 493: 11-12). Antes los estimaba por la punta de Nightmare (386 mal: 16-22). Nuevos: A,A,A,A,B = 2116 (06_084, copia de 395), su B = 2117 (06_123). e28 2,820,608 B (Mitsurugi 2,829,952: tope probable).
- v94: el 1er golpe de A,A es el 393 (anim 256, ataque 113, cuadros 17-20), no un conector: 256 = 06_080. Los cuadros del ataque son del juego; la 386 guarda 1 de cada 2 (flag 4: 83 cuadros, 42 guardados) -> convertir. Registros y animaciones nuevas SÍ pegan (prueba 2: A,A,A con anim 409 y A,A,A,A con anim nueva pegan). 6A,A: ventana 1-30.

## v98: Ninja Blade Rush
- Yoshimitsu: B de pie (188, Y133) y 8B/7B/9B (196/205/213): A en los cuadros 0-8 -> 350 (Y313) al instante (0x7800).
- Soki: registro nuevo 2119 (copia del 315 de Nightmare, ataque 0x28: activo 17-18, h26 16 como el 0x8c de Yoshi),
  script = el 350 de Yoshi con 12375 -> 12376 y sin la rama al 181 (su continuación). Rama en el 283 (B de pie, 255):
  A en 0-8 -> 2119. Animación 514 = Y313 copiada (copiar_sc2 'pose', con su avance y su giro r1[3]), a media tasa.
- Espacio: 197 y 6AA (508) a media tasa (marca 4). e28 2828928 (tope 2829952).
- Pista 1, 4º valor: giro de la raíz (vueltas*65536); sc2pose.pose no lo aplica.
