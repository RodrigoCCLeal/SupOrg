# DAG de dependências — Organizador

Aresta `A --> B`: A bloqueia B. Em destaque, a fronteira (tickets sem bloqueios em aberto, que podem começar já).

```mermaid
graph TD
    T01["01 Esqueleto e primeira Tarefa"]
    T02["02 Ciclo de vida da Tarefa"]
    T03["03 Tela inicial com Tarefas"]
    T04["04 Eventos"]
    T05["05 Presença em Eventos"]
    T06["06 Atividades"]
    T07["07 Ocorrências"]
    T08["08 Planejar Semana (clique)"]
    T09["09 Arrastar e soltar"]
    T10["10 Tags e Gráficos de Tarefas"]
    T11["11 Gráficos de Atividades"]
    T12["12 Contador de Presenças"]
    T13["13 XP: extrato e saldo"]
    T14["14 XP semanal das Atividades"]
    T15["15 Conquistas"]
    T16["16 Recompensas e Resgate"]
    T17["17 Lista de Compras"]

    T01 --> T02
    T01 --> T06
    T01 --> T17
    T02 --> T03
    T02 --> T10
    T02 --> T13
    T03 --> T04
    T03 --> T07
    T04 --> T05
    T04 --> T08
    T05 --> T12
    T05 --> T13
    T06 --> T07
    T07 --> T08
    T07 --> T14
    T08 --> T09
    T08 --> T11
    T10 --> T11
    T10 --> T12
    T13 --> T14
    T13 --> T16
    T14 --> T15

    classDef fronteira fill:#d1fae5,stroke:#059669,stroke-width:3px,color:#064e3b
    class T01 fronteira
```
