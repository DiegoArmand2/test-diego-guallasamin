# Mejora continua del gobierno del repositorio (siempre aplicable)

Al cerrar cada tramo, antes de preguntar «¿versionar (guardar cambios)?», proponga en una lista corta:
una regla nueva si hubo un error o corrección del usuario que no debe repetirse; un skill si hay un procedimiento
repetible; un archivo de `.claude/memoria/` (y su línea en `MEMORIA.md`) si hay una decisión o supuesto que el equipo necesite;
y corrija lo que haya quedado falso.

- **Proponga antes de crear**; cree solo lo que el usuario apruebe. Va en el mismo commit que el cambio que lo originó.
- Sin credenciales, tokens ni datos personales (regla `secretos-y-acceso-al-servidor`).
- Una regla siempre aplicable se agrega a la lista de `CLAUDE.md`. Hay un hook `Stop` que lo recuerda; no bloquea.
