# Auditoría del cierre financiero

## Diagnóstico inicial

La primera ejecución de `python -m pytest` registró 4 pruebas aprobadas, 8 fallidas y 3 omitidas. Las tres pruebas nuevas también fallaron antes de los cambios.

- **Acceso a cuentas.** Las pruebas visibles devolvieron datos de una cuenta ajena y de una inactiva. La prueba nueva mostró que una mutación de Empresa A podía agregar un movimiento a la cuenta de Empresa B en los datos locales de demostración. La hipótesis fue que la validación compartida solo verificaba el permiso y la existencia de la cuenta.
- **Saldos.** El navegador mostró cuatro filas, apertura de $1,000.00 y cierre de $11,249.00 para Banco del 1 al 7 de noviembre de 2026. El código empezaba desde el saldo base, incluía un movimiento inactivo y recorría únicamente las fechas con registros.
- **Doble envío.** El botón devolvió `tx-100` y `tx-101` en el primer intento desde un servidor recién iniciado. La hipótesis fue que el almacén guardaba la llave como dato pero nunca la consultaba antes de insertar.
- **Orden de las respuestas.** En Chrome, el período del 4 al 7 apareció primero y luego fue reemplazado por el del 1 al 7. Cada respuesta actualizaba la pantalla al llegar, sin comprobar si seguía vigente.

Orden de trabajo: aislamiento, reglas de saldos, idempotencia y actualización del dashboard. El acceso va primero porque una consulta o una escritura con permisos incorrectos afecta los datos de otra empresa.

## Ejecución local

Se necesita Git y Python 3.10 o superior. La entrega se comprobó con Python 3.13.7. Desde una terminal:

```bash
git clone https://github.com/mateomartin21/examen-dashboard-financiero.git
cd examen-dashboard-financiero
python -m venv .venv
```

En Windows PowerShell, activa el entorno con `.\.venv\Scripts\Activate.ps1`. Si PowerShell bloquea la activación, ejecuta los comandos siguientes con `.\.venv\Scripts\python.exe` en lugar de `python`. En macOS o Linux, usa `source .venv/bin/activate`.

```bash
python -m pip install -r requirements.txt
python -m pytest
python -m uvicorn app.main:app --reload
```

Abre <http://127.0.0.1:8000>. Si el puerto está ocupado, agrega `--port 8001` al iniciar y abre <http://127.0.0.1:8001>. No hay variables que configurar. El almacén se reinicia al detener y volver a iniciar el servidor.

En el dashboard puedes elegir Ana (`admin-empresa-a`, lectura y escritura), Carlos (`consulta-empresa-a`, lectura), Beatriz (`admin-empresa-b`, lectura y escritura) o Samuel (`sin-lectura-empresa-a`, sin permisos financieros). Para reproducir las consultas de `operaciones.graphql` en <http://127.0.0.1:8000/graphql>, agrega `{"Authorization":"Bearer admin-empresa-a"}` en **Headers**. Son tokens de demostración.

## Correcciones y comprobaciones

- **1. Aislamiento.** Ambas operaciones pasan por `get_account_for_session`, que exige `accounts.read` y comprueba que la cuenta exista, esté activa y pertenezca a la empresa de la sesión. Centralizar la validación evita que la consulta y la mutación apliquen reglas diferentes. Una cuenta ajena, inexistente o cerrada recibe `Cuenta no disponible`. Las pruebas verifican el acceso permitido, el acceso denegado y que una escritura rechazada deja intactos los movimientos.
- **2. Serie financiera.** Se recorren los movimientos activos de la cuenta una vez. Los anteriores afectan el saldo inicial y los del período se agrupan por fecha. Después se genera un punto por día y se actualiza el acumulado con `Decimal`. Recorrer solo las fechas de los movimientos dejaría fuera los días sin actividad. Las pruebas verifican Banco, Caja, Ahorro y un intervalo de un día con movimientos antes y después.
- **3. Idempotencia.** Cada llave pertenece a una empresa. Dentro del mismo bloqueo se busca la llave, se comparan cuenta, fecha, tipo e importe normalizados, y solo se inserta cuando la llave es nueva. Una llave global haría que empresas independientes pudieran bloquearse entre sí por coincidencia. Las pruebas verifican el mismo ID, el rechazo cuando cambian los datos y la aceptación de otra llave para los mismos datos.
- **4. Respuestas fuera de orden.** Cada carga de cuentas o de serie recibe un número de secuencia. Solo la carga vigente puede mostrar datos o errores. La anterior puede terminar en el servidor y su respuesta se descarta. Cancelar con `AbortController` reduciría trabajo en el navegador, pero distinguir la cancelación de un error añadiría manejo para esta demostración. En Chrome, con Ana, inicia el período del 1 al 7 con retraso de 1.2 segundos y enseguida consulta del 4 al 7 sin retraso. Tras terminar ambas peticiones quedan cuatro filas, del 4 al 7. También se comprobó que un error atrasado conserva el resultado reciente y que cambiar a Samuel impide mostrar la serie de la sesión anterior.
- **5. Pruebas propias.** Los tres casos comprueban un período de un solo día, una escritura entre empresas rechazada sin efectos y un reintento con importe, tipo y llave escritos de manera distinta pero equivalentes al normalizarlos. Se reutilizaron los datos y las operaciones de prueba para comprobar condiciones adicionales con la misma API.
- **6. Documentación.** Se registraron los resultados iniciales y finales, los comandos de ejecución y la prueba en navegador. Remitir únicamente a las instrucciones originales habría dejado fuera los resultados observados y los pasos para comprobar las correcciones.

## Resultados

- `python -m pytest` devuelve **15 pruebas aprobadas**, sin fallas ni omisiones. Puede aparecer un aviso de deprecación de Starlette.
- Banco, del 1 al 7 de noviembre de 2026, abre en **$1,200.00** y cierra en **$1,450.00**. El 3 de noviembre tiene ingresos, egresos y neto de $0.00, porque ese día solo hay un movimiento inactivo. El saldo permanece en $1,400.00.
- El primer doble envío después de reiniciar el servidor devolvió `tx-100` en ambas respuestas y elevó el saldo final de Banco una sola vez, a $1,460.00.

### Evidencias

- Banco del 1 al 7 de noviembre, con siete filas y cierre de $1,450.00. [Captura de la serie](evidencias/01-serie-banco.png)
- El período del 4 al 7 permanece visible después de que termina la consulta anterior de 1.2 segundos. [Captura de la consulta vigente](evidencias/02-consulta-vigente.png)
- El doble envío devuelve `tx-100` dos veces y el cierre sube de $1,450.00 a $1,460.00. [Captura del doble envío](evidencias/03-doble-envio.png)
- La sesión de Samuel recibe `Permiso insuficiente` y la tabla queda vacía. [Captura de la sesión sin permisos](evidencias/04-sesion-sin-permisos.png)
- Resultado de las 15 pruebas, incluidos los casos de lectura y escritura entre empresas. [Salida de pytest](evidencias/05-pytest.txt)

## Avisos de saldo negativo

Usaría una cola para el procesamiento interno y SSE para entregar avisos al navegador. Al guardar un movimiento, se registra un evento pendiente en la misma transacción de base de datos. Un proceso publica el evento en la cola, y un consumidor calcula el saldo. Si la cuenta pasa de un saldo mayor o igual a cero a uno negativo, el consumidor registra el aviso y el servidor lo entrega por SSE a las sesiones autorizadas de esa empresa.

La cola permite que el productor y el consumidor trabajen y reintenten a ritmos distintos. SSE sirve para enviar avisos del servidor al navegador en una sola dirección. Polling generaría consultas incluso cuando no hay avisos, y WebSocket añadiría un canal de vuelta que el flujo descrito no requiere.

Si el consumidor de la cola se desconecta, los eventos pendientes se conservan y se vuelven a entregar. Si el navegador se desconecta, puede reconectarse con `Last-Event-ID` para recuperar los avisos guardados desde el último que recibió. Una restricción única por ID de evento y tipo de aviso impide repetir el efecto cuando la cola reentrega un evento. El navegador puede deduplicar por ID de aviso si recibe el mismo aviso de nuevo.

## Uso de IA

Se usó IA para diagnosticar las fallas, preparar las correcciones y las pruebas, ejecutar las comprobaciones y redactar este README. Durante la revisión se amplió la primera estrategia de secuencia a la carga de cuentas y al manejo de errores. Así también se cubren las respuestas atrasadas que fallan o pertenecen a una sesión anterior. Se comprobó con `pytest` y con interacciones en Chrome antes y después de los cambios.

Proyecto base del examen: [Gimer0x/proyecto-base](https://github.com/Gimer0x/proyecto-base).
