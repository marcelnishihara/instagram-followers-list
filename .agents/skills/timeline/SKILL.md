---
name: timeline
description: >-
  Generate a chronological 2-column Markdown timeline (Timestamp | Event) of the
  Instagram account lifecycle and relationship events from data/instagram.db.
  Use when the user asks for a timeline or invokes /timeline.
---

# Skill: Instagram Account Timeline

## Purpose
Present a clean, chronological 2-column Markdown table (`Data/Hora | Evento`) combining account milestones (account creation, profile edits, feed posts, stories) with relationship events (follows, followers, `@` renames, unfollows).

## Standard Command
```bash
PYTHONPATH=src python3 -m ig_analyzer.cli --db data/instagram.db analyze timeline [--user @username] [--limit N] [--clean | --export] [--posts | --feed | --stories] [--follow-request [--me | --they]] [--unfollow [--me | --they]] [--follow-back]
```

## Supported Parameters
Map user flags directly to CLI flags:
- `--clean`: exclude snapshot-inferred `(exportação)` events.
- `--export`: show only snapshot-inferred `(exportação)` events.
- `--posts`: show only feed posts and stories.
- `--feed`: show only feed posts.
- `--stories`: show only stories.
- `--follow-request`: show follow events (pair with `--me` or `--they`, or omit for both).
- `--unfollow`: show unfollow/drop events (pair with `--me` or `--they`, or omit for both).
- `--follow-back`: show mutual follow-back events with elapsed time.
- `--help`: do not query the database; instead, display the 2-column help table below in plain, layperson-friendly Portuguese:

  | Parâmetro | O que faz |
  | :--- | :--- |
  | `--clean` | Mostra só eventos com data e hora exatas, escondendo os estimados pela exportação |
  | `--export` | Mostra só eventos descobertos na comparação entre exportações |
  | `--posts` | Mostra só suas publicações (fotos do feed e stories) |
  | `--feed` | Mostra só suas fotos/posts publicados no feed |
  | `--stories` | Mostra só os stories que você publicou |
  | `--follow-request` | Mostra pedidos/inícios de follow (use `--me` para os seus, `--they` para os dos outros, ou nenhum para todos) |
  | `--unfollow` | Mostra quando alguém deixou de seguir (use `--me` para os seus, `--they` para os dos outros, ou nenhum para todos) |
  | `--follow-back` | Mostra quanto tempo levou para o follow virar mútuo |
  | `--user @nome` | Filtra a linha do tempo para mostrar apenas a história com uma pessoa específica |
  | `--limit N` | Limita o resultado aos `N` eventos mais recentes |
  | `--help` | Exibe esta tabela de ajuda com todos os parâmetros |

## Output Guidelines
1. Always format the output as a 2-column Markdown table:
   ```markdown
   | Data/Hora | Evento |
   | :--- | :--- |
   | `01/01/2000 14h00` | Conta criada |
   ```
2. If the full timeline is very long and the user did not specify a `--user` or `--limit`, default to `--limit 40` (most recent events) and mention that they can filter by `--user @handle` or ask for the full timeline.
