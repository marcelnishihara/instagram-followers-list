**Idioma:** [🇺🇸 English](README.md) | [🇧🇷 Português (BR)](README.pt-BR.md)

# Instagram Followers List

<div align="center">

[![Status do Projeto: Ativo](https://img.shields.io/badge/status-active-success.svg)](https://www.repostatus.org/#active)
[![Release](https://img.shields.io/badge/release-v1.0.0-blue.svg)](https://github.com/marcelnishihara/instagram-followers-list/releases/tag/v1.0.0)
[![Python Version](https://img.shields.io/badge/python-3.10%2B-blue.svg?logo=python&logoColor=white)](https://www.python.org/)
[![SQLite](https://img.shields.io/badge/SQLite-Local-003B57.svg?logo=sqlite&logoColor=white)](https://www.sqlite.org/)
[![SDD](https://img.shields.io/badge/architecture-SDD-informational.svg)](specs/)
[![Antigravity Skills](https://img.shields.io/badge/Antigravity-Skills-4285F4.svg?logo=google&logoColor=white)](.agents/skills/)

*Analisador local de contas do Instagram baseado nos arquivos `.zip` oficiais de exportação de dados, estruturado em SDD e apoiado por SQLite local.*

[Motivação](#motivação--evolução-vs-master) •
[Arquitetura](#arquitetura--fluxo-sdd) •
[Estrutura](#estrutura-do-repositório) •
[Uso Rápido](#uso-rápido-cli) •
[Antigravity (`agy`)](#executando-com-o-antigravity-agy)

</div>

> [!IMPORTANT]
> **Privacidade e Segurança:** Nenhum dado pessoal (`.zip`, `.db`, `.csv` ou JSONs em `data/`) deve ser versionado. O `.gitignore` bloqueia integralmente `data/*` (exceto `data/README.md` e `data/README.pt-BR.md`), `*.zip`, `*.db`, `*.sqlite*` e `*.csv`.

---

## Motivação & Evolução (vs. `master`)

Na branch [`master`](https://github.com/marcelnishihara/instagram-followers-list/tree/master), a abordagem original dependia de *web scraping* com Selenium + ChromeDriver, o que se tornou frágil com as mudanças frequentes de interface da Meta:

- **Issue [#1 — XPath Out of Date](https://github.com/marcelnishihara/instagram-followers-list/issues/1):** atualizações na interface desktop do Instagram quebravam os seletores XPath.
- **Issue [#2 — Method scrollTo() isn't work](https://github.com/marcelnishihara/instagram-followers-list/issues/2):** a rolagem virtualizada dos modais (`/{user}/following`) impedia ou omitia usuários na coleta.

Esta branch (`feat/sqlite-analyzer`) resolve esses problemas na raiz:
1. **Zero dependência de ChromeDriver/XPath:** consome diretamente os `.zip` oficiais exportados pelo próprio Instagram (apenas biblioteca padrão do Python).
2. **Identidade imutável por `timestamp`:** correlaciona contas mesmo quando mudam de `@username`, mantendo o histórico completo em `username_history`.
3. **Banco local sem servidor (`SQLite`):** armazena múltiplos snapshots, detecta unfollows recebidos/executados e exporta CSVs compatíveis com planilhas.

---

## Arquitetura & Fluxo (SDD)

### 1. Pipeline de Ingestão e Limpa

```mermaid
flowchart TD
    A["Exportação ZIP do Instagram"] --> B["Extrair connections/followers_and_following + sinais"]
    B --> C{"Casar contas no SQLite"}
    C -->|"Mesmo timestamp (following_ts / followers_ts)"| D["Atualizar current_username + gravar em username_history"]
    C -->|"Timestamp novo e username novo"| E["Criar novo account_id (account_type = unknown)"]
    C -->|"Ausente no novo snapshot"| F["Marcar fim no snapshot / detectar unfollow ou desativação"]

    D --> G["Enriquecer flags automáticas"]
    E --> G
    F --> G

    G --> H["hide_story_from.json / blocked_profiles.json"]
    G --> I["Sinais opcionais (likes, story_likes, notes)"]

    H --> J["Exportar CSV de triagem / fila to_unfollow"]
    I --> J
    J --> K["Executar unfollow / checagem cirúrgica"]
    K --> L["Registrar unfollowed_at + unfollow_source"]
```

### 2. Modelo de Dados (`instagram.db`)

```mermaid
erDiagram
    ACCOUNTS ||--o{ USERNAME_HISTORY : "possui histórico de @"
    ACCOUNTS ||--o{ SNAPSHOTS : "aparece em"
    ACCOUNTS ||--o{ INTERACTION_SIGNALS : "tem sinais opcionais"

    ACCOUNTS {
        integer account_id PK
        text current_username
        text display_name
        text account_type
        boolean active_account
        boolean to_unfollow
        text unfollowed_at
        text unfollow_source
        boolean hide_story_from
        boolean is_blocked
        text muted_options
        text notes
    }

    USERNAME_HISTORY {
        integer id PK
        integer account_id FK
        text username
        text first_seen_date
        text last_seen_date
    }

    SNAPSHOTS {
        integer id PK
        text snapshot_date
        integer account_id FK
        boolean following
        boolean followers
        integer following_ts
        integer followers_ts
    }

    INTERACTION_SIGNALS {
        integer id PK
        integer account_id FK
        text signal_type
        text last_interaction_at
        integer total_count
    }

    TIMELINE_EVENTS {
        integer id PK
        integer event_ts
        text event_type
        text description
        text source
    }
```

---

## Estrutura do Repositório

- [`specs/`](specs/) — Especificações SDD:
  - [`001-domain-and-data-model.md`](specs/001-domain-and-data-model.md)
  - [`002-zip-ingestion-pipeline.md`](specs/002-zip-ingestion-pipeline.md)
  - [`003-analysis-and-cleanup-workflow.md`](specs/003-analysis-and-cleanup-workflow.md)
  - [`004-timeline.md`](specs/004-timeline.md)
- [`src/ig_analyzer/`](src/ig_analyzer/) — Pacote Python (apenas biblioteca padrão): `db.py`, `ingest.py`, `migrate_csv.py`, `accounts.py`, `analyze.py`, `cli.py`
- [`tests/`](tests/) — Testes unitários com fixtures sintéticas anonimizadas
- [`.agents/skills/`](.agents/skills/) — Skills do Antigravity (`analyse`, `instagram-analytics`, `instagram-cleanup`, `timeline`, `validate-browser-env`)
- [`data/`](data/README.md) *(ignorado pelo Git)* — Arquivos `.zip` originais e `instagram.db`

---

## Uso Rápido (CLI)

```bash
# 1. Rodar testes unitários
python3 -m unittest discover -s tests -v

# 2. Ingerir todos os .zip em data/ para data/instagram.db
PYTHONPATH=src python3 -m ig_analyzer.cli --db data/instagram.db ingest --data-dir data

# 3. Relatórios e gestão de contas
PYTHONPATH=src python3 -m ig_analyzer.cli --db data/instagram.db analyze evolution
PYTHONPATH=src python3 -m ig_analyzer.cli --db data/instagram.db analyze non-mutuals --exclude-type influencer --active-only
PYTHONPATH=src python3 -m ig_analyzer.cli --db data/instagram.db analyze renames
PYTHONPATH=src python3 -m ig_analyzer.cli --db data/instagram.db analyze timeline --clean --limit 40
PYTHONPATH=src python3 -m ig_analyzer.cli --db data/instagram.db analyze queue
PYTHONPATH=src python3 -m ig_analyzer.cli --db data/instagram.db account types
PYTHONPATH=src python3 -m ig_analyzer.cli --db data/instagram.db account update <username> --type <categoria> --to-unfollow true
```

### Opcional: Exportação em Planilha & Mapeamentos Legados em Texto
Se preferir revisar contas em uma planilha ou já possuir um mapeamento legado em texto/CSV com classificações manuais:

```bash
# Exportar o estado atual para CSV
PYTHONPATH=src python3 -m ig_analyzer.cli --db data/instagram.db export-csv --out data/instagram_latest.csv

# Importar classificações manuais legadas (account_type, to_unfollow, active_account)
PYTHONPATH=src python3 -m ig_analyzer.cli --db data/instagram.db migrate-csv data/legacy_mapping.csv
```

---

## Executando com o Antigravity (`agy`)

Este repositório também está preparado para ser operado diretamente pelo **Antigravity CLI / IDE** combinando o analisador SQLite com a automação cirúrgica via `/browser`:

1. **Validar ambiente do `/browser` (opcional, WSL2 ↔ Chrome Windows):**
   - A skill local [`.agents/skills/validate-browser-env/SKILL.md`](.agents/skills/validate-browser-env/SKILL.md) audita as camadas de rede e ponte DevTools antes de abrir páginas no navegador.
2. **Ingerir novas exportações `.zip`:**
   - Salve o novo `.zip` em [`data/`](data/README.md) e rode `/analyse` (ou peça ao agente para sincronizar o `data/instagram.db`); apenas as datas novas são ingeridas e resumidas automaticamente.
3. **Triagem e checagem de contas desativadas:**
   - Use formulários interativos no Antigravity para classificar contas `unknown` (`account_type` e `to_unfollow`).
   - Use `/browser` apenas na lista curta de divergências (contas presentes em `following.json` que sumiram do modal) para confirmar desativações sem acionar *rate limit*.
4. **Execução da limpa:**
   - Após revisar a fila (`analyze queue`), utilize `/browser` para executar os unfollows aprovados (`to_unfollow = TRUE`) com pausas seguras e registrar `unfollowed_at` no SQLite.
