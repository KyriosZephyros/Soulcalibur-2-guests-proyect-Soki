# Registro del juego (game.log)

El exe del mod escribe en `%APPDATA%\Soulcalibur II\logs\game.log` cada animación que empieza un luchador mientras
Soki está en la pelea. Se escribe completo al **cerrar el juego**.

```powershell
Select-String -Path "$env:APPDATA\Soulcalibur II\logs\game.log" -Pattern "layer 2" | Select-Object -Last 40
```

Cada línea dice el personaje (`char 16` = Soki; el otro número es el rival) y la animación (`#NNN`):

```
recomp sc2: fight motion mode 7 char 16 layer 2 motion 0x1ff (#511) from 0x3f5ee
```

## Animaciones de Soki

| # | Movimiento |
|---|---|
| 319 / 256 | A / 1er golpe de A,A |
| 409 | 2º golpe de A,A |
| 386 | B de A,A,B |
| 197 | B tardío (A,A,(pausa),B) |
| 343 / 508 | 6A / 6A,A |
| 509 / 510 | A,A,A / A,A,A,A |
| 511 / 512 | A,A,A,A,B / …,B,B |
| 513 | B cargado |
| 514 | Ninja Blade Rush |
| 493 | Evil Eye |
| 400 | Soul Charge |
| 298 / 286 / 287 | Postura de Nightmare (B mantenido, antes de la v97) |

Si después de un golpe de Soki aparece una línea del rival (otro `char`), el golpe le pegó: por ejemplo `#383`/`#393`
tras A,A, o `#456` tras un B.

Para ver otros personajes (por ejemplo Yoshimitsu como jugador 1), basta con que Soki sea el otro jugador.
