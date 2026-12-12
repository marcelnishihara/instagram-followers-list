---
name: timeline
description: >-
  Generate a chronological 2-column Markdown timeline (Timestamp | Event) of the
  Instagram account lifecycle and relationship events from data/instagram.db.
  Use when the user asks for a timeline or invokes /timeline.
---

# Skill: Instagram Account Timeline

## Purpose
Present a clean, chronological 2-column Markdown table (`Timestamp | Event` or `Data/Hora | Evento`) combining account milestones (account creation, profile edits, feed posts, stories) with relationship events (follows, followers, `@` renames, unfollows, and mutual follow-back durations).

## Standard Command
*(Use `ig-analyzer` when installed via `pip install -e .`, or `PYTHONPATH=src python3 -m ig_analyzer.cli` from the repo root.)*
```bash
ig-analyzer --db data/instagram.db analyze timeline [--user @username] [--limit N] [--clean | --export] [--posts | --feed | --stories] [--follow-request [--me | --they]] [--unfollow [--me | --they]] [--follow-back]
```

## Supported Parameters
Map user flags directly to CLI flags:
- `--clean`: exclude snapshot-inferred export events.
- `--export`: show only snapshot-inferred export events.
- `--posts`: show only feed posts and stories.
- `--feed`: show only feed posts.
- `--stories`: show only stories.
- `--follow-request`: show follow events (pair with `--me` or `--they`, or omit for both).
- `--unfollow`: show unfollow/drop events (pair with `--me` or `--they`, or omit for both).
- `--follow-back`: show mutual follow-back events with elapsed time.
- `--help`: do not query the database; render a clean **2-column** help table (`Parameter | Description` in English, or `Parâmetro | O que faz` in Portuguese) matching the conversation language, using the reference below:

  | Parameter | Description (EN) | Descrição (PT-BR) |
  | :--- | :--- | :--- |
  | `--clean` | Shows only events with exact timestamps, hiding export-estimated ones | Mostra só eventos com data e hora exatas, escondendo os estimados pela exportação |
  | `--export` | Shows only events detected by comparing consecutive exports | Mostra só eventos descobertos na comparação entre exportações |
  | `--posts` | Shows only your publications (feed posts and stories) | Mostra só suas publicações (fotos do feed e stories) |
  | `--feed` | Shows only your feed posts | Mostra só suas fotos/posts publicados no feed |
  | `--stories` | Shows only your published stories | Mostra só os stories que você publicou |
  | `--follow-request` | Shows follow events (`--me` for yours, `--they` for others, or omit for all) | Mostra pedidos/inícios de follow (`--me` para os seus, `--they` para os dos outros, ou nenhum para todos) |
  | `--unfollow` | Shows unfollow events (`--me` for yours, `--they` for others, or omit for all) | Mostra quando alguém deixou de seguir (`--me` para os seus, `--they` para os dos outros, ou nenhum para todos) |
  | `--follow-back` | Shows how long it took for a follow to become mutual | Mostra quanto tempo levou para o follow virar mútuo |
  | `--user @name` | Filters the timeline to a single account | Filtra a linha do tempo para mostrar apenas a história com uma pessoa específica |
  | `--limit N` | Limits output to the most recent `N` events | Limita o resultado aos `N` eventos mais recentes |
  | `--help` | Displays this parameter help table | Exibe esta tabela de ajuda com todos os parâmetros |

## Output Guidelines
1. Always format the output as a 2-column Markdown table (`Timestamp | Event` in English or `Data/Hora | Evento` in Portuguese).
2. If the full timeline is very long and the user did not specify `--user` or `--limit`, default to `--limit 40` (most recent events) and mention that they can filter by `--user @handle` or ask for the full timeline.
