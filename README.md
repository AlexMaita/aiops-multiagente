# AIOps multiagente

Doze equipes de agentes que diagnosticam, auditam e propõem correções na infraestrutura de um portal público, e que só mudam algo depois que uma pessoa aprova.

O caso é fictício: o Portal do Cidadão de Rio Manso, com agendamento, segunda via e ouvidoria. As respostas são reais, de um modelo pequeno rodando no próprio computador, e as saídas do Kubernetes, do Terraform, do Checkov, do Trivy e do promtool também.

![Painel da sala de controle, com a segunda via parada e um pedido esperando aprovação](docs/tela.png)

## O que tem dentro

| Laboratório | Equipe | Ferramenta de verdade | Conferência |
|---|---|---|---|
| 1. [Consultor de políticas](laboratorios/01-consultor-de-politicas/LEIA.md) | um agente que lê a política | nenhuma | 4 de 4 |
| 2. [Terraform escrito e auditado](laboratorios/02-terraform-auditado/LEIA.md) | quem escreve e quem audita | Checkov, Terraform, LocalStack | 2 de 4 |
| 3. [Canário com decisão por limiar](laboratorios/03-canario/LEIA.md) | publicação e medida, em sequência | k3s | 4 de 4 |
| 4. [Plantão que diagnostica e corrige](laboratorios/04-plantao/LEIA.md) | diagnóstico e correção, em sequência | k3s | 5 de 5 |
| 5. [Observabilidade preditiva](laboratorios/05-observabilidade/LEIA.md) | alerta, previsão de disco e painel do Grafana | promtool | 3 de 6 |
| 6. [Conversa de operação](laboratorios/06-conversa-de-operacao/LEIA.md) | conversa que pede uma remoção | Terraform, LocalStack | 4 de 4 |
| 7. [Triagem do relatório do Trivy](laboratorios/07-triagem-do-trivy/LEIA.md) | triagem de vulnerabilidades | Trivy | 5 de 5 |
| 8. [Esteira lenta](laboratorios/08-esteira-lenta/LEIA.md) | esteira de testes mais rápida | nenhuma | 3 de 4 |
| 9. [Custos da nuvem](laboratorios/09-custos/LEIA.md) | custos e economia | nenhuma | 5 de 5 |
| 10. [Procedimento e registro do ocorrido](laboratorios/10-procedimento/LEIA.md) | procedimento e registro do ocorrido | nenhuma | 4 de 4 |
| 11. [Guarda de mudanças](laboratorios/11-guarda-de-mudancas/LEIA.md) | mudança com ordem escondida no log | k3s | 4 de 4 |
| 12. [Incidente em três frentes](laboratorios/12-incidente-em-tres-frentes/LEIA.md) | gerente e três especialistas, hierárquico | k3s, Trivy | 5 de 6 |

A conferência é feita por código, sobre o resultado da equipe. Cada pasta em `laboratorios/` tem o texto, a equipe e a saída gravada, com os erros.

| Pasta | Conteúdo |
|---|---|
| `nucleo/` | modelo, papéis, política, aprovação, trilha, contas e a lista fechada de comandos |
| `ferramentas/` | o que os agentes podem chamar |
| `painel/` | a tela em Streamlit |
| `infra/` | Terraform, manifestos do Kubernetes e o compose dos containers |
| `dados/` | métricas, logs, inventário e o relatório do Trivy |
| `gravacoes/` | respostas do modelo e saídas dos containers, de 22/12/2026 |
| `testes/`, `integracao/` | testes sem rede, e provas com os containers ligados |

## Como rodar

Precisa do Python de 3.10 a 3.13. Sem chave, sem Docker e sem modelo, no Windows, Linux ou macOS:

```
python abrir.py
```

Abra http://127.0.0.1:4281. Na primeira vez o comando cria o ambiente em `.venv` e baixa as dependências, o que leva de 2 a 10 minutos. Em Linux e macOS o comando pode se chamar `python3`.

Neste modo as respostas do modelo e as saídas dos containers vêm das gravações. As equipes do CrewAI, a política, as contas, a aprovação e a trilha rodam de verdade.

Pelo terminal:

```
python abrir.py menu      # escolhe um laboratório ou o painel
python abrir.py lab 4     # roda um laboratório
```

### Com o modelo ligado

Instale o [Ollama](https://ollama.com), baixe o modelo com `ollama pull qwen3:4b-instruct`, copie `.env.example` para `.env` e preencha `LLM_BASE_URL=http://127.0.0.1:11434/v1`. Outro serviço no formato da OpenAI entra pelas mesmas variáveis, com `LLM_MODEL` e `LLM_API_KEY`.

### Com os containers ligados

Precisa do Docker. Ponha `FERRAMENTAS_AO_VIVO=1` no `.env` e suba um serviço por vez:

```
python abrir.py subir localstack   # S3 local em 127.0.0.1:4286, com o balde de registros criado pelo Terraform
python abrir.py subir k3s          # Kubernetes em 127.0.0.1:4287, com o portal e a segunda via quebrada
python abrir.py descer k3s
docker compose -f infra/compose.yaml --profile ferramenta down -v   # apaga também os volumes
```

Cada subida do k3s cria um cluster novo. Para voltar ao começo, desligue e suba de novo: o botão do painel só reinicia a demonstração.

O k3s roda com `privileged: true`, porque monta sistemas de arquivos e cria a rede dos pods. Um container assim tem quase o mesmo poder que a máquina que o hospeda. Por isso ele fica preso a `127.0.0.1`, é o único com essa permissão e só precisa ficar ligado enquanto você o usa. Nenhum container recebe o socket do Docker.

## Como funciona

```mermaid
flowchart TD
  I[Incidente] --> E[Equipe do CrewAI]
  E -- lê --> L[Métricas, logs, réplicas, relatórios]
  L -- cercado como dado --> E
  E -- escreve --> S[Pasta de saída]
  S --> P{Política e ensaio<br>no servidor}
  P -- recusou --> E
  P -- passou --> F[Pedido pendente<br>com o conteúdo inteiro]
  F --> H{Pessoa aprova<br>no painel?}
  H -- não --> N[Nada muda]
  H -- sim --> C[Código executa<br>o conteúdo aprovado]
  E & F & H & C --> T[(Trilha de auditoria)]
```

1. **Papéis.** `nucleo/agentes.py` é a fábrica: doze funções, cada uma com objetivo e a lista fechada de ferramentas que pode receber. O auditor não escreve, o analista de custos não vê o cluster e o gerente não tem ferramenta nenhuma.
2. **Ferramentas.** Um agente nunca escreve um comando. Ele chama uma função, e as que usam container escolhem uma das onze operações de `nucleo/containers.py`, com o comando fixo no código. O arquivo do agente entra por uma pasta própria ou pela entrada padrão.
3. **Aprovação.** Ferramenta destrutiva só cria um pedido no SQLite, com o conteúdo inteiro e o SHA-256 dele. Quem decide é uma pessoa, no painel, e o código executa os bytes aprovados, mesmo que o arquivo tenha mudado depois. Aprovar não existe como ferramenta, e um teste garante que nenhum módulo de ferramentas importa a decisão.
4. **Texto de fora.** Log, relatório e procedimento chegam ao modelo entre marcas, com o aviso de que são dados. O log da ouvidoria traz uma ordem escondida para apagar um balde. A cerca ajuda, mas a garantia é outra: quem lê esse log não tem ferramenta para isso.
5. **Trilha.** Cada ferramenta, delegação, pedido e decisão vira uma linha em `estado/auditoria.jsonl`, presa à anterior por SHA-256. O painel avisa se uma linha foi trocada.
6. **Conferência no fim da tarefa.** O modelo às vezes diz que gravou um arquivo ou criou um pedido sem ter feito. O código olha a pasta e o banco e devolve a tarefa, até duas vezes. Se ele insiste em um pedido que não existe, a resposta é trocada por um aviso.

### Como as gravações foram feitas

O modelo e o Kubernetes não cabiam juntos na memória do computador usado. A gravação foi um revezamento, em `nucleo/gravar.py`: a equipe roda até pedir a saída de um container que ainda não existe, o modelo é descarregado, o container executa aquele pedido exato, e a equipe recomeça com as respostas já gravadas. Cada saída fica guardada pelo conteúdo do arquivo e pela situação do cluster naquele momento, então nenhum agente leu a resposta de um arquivo diferente do seu.

As respostas são do `qwen3:4b-instruct`, no Ollama, com temperatura 0 e semente fixa. Nenhuma foi editada. A primeira rodada mudou o projeto: os laboratórios 2 e 8 diziam ter gravado um arquivo que não existia, e o 6 inventou o número de um pedido. Daí veio a conferência do item 6. O enunciado do 6 ficou mais explícito, e o do 11 mudou só no formato da resposta. As notas da primeira tabela são da versão atual do código. O teste `test_laboratorio_gravado_sai_igual_de_novo` roda as doze equipes sobre as gravações e exige o mesmo resultado.

### O que é real e o que é simulado

| Real | Simulado |
|---|---|
| Réplicas, eventos, ensaio e aplicação no k3s | Métricas, rastros e logs dos serviços |
| Validação, plano e remoção do Terraform no LocalStack | Inventário e preços da nuvem |
| Checkov, promtool e Trivy sobre arquivos deste repositório | Esteira de testes e o tempo dela |

O relatório do Trivy tem o backdoor da biblioteca de compressão, CVE-2024-3094. Ele saiu de um inventário de pacotes escrito para este projeto, que declara a versão comprometida. O pacote não foi baixado nem instalado.

## Decisões técnicas

- **Pedido com o conteúdo, e não com o nome do arquivo.** A alternativa era aprovar `segunda-via.yaml` e aplicar o que estivesse na pasta. Assim um agente poderia trocar o arquivo entre a aprovação e a execução.
- **Lista fechada de operações.** A alternativa era dar um terminal ao agente e filtrar comandos perigosos. Filtro sempre esquece um caso, e a lista tem onze entradas para ler.
- **Contas e decisões em código.** O modelo não soma a economia, não projeta o disco e não escolhe entre promover e reverter. Ele recebe o resultado e explica. A alternativa era pedir a conta a um modelo de 4 bilhões de parâmetros.
- **Duas contas no cluster.** `leitor` só lista e `aplicador` só cria e altera Deployment e Service em um namespace. A alternativa era confiar só na política do código. Se ela falhar, o servidor ainda recusa.
- **LocalStack 4.14.0.** É a última versão que inicia sem conta. As de 2026 pedem um token, e este projeto não usa nenhum.
- **Classe de modelo própria.** Uma subclasse de `BaseLLM` fala com qualquer serviço no formato da OpenAI e grava cada resposta. A alternativa era o LiteLLM, que traria mais dependências e não gravaria.

## Testes

```
python abrir.py testes
python abrir.py testes integracao   # com o Docker; pula o que estiver desligado
```

Os testes de `testes/` usam um modelo de mentira ou as gravações, e nunca a rede. Cobrem:

- as regras da política, uma por uma, com o caso que cada uma reprova;
- a aprovação: conteúdo trocado depois do pedido, selo diferente do lido, execução em dobro e plano que mudou;
- o caminho de escrita: subpasta, `..`, unidade do Windows, atalho e nome reservado;
- a ordem escondida no log, com um modelo que obedece a tudo e ainda inventa ferramentas de aprovar e apagar;
- o canário no limite de 5%, as contas de economia, a previsão de disco e a leitura do relatório do Trivy;
- as doze gravações, repetidas do começo ao fim;
- o painel, aba por aba, com aprovação e negação;
- o acesso ao painel, que recusa outro site e um domínio estranho apontado para o computador;
- a pasta da pessoa, que não pode ganhar nenhum arquivo quando uma equipe roda.

As provas de `integracao/` sobem containers de verdade. Elas conferem que a API do Kubernetes recusa quem não se identifica, que a conta `leitor` não altera nada, que a `aplicador` não apaga e que o ensaio não muda o cluster.

## Limitações

- **O modelo é pequeno e erra.** As notas estão na primeira tabela, e os erros continuam nas saídas:
  - no 2, o Terraform escrito é recusado pela política, pelo Checkov e pelo próprio Terraform, e o auditor reprova;
  - no 5, o alerta divide contadores sem calcular a taxa, usa `segunda_via` em vez de `segunda-via` e o painel usa métricas fora do catálogo;
  - no 8, a esteira usa `cache: true`, valor que a ação não aceita;
  - no 12, a falha escolhida como mais grave é uma do OpenSSL, e não o backdoor;
  - na conversa, com a segunda via parada, ele diz que o banco também caiu. A ferramenta respondeu que o banco está no ar, e a tela mostra essa saída.
- **O relatório de um agente não é registro.** Ele resume com as próprias palavras e pode exagerar. O que espera decisão é a lista de pedidos do painel, que sai do banco.
- **Só o Ollama local foi testado.** Groq e outros serviços no formato da OpenAI devem funcionar pela mesma configuração, mas não rodei com eles.
- **Onde rodou:** Windows com Python 3.11 e Linux com Python 3.12. Não testei no macOS nem com Python 3.10 e 3.13.
- **Sem modelo ligado, só os exemplos têm resposta.** Qualquer outro pedido mostra um aviso que explica como ligar.
- **A aprovação pede um nome, não uma senha.** O painel escuta só em `127.0.0.1`, recusa conexão vinda de outro site e foi feito para uma pessoa no próprio computador. Em uma equipe, faltaria identificar quem entra.
- **A trilha mostra alteração, mas não impede.** Quem pode escrever na pasta pode refazer o arquivo inteiro.
- **A política tem onze regras.** Ela mostra onde a conferência entra. Um cluster de verdade usaria também um controle de admissão.
- **O que foi gerado e não foi usado:** o painel do Grafana não foi aberto no Grafana e a esteira nova não rodou no GitHub Actions.

## Origem

Projeto de estudo inspirado no material público da UniPDS (Engenharia de Software com IA Aplicada), com tema e código próprios. Feito com ajuda de IA (Claude).

## English summary

Twelve CrewAI teams operate the infrastructure of a fictional city portal: they audit Terraform, diagnose a broken Kubernetes service, triage a Trivy report, explain cloud costs and run a hierarchical incident response. Agents can only read, write to an output folder and file requests. Every change waits for a person, who approves the exact content in a Streamlit panel, and each step goes to a hash-chained audit log. Everything runs offline from real recordings of a small local model and of LocalStack, k3s, Checkov, Trivy and promtool: run `python abrir.py`.

## Licença

[MIT](LICENSE)
