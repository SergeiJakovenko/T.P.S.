# Git-репозиторий проекта

- Репозиторий: `textapp/.git`, ветка `main`, тег `v2.4.0`.
- Переносимый bundle: `../cat-game-v2.4.bundle` (один файл со всей историей).
- Релизный zip: `../cat-game-v2.4.zip` (снимок без истории).

## Как обновлять

1. **Через чат:** прикрепите zip/патч/файлы к сообщению. Они попадут в
   `/root/.dsh/attachments/...`, агент перенесёт их в проект и закоммитит.
2. **Через терминал DSH:**
   ```bash
   cd textapp
   git add -A
   git commit -m "что изменено"
   git tag v2.4.1
   ```
3. **Через GitHub (опционально):** создать пустой репозиторий и
   `git remote add origin ...`, затем `git push -u origin main`.
   Токен не вставляйте в чат — используйте git credential helper.

## Восстановить проект из bundle

```bash
git clone cat-game-v2.4.bundle cat-game
cd cat-game
git checkout v2.4.0
```

Bundle содержит все коммиты и тег; после клонирования проект готов к запуску
(`./start.sh`).
