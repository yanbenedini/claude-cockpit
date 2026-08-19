# Claude Cockpit

Dashboard web para acompanhar o uso das suas contas Claude Code: tokens gastos,
custo estimado a preco de API, janela de contexto por sessao e detalhe de cada
tarefa.

Interface com tema claro e escuro no estilo do app do Claude, troca de conta sem
recarregar e graficos de consumo por dia, modelo, projeto, ferramenta e horario.
Tambem lista os plugins do Claude Code instalados na conta.

## Como funciona

Nao existe API publica da Anthropic que devolva o uso de uma conta Claude.ai. O
historico real fica em disco, no diretorio de dados do Claude Code:

```
~/.claude/projects/<projeto>/<session-id>.jsonl   # transcripts (fonte de verdade)
~/.claude.json                                    # identidade da conta (oauthAccount)
```

Por isso, **uma "conta" no dashboard e um diretorio de dados**. Voce conecta
quantos quiser -- a conta local e detectada sozinha, e outras contas entram
apontando para o diretorio correspondente (backup de outra maquina, outro
`CLAUDE_CONFIG_DIR`, um volume montado).

### Contagem de tokens

Tres armadilhas foram medidas em dados reais e determinam como o parser conta:

| Armadilha | Efeito se ignorada | Tratamento |
| --- | --- | --- |
| A mesma resposta de API aparece varias vezes no transcript (uma linha por bloco de conteudo) | 81 linhas de usage para 45 respostas reais -- total inflado | deduplicacao por `requestId` |
| `type: "user"` cobre prompts reais **e** resultados de ferramenta | contagem por tarefa quebrada | prompt real tem `content` string; `tool_result` vem como lista de blocos |
| `cache_read_input_tokens` e historico reenviado a cada chamada | somar por chamada reconta o mesmo contexto e multiplica o total | **tokens gastos** = `input + escrita de cache + output`; leitura de cache fica em campo separado |

Duas decisoes de agrupamento que espelham o `claude --resume`:

* o **projeto** de uma sessao e o diretorio onde ela comecou (primeiro `cwd`), nao
  o ultimo. Um `cd` no meio da sessao nao a move para outro grupo -- os demais
  diretorios visitados aparecem como informacao no detalhe;
* sessoes **sem nenhuma resposta de API** (abertas e interrompidas) continuam
  listadas com zeros: elas ocupam disco e aparecem no `--resume`. Sem timestamp
  proprio, a data do arquivo ordena a sessao.

Uma **tarefa** comeca em um prompt seu e termina no proximo: todas as chamadas de
API no meio (incluindo loops de ferramenta e subagentes) pertencem a ela. Por
construcao, a soma das tarefas fecha com o total da sessao.

### Custo estimado

O valor em USD responde "quanto isso teria custado pagando credito de API".
Assinaturas Pro, Max e Team **nao cobram por token** -- o numero e referencia,
nunca fatura. O calculo usa as tarifas de primeira parte da API Anthropic com os
multiplicadores de cache:

| Categoria | Multiplicador sobre o preco de input |
| --- | --- |
| Leitura de cache | 0.1x |
| Escrita de cache, TTL 5 min | 1.25x |
| Escrita de cache, TTL 1 hora | 2.0x |

O transcript separa os TTLs (`ephemeral_5m_input_tokens` / `ephemeral_1h_input_tokens`),
entao a estimativa aplica o multiplicador certo em cada parcela. Modelo fora do
catalogo continua sendo calculado com tarifa de referencia e a interface avisa
que aquele custo e aproximado.

## Executar com Docker

```bash
cp .env.example .env      # ajuste CLAUDE_DATA_DIR e CLAUDE_CONFIG_FILE
docker compose up --build -d
```

Abra <http://localhost:8787>. A imagem serve a API e o frontend na mesma origem.

A porta e publicada apenas em `127.0.0.1`. Nao ha autenticacao: o dashboard le
dados locais e nao deve ser exposto na rede sem um proxy autenticado na frente.

## Executar em desenvolvimento

Um comando na raiz sobe backend (com reload) e frontend (com HMR):

```bash
npm run dev
```

Abra <http://localhost:5173>. Nao ha banco de dados para subir: a fonte de dados
sao os transcripts JSONL lidos direto do disco.

O script instala as dependencias na primeira execucao, espera o backend ficar
saudavel antes de subir o frontend, prefixa os logs (`[api]` / `[web]`) e encerra
os dois processos no Ctrl+C. Se a porta 8787 estiver ocupada -- por exemplo pelo
container do `docker compose` -- ele avisa quem ocupa e desvia o backend para a
proxima porta livre, ajustando o proxy do Vite.

Variaveis aceitas: `BACKEND_PORT`, `FRONTEND_PORT`, `COCKPIT_AUTO_DETECT_DIRS`,
`COCKPIT_LOG_LEVEL`.

### Outros comandos da raiz

| Comando | O que faz |
| --- | --- |
| `npm run dev` | backend + frontend em modo desenvolvimento |
| `npm test` | suite completa: pytest, ruff, mypy, tsc, vitest |
| `npm run lint` | ruff, tsc, hadolint e dclint |
| `npm run build` | build de producao do frontend |
| `npm run docker:up` | sobe o container (build incluso) |
| `npm run docker:down` | derruba o container |
| `npm run docker:logs` | acompanha os logs do container |

### Acesso por SSH

As portas ficam em `127.0.0.1` da maquina remota. Faca tunel a partir da sua
maquina local:

```bash
ssh -L 5173:127.0.0.1:5173 usuario@servidor   # desenvolvimento
ssh -L 8787:127.0.0.1:8787 usuario@servidor   # container
```

Depois abra `http://localhost:5173` (ou `:8787`) no browser local. Em VS Code
Remote, o painel **Ports** faz o encaminhamento sem comando.

## Verificacao

Tudo de uma vez, na raiz: `npm test` (testes e tipos) e `npm run lint`.

Backend (dentro de `backend/`):

```bash
uv run pytest          # 115 testes
uv run ruff check .
uv run ruff format --check .
uv run mypy src tests  # strict
```

Frontend (dentro de `frontend/`):

```bash
npx tsc --noEmit
npx vitest run         # 43 testes
npm run build
```

Container -- o fluxo obrigatorio de build:

```bash
docker run --rm -v "$PWD/.hadolint.yaml:/.hadolint.yaml:ro" -i hadolint/hadolint:2.12.0 \
  hadolint --config /.hadolint.yaml - < Dockerfile
docker run --rm -v "$PWD:/app:ro" -w /app zavoloklom/dclint:latest docker-compose.yml
docker build -t claude-cockpit:1.0.0 .
docker run --rm -v /var/run/docker.sock:/var/run/docker.sock aquasec/trivy:latest \
  image --severity CRITICAL,HIGH --ignore-unfixed --scanners vuln claude-cockpit:1.0.0
```

## API

Prefixo `/api`, versao `/v1`. Erros seguem Problem Details (RFC 7807).

| Metodo | Rota | Descricao |
| --- | --- | --- |
| GET | `/health` | liveness |
| GET | `/api/v1/accounts` | lista contas (detectadas + registradas) |
| POST | `/api/v1/accounts` | conecta um diretorio de dados |
| PATCH | `/api/v1/accounts/{id}` | renomeia |
| DELETE | `/api/v1/accounts/{id}` | desconecta |
| GET | `/api/v1/accounts/{id}/overview` | painel consolidado da conta |
| GET | `/api/v1/accounts/{id}/sessions` | sessoes (`search`, `project`, `limit`) |
| GET | `/api/v1/accounts/{id}/sessions/{sid}` | sessao com tarefas e timeline de contexto |
| GET | `/api/v1/accounts/{id}/plugins` | plugins do Claude Code instalados na conta |
| GET | `/api/v1/pricing` | tabela de precos e multiplicadores |
| DELETE | `/api/v1/accounts/{id}/sessions/{sid}` | exclui sessao (`?hard=true` pula a lixeira) |
| DELETE | `/api/v1/accounts/{id}/sessions/{sid}/tasks/{n}` | remove uma task, com backup |
| GET | `/api/v1/trash` | conteudo da lixeira e se a exclusao esta habilitada |
| POST | `/api/v1/trash/{trash_id}/restore` | restaura um transcript |
| DELETE | `/api/v1/trash/{trash_id}` | apaga um item da lixeira |
| DELETE | `/api/v1/trash` | esvazia a lixeira |

Documentacao interativa em `/docs`.

## Arquitetura

```
backend/src/claude_cockpit/
├── domain/           # entidades, precos, metricas -- sem framework
├── application/      # casos de uso e ports (typing.Protocol)
├── infrastructure/   # leitura de transcript, sonda de conta, repositorio JSON
└── web/              # FastAPI, DTOs Pydantic, Problem Details, wiring

frontend/src/
├── lib/http/         # HTTP Client (fetch + erros tipados)
├── services/         # service-*.ts, falam com o HTTP Client
├── hooks/            # TanStack Query
├── stores/           # Zustand (conta selecionada, tema)
├── components/       # ui/ genericos, charts/, layout/, dashboard/
└── routes/           # paginas (TanStack Router)
```

A regra de dependencia e unidirecional: `domain` nao importa FastAPI nem toca em
disco; `application` depende de ports; adapters sao instanciados apenas no
`Depends` do FastAPI. No frontend, UI -> hook -> service -> HTTP Client.

## Excluir sessoes e tasks

O dashboard consegue apagar transcripts para liberar espaco, sempre com rede de
seguranca. **Vem desligado**: um dashboard exposto por engano nao deve conseguir
destruir historico.

Para habilitar, duas coisas juntas -- a flag e a permissao de escrita:

```bash
# .env
COCKPIT_ALLOW_DELETE=true
CLAUDE_DATA_MODE=rw
```

```bash
npm run docker:up
```

Vale para os dois modos: `npm run docker:up` e `npm run dev` (o script de dev le
o `.env` da raiz). O terminal do dev informa se a exclusao subiu habilitada.

Com isso aparecem botoes **Excluir** na lista de sessoes, no detalhe da sessao e
em cada task. Quando esta desligada, a lista de sessoes mostra um link explicando
como habilitar.

A **Lixeira** tem pagina propria no menu, com contador de itens ao lado do nome.
De la voce restaura, apaga um item ou esvazia tudo. Container e `npm run dev`
compartilham a mesma lixeira (`COCKPIT_TRASH_HOST_DIR`, por padrao
`~/.claude-cockpit/trash`), entao o que voce exclui em um modo aparece no outro.

Cada task mostra na linha: data, duracao, numero de chamadas de API, peso em disco
e o modelo usado. Quando a task troca de modelo no meio, aparecem os dois com a
contagem de cada (`opus-5 8x + sonnet-5 2x`).

O peso em disco aparece em tres niveis: total da conta no cabecalho da lista de
sessoes, por sessao no cartao e no detalhe, e por task na linha de cada uma. O
tamanho da task e exatamente o que a exclusao dela libera -- ha teste amarrando
`task.size_bytes` aos bytes devolvidos pelo endpoint de exclusao.

| Acao | O que acontece |
| --- | --- |
| Excluir sessao | o transcript vai para a lixeira e pode ser restaurado |
| Excluir sessao (definitivo) | o arquivo e removido na hora, sem lixeira |
| Excluir task | uma copia integral do transcript vai para a lixeira e o arquivo e reescrito sem as linhas daquela task |
| Restaurar | devolve o transcript ao caminho original |
| Esvaziar lixeira | remove de vez; nao ha mais como recuperar |

Dois avisos que a interface tambem mostra:

* apagar transcript apaga o historico real da conversa;
* excluir uma task reescreve o meio do arquivo e rompe a cadeia `parentUuid`, ou
  seja, `claude --resume` naquela sessao pode deixar de funcionar. O dashboard
  continua lendo a sessao normalmente.

A lixeira fica fora do diretorio de dados do Claude Code, em
`COCKPIT_TRASH_HOST_DIR` (`~/.claude-cockpit/trash` por padrao), montada no
container para que os dois modos vejam o mesmo conteudo.

## Estado e privacidade

O unico dado gravado pelo app e a lista de contas conectadas (rotulo e caminho),
em `~/.claude-cockpit/accounts.json` no modo local ou no volume `cockpit-state`
no container. Nenhum token, credencial ou conteudo de conversa e persistido, e o
diretorio de dados e montado somente-leitura.

## Desvios da constituicao (justificados)

| Regra | Desvio | Motivo |
| --- | --- | --- |
| `node:20.11.1-alpine3.19` no build | `node:22.14.0-alpine3.21` | Vite 8 usa rolldown, que importa `styleText` de `node:util` -- disponivel a partir do Node 20.19 |
| `python:3.12.3-slim-bookworm` | `python:3.12.12-slim-bookworm` + upgrade de pacotes de sistema | a tag 3.12.3 traz Debian 12.5 com 10 CVEs CRITICAL corrigiveis, e a constituicao obriga sanar CRITICAL com fix disponivel |
| "volumes nomeados, nunca bind mount" | bind mount somente-leitura em `/data/claude` | os transcripts sao dado de entrada do host, nao estado do aplicativo; o estado do app usa volume nomeado |
