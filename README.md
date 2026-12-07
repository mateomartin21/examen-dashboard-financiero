# Auditoría del cierre financiero

## Diagnóstico inicial

La primera ejecución de `python -m pytest` registró 4 pruebas aprobadas, 8 fallidas y 3 omitidas. Las tres pruebas nuevas también fallaron antes de los cambios.

- **Acceso a cuentas.** Las pruebas visibles devolvieron datos de una cuenta ajena y de una inactiva. La prueba nueva mostró que una mutación de Empresa A podía agregar un movimiento a la cuenta de Empresa B en los datos locales de demostración. La hipótesis fue que la validación compartida solo verificaba el permiso y la existencia de la cuenta.
- **Saldos.** El navegador mostró cuatro filas, apertura de $1,000.00 y cierre de $11,249.00 para Banco del 1 al 7 de noviembre de 2026. El código empezaba desde el saldo base, incluía un movimiento inactivo y recorría únicamente las fechas con registros.
- **Doble envío.** El botón devolvió `tx-100` y `tx-101` en el primer intento desde un servidor recién iniciado. La hipótesis fue que el almacén guardaba la llave como dato pero nunca la consultaba antes de insertar.
- **Orden de las respuestas.** En Chrome, el período del 4 al 7 apareció primero y luego fue reemplazado por el del 1 al 7. Cada respuesta actualizaba la pantalla al llegar, sin comprobar si seguía vigente.

Orden de trabajo: aislamiento, reglas de saldos, idempotencia y actualización del dashboard. El acceso va primero porque una consulta o una escritura con permisos incorrectos afecta los datos de otra empresa.
