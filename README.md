# Planificación de un festival de cine — búsqueda exhaustiva

Proyecto de AP3. Hay que programar `P` películas en `S` salas de cine usando el **mínimo número de días**, respetando:

1. Dos películas **incompatibles** no se pueden proyectar el mismo día.
2. En una sala solo se puede proyectar **una película por día** (por tanto, como mucho `S` películas al día).

Es, en el fondo, un problema de **coloreado de grafos con capacidad**: cada película es un vértice, cada incompatibilidad una arista, cada día un color, y cada color puede tener como máximo `S` vértices.

## Tiempos máximos por algoritmo

| Algoritmo | Fichero | Tiempo máximo por instancia |
|---|---|---|
| Búsqueda exhaustiva | `exh.py` | **3 min** |
| Greedy | `greedy.py` | **5 s** |
| Heurística | *(pendiente)* | **1 min** |

## Estructura

```
.
├── exh.py              # Solución por búsqueda exhaustiva (backtracking + poda)
├── checker.py          # Validador de soluciones (port en Python de checker.cc)
├── checker/
│   ├── sample.inp      # Instancia de ejemplo
│   └── sample.out      # Salida de ejemplo
├── public_benchs/      # Instancias públicas: easy-*, med-*, hard-*
└── results.txt         # Valores óptimos de referencia de algunas instancias
```

## Formato de entrada

```
P                 # número de películas
<peli_1> ... <peli_P>
L                 # número de incompatibilidades
<peli_a> <peli_b> # L líneas, cada una un par incompatible
S                 # número de salas
<sala_1> ... <sala_S>
```

## Formato de salida

```
<tiempo en segundos, 1 decimal>
<número de días>
<peli> <día> <sala>     # una línea por película (los días empiezan en 1)
```

Ejemplo (`checker/sample.inp`):

```
0.0
3
2001-A-Space-Odyssey 1 Nuria
Raiders-of-the-Lost-Ark 1 Iluro
Star-Wars 2 Nuria
Terminator-2 2 Iluro
Tomb-Raider 3 Nuria
```

## Lógica de `exh.py`

### 1. Lectura (`read_input`)

- Se leen los nombres de las películas y se crea un diccionario `nombre → índice`, para trabajar con enteros en vez de strings.
- Las incompatibilidades se guardan como **lista de adyacencia con sets**: `restrictions[i]` es el conjunto de películas incompatibles con `i`. Usar `set` hace que comprobar `j in restrictions[i]` sea O(1).
- Las salas solo se guardan por nombre; en el algoritmo lo único que importa es cuántas hay (`n_rooms`).

### 2. Representación de una solución parcial

```python
schedule: list[set[int]]   # schedule[d] = películas proyectadas el día d
```

No se asigna sala durante la búsqueda: dentro de un día todas las salas son equivalentes, así que basta con saber **qué películas van cada día** y garantizar que no haya más de `n_rooms`. La sala se asigna al escribir la salida (la k-ésima película del día va a la k-ésima sala).

### 3. Validez (`is_valid`)

Poner la película `i` en el día `d` es válido si:

- el día `d` todavía tiene salas libres (`len(schedule[d]) < n_rooms`), y
- ninguna película ya programada ese día es incompatible con `i`.

### 4. Backtracking (`solve_schedule_exhaustive`)

`solve_rec(i)` decide dónde va la película `i` (las películas se asignan en orden `0, 1, ..., P-1`):

```
solve_rec(i):
    si días_abiertos >= mejor_solución:   ← PODA
        return
    si i == P:                             ← todas asignadas
        guardar como mejor solución
        return
    para cada día d ya abierto:
        si is_valid(i, d):
            poner i en d; solve_rec(i+1); quitar i de d
    abrir un día nuevo con solo {i}; solve_rec(i+1); cerrar ese día
```

Puntos clave:

- **Poda por cota (branch & bound):** si ya se han abierto tantos días como la mejor solución encontrada, esa rama no puede mejorar y se corta. La cota inicial es `P + 1` (peor caso: una película por día, más uno).
- **Ruptura de simetrías:** una película solo puede ir a un día *ya abierto* o abrir *exactamente un día nuevo*. Así no se generan soluciones equivalentes que solo se diferencian en la numeración de los días (el día 1 y el día 3 intercambiados, etc.), lo que reduce muchísimo el árbol de búsqueda.
- **Orden de exploración:** primero se prueban los días existentes y después el día nuevo, así se tiende a encontrar pronto soluciones con pocos días y la poda actúa antes.
- Al terminar, la mejor solución encontrada es **óptima**, porque se ha recorrido (o podado con garantías) todo el espacio de búsqueda.

### 5. Salida (`print_result`)

Se mide el tiempo con `time.perf_counter()` alrededor de la búsqueda y se escribe el fichero con el formato de arriba.

### Complejidad

Exponencial en el peor caso (es un problema NP-difícil, como el coloreado de grafos). En la práctica:

| Instancias | Resultado |
|---|---|
| `easy-*` | Todas resueltas en ≤ 0.1 s y validadas con el checker |
| `med-*` / `hard-*` | No terminan en un tiempo razonable con búsqueda exhaustiva pura |

> **Pendiente:** ahora mismo la salida solo se escribe al final. Para instancias grandes conviene escribir el fichero cada vez que se encuentra una solución mejor (hay un comentario `# write output file` marcando el sitio), así si se corta la ejecución por tiempo queda la mejor solución hasta el momento.

## Uso

Requiere Python 3.9+ (sin dependencias externas).

```bash
python exh.py <entrada.inp> <salida.out>
```

Ejemplo:

```bash
python exh.py checker/sample.inp out/sample.out
```

## Cómo testear con el checker

`checker.py` comprueba que una salida sea **válida** (no que sea óptima):

```bash
python checker.py <entrada.inp> <salida.out>
```

Imprime `OK` (código de salida 0) o un mensaje de error seguido de `FAILED` (código 1). Comprueba que:

- todas las películas aparecen exactamente una vez y los nombres de película y sala existen;
- los días son ≥ 1;
- no hay dos películas incompatibles el mismo día;
- no hay dos películas el mismo día en la misma sala;
- el número de días de la cabecera coincide con el día máximo usado.

### Ejemplo completo

```bash
mkdir -p out
python exh.py checker/sample.inp out/sample.out
python checker.py checker/sample.inp out/sample.out   # → OK
```

### Probar todas las instancias fáciles (bash)

```bash
mkdir -p out
for f in public_benchs/easy-*.inp; do
  b=$(basename "$f" .inp)
  python exh.py "$f" "out/$b.out"
  echo "$b  días=$(sed -n 2p out/$b.out)  $(python checker.py "$f" "out/$b.out")"
done
```

### Lo mismo en PowerShell

```powershell
New-Item -ItemType Directory -Force out | Out-Null
Get-ChildItem public_benchs\easy-*.inp | ForEach-Object {
  $o = "out\$($_.BaseName).out"
  python exh.py $_.FullName $o
  "$($_.BaseName)  días=$((Get-Content $o)[1])  $(python checker.py $_.FullName $o)"
}
```

Para comprobar además que el número de días es el **óptimo**, compáralo con `optimal.txt`.

## Benchmark y óptimos de referencia

- `optimal.txt`: óptimo de cada instancia de `public_benchs/`, calculado con `bench/optimal.py` (coloreado de grafos con capacidad resuelto con OR-Tools CP-SAT, `pip install ortools`). Columnas: `instancia P S lb ub estado`; si `estado = OPTIMAL`, `lb == ub` es el óptimo demostrado, si es `BOUNDS` solo se conoce el intervalo.
- `bench/bench.py`: ejecuta un solver sobre todas las instancias con un límite de tiempo, lo valida con el checker y compara con `optimal.txt`.

```bash
python bench/bench.py greedy.py --limit 5
python bench/bench.py exh.py --limit 180 --jobs 4
```
