#!/bin/bash
# Hook Stop (no bloquea): si hay cambios sin commitear en el código y aún no se tocó el gobierno del repo
# (.claude/rules, .claude/skills, .claude/memoria), recuerda revisar si hay algo que guardar ahí.
cd "${CLAUDE_PROJECT_DIR:-.}" 2>/dev/null || exit 0
cambios=$(git status --porcelain 2>/dev/null) || exit 0
[ -z "$cambios" ] && exit 0
echo "$cambios" | grep -qE ' \.claude/(rules|skills|memoria)/' && exit 0
echo '{"systemMessage": "Hay cambios sin versionar. Antes de cerrar el tramo: ¿están al día el README y las respuestas de las Partes 3-5? Y ¿hay alguna lección, procedimiento o decisión para .claude/rules, .claude/skills o .claude/memoria? (regla mejora-continua-del-gobierno)"}'
