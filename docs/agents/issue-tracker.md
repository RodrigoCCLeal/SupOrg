# Issue tracker: Markdown local

A spec e as issues deste repositório ficam em arquivos markdown locais em `.scratch/`.

**Não use o GitHub Issues nem o `gh`**, mesmo que o `git remote` aponte para o GitHub.

## Convenções

- Uma feature por diretório: `.scratch/<feature-slug>/`
- A spec fica em `.scratch/<feature-slug>/spec.md`
- As issues de implementação ficam em um arquivo por ticket, em `.scratch/<feature-slug>/issues/<NN>-<slug>.md`, numeradas a partir de `01` — nunca um único arquivo com todos os tickets
- O estado de triagem fica numa linha `Status:` perto do topo de cada arquivo de issue
- Comentários e histórico de conversa são acrescentados ao final do arquivo, sob o título `## Comments`

## Fechar uma issue

Ao concluir uma issue:

1. Marque cada critério de aceite atendido com `[x]` (ex.: `- [ ] ...` → `- [x] ...`).
2. Troque a linha de status para `Status: done`.

## Quando uma skill disser "publish to the issue tracker"

Crie um novo arquivo em `.scratch/<feature-slug>/` (criando o diretório se necessário).

## Quando uma skill disser "fetch the relevant ticket"

Leia o arquivo no caminho indicado. Normalmente o usuário passa o caminho ou o número da issue diretamente.

## Operações de wayfinding

Usadas por `/wayfinder`. O **mapa** é um arquivo com um arquivo **filho** por ticket.

- **Mapa**: `.scratch/<effort>/map.md` (corpo com Notes / Decisions-so-far / Fog).
- **Ticket filho**: `.scratch/<effort>/issues/NN-<slug>.md`, numerado a partir de `01`, com a pergunta no corpo. Uma linha `Type:` registra o tipo (`research`/`prototype`/`grilling`/`task`); uma linha `Status:` registra `claimed`/`resolved`.
- **Bloqueio**: uma linha `Blocked by: NN, NN` perto do topo. Um ticket está desbloqueado quando todos os arquivos listados estão `resolved`.
- **Fronteira**: procure em `.scratch/<effort>/issues/` arquivos abertos, desbloqueados e não reivindicados; vence o de menor número.
- **Reivindicar**: defina `Status: claimed` e salve antes de qualquer trabalho.
- **Resolver**: acrescente a resposta sob o título `## Answer`, defina `Status: resolved` e depois acrescente um ponteiro de contexto (resumo + link) em Decisions-so-far no `map.md`.
