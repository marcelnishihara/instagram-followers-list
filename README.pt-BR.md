**Idioma:** [🇺🇸 English](README.md) | [🇧🇷 Português (BR)](README.pt-BR.md)

# Instagram Followers List

<div align="center">

[![Status do Projeto: Ativo](https://img.shields.io/badge/status-active-success.svg)](https://www.repostatus.org/#active)
[![Release](https://img.shields.io/badge/release-v1.1.1-blue.svg)](https://github.com/marcelnishihara/instagram-followers-list/releases)
[![Antigravity Plugin](https://img.shields.io/badge/Antigravity-Plugin-4285F4.svg?logo=google&logoColor=white)](plugin.json)
[![Python Version](https://img.shields.io/badge/python-3.10%2B-blue.svg?logo=python&logoColor=white)](https://www.python.org/)
[![SQLite](https://img.shields.io/badge/SQLite-Local-003B57.svg?logo=sqlite&logoColor=white)](https://www.sqlite.org/)
[![SDD](https://img.shields.io/badge/architecture-SDD-informational.svg)](specs/)
[![Antigravity Skills](https://img.shields.io/badge/Antigravity-Skills-4285F4.svg?logo=google&logoColor=white)](.agents/skills/)

*Acompanhe seus seguidores, trocas de `@` e unfollows com segurança a partir das exportações `.zip` oficiais do Instagram — com SQLite local e skills de IA no Antigravity.*

[Funcionalidades](#funcionalidades) •
[Skills do Antigravity](#skills-do-antigravity) •
[Uso Rápido](#uso-rápido) •
[Arquitetura](#documentação-técnica)

</div>

> [!IMPORTANT]
> **Privacidade em Primeiro Lugar:** Tudo roda 100% localmente. Seus arquivos `.zip`, `instagram.db` e planilhas em `data/` são ignorados pelo Git e nunca saem da sua máquina.

---

## Por que usar este projeto?

Em vez de depender de *scraping* frágil no navegador que quebra toda vez que o Instagram muda a interface, o **Instagram Followers List** lê diretamente os **arquivos `.zip` oficiais de exportação do Instagram** para um banco **SQLite** local (`data/instagram.db`).

Você coloca seus `.zip` em [`data/`](data/README.pt-BR.md) e descobre na hora: quem deixou de te seguir, quem mudou de `@username`, como sua conta evoluiu ao longo do tempo e como conduzir uma limpa segura.

---

## Funcionalidades

- **Rastreamento Automático de Trocas de `@`:** Casa contas entre exportações usando os timestamps imutáveis de follow (`following_ts` / `followers_ts`), evitando confundir troca de arroba com unfollow.
- **Análise de Não-Mútuos e Contas Inativas:** Lista quem você segue e não te segue de volta, com filtros por categoria e separação entre unfollows reais e contas desativadas.
- **Linha do Tempo da Conta (`timeline`):** Histórico cronológico com criação da conta, alterações de perfil, posts, stories, follows, trocas de `@`, unfollows e tempo de *follow-back*.
- **Categorias Personalizadas e Triagem:** Classifique contas (`family`, `personal`, `influencer` ou qualquer novo `account_type`), gerencie a fila `to_unfollow` e registre `unfollowed_at`.
- **Zero Dependências Externas:** Apenas biblioteca padrão do Python (`sqlite3`, `zipfile`, `json`, `csv`, `unittest`).

---

## Skills do Antigravity

Ao abrir este projeto no **Antigravity CLI / IDE**, cinco skills permitem operar tudo em linguagem natural:

| Skill | O que faz | Exemplo de uso |
| :--- | :--- | :--- |
| **`/analyse`** | Detecta e ingere novos `.zip` em `data/` e resume o estado do banco | `/analyse` |
| **`/instagram-analytics`** | Gera tabelas formatadas (`non-mutuals`, `evolution`, `renames`), abre formulários interativos para `unknown` e gerencia `account_type`s | `/instagram-analytics Mostre os não-mútuos sem influencers` |
| **`/timeline`** | Exibe a linha do tempo em 2 colunas com filtros (`--clean`, `--export`, `--posts`, `--feed`, `--stories`, `--follow-request`, `--unfollow`, `--follow-back`, `--help`) | `/timeline --follow-back --limit 10` |
| **`/instagram-cleanup`** | Executa a fila `to_unfollow` com segurança via `/browser` (com opção de unfollow simples ou **soft-block** `Bloquear → Desbloquear` para mútuas) | `/instagram-cleanup` |
| **`/validate-browser-env`** | Audita a conexão WSL2 ↔ Chrome no Windows antes de usar `/browser` | `/validate-browser-env` |

---

## Uso Rápido

1. **Exporte seus dados do Instagram em formato JSON** e salve os `.zip` em [`data/`](data/README.pt-BR.md).
2. **Carregue no SQLite local:**
   ```bash
   PYTHONPATH=src python3 -m ig_analyzer.cli --db data/instagram.db ingest --data-dir data
   ```
3. **Consulte relatórios e gerencie contas:**
   ```bash
   PYTHONPATH=src python3 -m ig_analyzer.cli --db data/instagram.db analyze evolution
   PYTHONPATH=src python3 -m ig_analyzer.cli --db data/instagram.db analyze non-mutuals --exclude-type influencer --active-only
   PYTHONPATH=src python3 -m ig_analyzer.cli --db data/instagram.db analyze renames
   PYTHONPATH=src python3 -m ig_analyzer.cli --db data/instagram.db analyze timeline --clean --limit 40
   PYTHONPATH=src python3 -m ig_analyzer.cli --db data/instagram.db analyze queue
   ```

<details>
<summary>Opcional: Instalar como Plugin do Antigravity & CLI Global, CSV e Testes</summary>

```bash
# Instalar o comando global `ig-analyzer` (funciona de qualquer diretório)
pip install --no-build-isolation --no-deps -e .

# Instalar como plugin do Antigravity (carrega as 5 skills + AGENTS.md globalmente)
agy plugin install .

# Rodar testes unitários (fixtures sintéticas anonimizadas)
python3 -m unittest discover -s tests -v

# Gerenciar categorias e metadados de contas
ig-analyzer --db data/instagram.db account types
ig-analyzer --db data/instagram.db account update <username> --type <categoria> --to-unfollow true

# Exportar estado atual para CSV ou importar mapeamento legado em texto/CSV
ig-analyzer --db data/instagram.db export-csv --out data/instagram_latest.csv
ig-analyzer --db data/instagram.db migrate-csv data/legacy_mapping.csv
```

</details>

---

## Documentação Técnica

- **[Arquitetura & Schema do Banco](docs/ARCHITECTURE.md)** — Diagramas Mermaid (`flowchart` e `erDiagram`), detalhes do pipeline e contexto legado `v0.x` (Issues #1 e #2).
- **[Guia de Backup do Banco](docs/DATABASE_BACKUP.md)** — Como fazer backup e restaurar o `data/instagram.db` com segurança.
- **[Especificações SDD](specs/)** — Contratos formais do modelo de dados (`001`), ingestão (`002`), fluxos (`003`), timeline (`004`) e empacotamento como plugin (`005`).
- **[Regras do Workspace](AGENTS.md)** — Diretrizes de privacidade, segurança e comunicação.
