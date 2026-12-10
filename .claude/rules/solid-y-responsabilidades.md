# SOLID y responsabilidades (siempre aplicable)

| Principio | Cómo se aplica aquí |
|---|---|
| **S** | Ruta HTTP: traduce HTTP. Caso de uso: coordina. Función de dominio: una regla (estado de factura, validación de firma, normalización). Repositorio: persistencia. |
| **O** | Reglas que varían (estados de pago, monedas) son datos/enums, no `if` por caso. |
| **L / I** | Los repositorios falsos de las pruebas cumplen el mismo contrato que el real; interfaces con solo los métodos usados. |
| **D** | El dominio y los casos de uso no importan el framework ni el driver; se conectan en un único punto de arranque. |

- Una función de más de una pantalla o con muchos parámetros «de opciones» suele tener dos responsabilidades: separar.
- No crear interfaces ni fábricas con una sola implementación sin razón escrita.
