# 17: Lista de Compras

**What to build:** Tela Lista de Compras, isolada do resto: o usuário adiciona, edita e remove Itens de compra com nome obrigatório, preço opcional (R$) e link opcional, que abre em nova aba. Sem total e sem "comprado". Ver spec: Regras do domínio › Lista de Compras.

**Blocked by:** 01 (Esqueleto e primeira Tarefa)

**Status:** done

- [x] Nome vazio é recusado; preço, se informado, é decimal ≥ 0; link, se informado, é http/https
- [x] Link abre em nova aba
- [x] Editar e remover funcionam e persistem
- [x] Testes na fachada cobrem validação, edição e remoção
