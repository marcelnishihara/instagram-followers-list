**Idioma:** [🇺🇸 English](README.md) | [🇧🇷 Português (BR)](README.pt-BR.md)

# Diretório `data/` — Exportações do Instagram

Este diretório armazena localmente os arquivos de entrada e saída do `ig-analyzer`. **Nenhum arquivo de dados pessoais é versionado no Git** — apenas os arquivos `README*.md` ficam no repositório.

## Como baixar e colocar seus dados aqui

1. No **Instagram** (app ou web), acesse **Central de Contas → Suas informações e permissões → Baixar suas informações**.
2. Selecione sua conta do Instagram e escolha **Formato: JSON** *(obrigatório — HTML não é suportado)*.
3. Baixe o arquivo `.zip` gerado (preferencialmente a exportação completa, ou ao menos **Seguidores e seguindo**).
4. Salve o arquivo `.zip` diretamente nesta pasta (`data/`), mantendo o padrão de nome original do Instagram:
   ```text
   data/instagram-<usuario>-YYYY-MM-DD-<id>.zip
   ```
   *(Você pode manter vários `.zip` de datas diferentes aqui dentro para acompanhar a evolução histórica.)*

## Arquivos Gerados Localmente & Opcionais
- `data/instagram.db`: banco SQLite local criado pelo comando `ig-analyzer ingest` (`accounts`, `username_history`, `snapshots`, `interaction_signals`, `timeline_events`). Veja o [Guia de Backup do Banco](../docs/DATABASE_BACKUP.md) para manter uma cópia segura.
- Arquivos em texto/planilha opcionais: exportações geradas sob demanda (`export-csv`) ou mapeamentos legados em texto/CSV que você já possua de controles manuais anteriores (ignorados pelo Git).
