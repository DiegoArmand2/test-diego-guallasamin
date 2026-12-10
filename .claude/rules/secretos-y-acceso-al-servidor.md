# Secretos (siempre aplicable)

- **Ningún secreto real en el repositorio ni en la salida de comandos:** contraseñas, tokens, URL de base con contraseña, `.env` completos.
  Revisar `git diff --cached` antes de cada commit.
- La clave del enunciado (`sudcorp-prueba-2026`) es de prueba y ficticia, pero igualmente se lee de la variable `WEBHOOK_SECRET`
  (con ese valor solo en `.env.example` / `docker-compose.yml` de desarrollo), nunca fija en el código.
- `.env` va en `.gitignore`; el repositorio incluye solo `.env.example`.
- Si una contraseña se muestra por error, se rota y se avisa. Las respuestas de la Parte 3 dicen dónde guardaría la clave en producción (gestor de secretos), no la repiten.
