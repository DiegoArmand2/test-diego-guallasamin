# Refactorización (siempre aplicable)

- **Cuándo:** al tocar código que incumple `codigo-limpio.md` y el cambio lo agrava, cuando la misma lógica aparece por tercera vez, o cuando una regla nueva no cabe sin duplicar. No refactorizar «de paso».
- **Cómo:** primero pruebas que fijen el comportamiento; cambios pequeños; la refactorización **no cambia comportamiento** y va en su propio commit/tarea.
- **Contratos intactos:** rutas, formato del `resultado.csv`, cuerpo de las respuestas y esquema de la base no cambian en una refactorización.
- Después, las mismas pruebas en verde sin editarlas para que pasen. Eliminar código muerto solo tras comprobar que nada lo usa.
