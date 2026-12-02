# Projeto 0: Scanner de Portas TCP

Um programa de linha de comandos, em Python, que verifica que portas TCP estão abertas numa máquina tua. É o degrau antes do sniffer: usa sockets normais (mais fáceis do que os raw), não precisa de `sudo` e cabe em cerca de 15 horas.

| | |
| --- | --- |
| **Linguagem** | Python 3.11 ou mais recente, só biblioteca padrão |
| **Onde corre** | No Ubuntu (WSL2). Também funciona no Windows, mas os testes abaixo usam comandos Linux |
| **Duração** | Cerca de 15 horas, em 7 gates de 1 a 3 horas |
| **Pasta** | `~/projects/security-lab/00-portscan` |
| **Depois disto** | Voltas ao Projeto 1 (sniffer), no Gate 1 |

---

## 1. Regras

1. **Sem IA no código.** As mesmas regras do teu plano: nada de código gerado, nada de depuração feita por IA. Fontes permitidas: docs.python.org, RFCs, páginas `man`, StackOverflow.
2. **Só biblioteca padrão.** Nada de `pip install`. Não precisas de venv.
3. **Só analisas máquinas tuas.** Durante o projeto, o alvo é sempre `127.0.0.1` (o teu próprio computador). Analisar portas de máquinas de outras pessoas sem autorização pode ser ilegal e viola as regras de quase todas as redes (trabalho, universidade, operador). O próprio programa vai recusar endereços públicos (requisito SEG-01).
4. **Diário de aprendizagem.** No `README.md`, regista cada problema que encontraste e como o resolveste.

---

## 2. Conceitos de que precisas

Lê esta secção antes de escrever código. São as ideias, não a implementação.

### Endereço IP e porta

Um endereço IP identifica uma máquina, como a morada de um prédio. Uma porta identifica um programa dentro dessa máquina, como o número de um apartamento. As portas vão de 1 a 65535.

Um programa que quer receber ligações "fica à escuta" numa porta. Alguns números são habituais:

| Porta | Serviço |
| --- | --- |
| 22 | SSH (acesso remoto) |
| 53 | DNS |
| 80 | HTTP |
| 443 | HTTPS |

`127.0.0.1` é um endereço especial que significa "esta mesma máquina". Também se chama *loopback* ou `localhost`.

### Como começa uma ligação TCP

Antes de trocar dados, as duas máquinas fazem um "aperto de mão" em três passos:

```text
   O teu programa                         O alvo
        |                                    |
        | --- SYN  ("quero ligar-me") -----> |
        | <-- SYN-ACK ("pode ser") --------- |
        | --- ACK  ("combinado") ----------> |
        |                                    |
        |        ligação estabelecida        |
```

Não és tu que envias estes pacotes. Pedes ao sistema operativo para se ligar, e ele trata do aperto de mão. O teu programa só fica a saber o resultado.

### Os três estados de uma porta

Quando tentas ligar-te a uma porta, pode acontecer uma de três coisas:

| Estado | O que acontece na rede | O que o teu programa observa |
| --- | --- | --- |
| **Aberta** | Há um programa à escuta. O aperto de mão completa-se. | A ligação é estabelecida, sem erro. |
| **Fechada** | Não há ninguém à escuta. A máquina responde logo com um pacote RST ("aqui não há nada"). | Um erro imediato de "ligação recusada". |
| **Filtrada** | Uma firewall deita fora o teu pedido, ou a máquina não existe. Ninguém responde. | Nada acontece, até o tempo limite (*timeout*) esgotar. |

A diferença entre fechada e filtrada é a razão de existir um timeout: sem ele, o programa ficava à espera muito tempo por uma resposta que nunca chega.

### Banners

Alguns serviços apresentam-se assim que te ligas. Um servidor SSH, por exemplo, envia logo uma linha como `SSH-2.0-OpenSSH_9.6`. A isso chama-se *banner*, e diz-te que programa está por trás da porta.

Outros serviços, como o HTTP, ficam calados à espera que o cliente fale primeiro. Nesses, não há banner para ler.

### Bytes e texto

Tudo o que chega da rede são **bytes**, não texto. Para mostrar um banner no ecrã tens de converter os bytes em texto, e essa conversão pode falhar se os bytes não forem texto válido. O programa não pode rebentar por causa disso.

Esta ideia é a base do sniffer: lá, tudo são bytes.

---

## 3. Como funciona o programa

### Exemplo de utilização

Com um servidor web de teste a correr na porta 8000:

```text
$ python3 -m portscan 127.0.0.1 -p 7998-8002 -v
A analisar 127.0.0.1: 5 portas, timeout 1.0 s

PORTA   ESTADO     SERVIÇO   BANNER
7998    fechada
7999    fechada
8000    aberta     -
8001    fechada
8002    fechada

Resumo: 1 aberta, 4 fechadas, 0 filtradas, 0 erros em 0.01 s
```

Sem `-v`, só aparecem as portas abertas (e o resumo).

### O que o programa faz, passo a passo

1. **Lê os argumentos**: o alvo, a lista de portas, o timeout e as opções.
2. **Valida tudo antes de tocar na rede.** Se algum argumento for inválido, explica o problema e termina com o código de saída certo (secção 4). Nenhuma ligação é tentada.
3. **Resolve o alvo.** Se for um nome (`localhost`), converte-o num endereço IP. Depois confirma que o endereço é de loopback ou de rede privada. Se não for, recusa.
4. **Transforma a especificação de portas numa lista**: `22,80,8000-8002` passa a ser 22, 80, 8000, 8001, 8002, por ordem crescente e sem repetidos.
5. **Para cada porta da lista:**
   1. cria um socket TCP novo;
   2. define o timeout;
   3. tenta ligar-se ao alvo nessa porta;
   4. classifica o resultado: aberta, fechada, filtrada ou erro;
   5. se estiver aberta e a opção `--banner` estiver ativa, espera por dados até ao timeout e guarda a primeira linha;
   6. fecha o socket, **sempre**, mesmo quando houve erro;
   7. imprime a linha dessa porta (se for para mostrar).
6. **Imprime o resumo**: quantas portas em cada estado e quanto tempo demorou.
7. **Termina com o código de saída** correspondente.

Se carregares em Ctrl+C a meio, o programa pára, imprime o resumo do que já fez e termina sem *traceback*.

### As peças do programa

Cada ficheiro tem uma única responsabilidade. Isto é igual ao que vais fazer no sniffer.

```text
00-portscan/
├── README.md
├── portscan/
│   ├── __init__.py     # vazio, torna a pasta um pacote
│   ├── __main__.py     # ponto de entrada de python3 -m portscan
│   ├── cli.py          # argumentos, validação, códigos de saída
│   ├── ports.py        # transforma "22,80,8000-8002" numa lista de números
│   ├── target.py       # resolve o alvo e decide se é permitido
│   ├── scanner.py      # o único ficheiro que toca em sockets
│   └── output.py       # cabeçalho, linhas da tabela, resumo, limpeza do banner
└── tests/
    ├── __init__.py     # vazio
    ├── test_ports.py
    ├── test_target.py
    └── test_output.py
```

As funções de `ports.py`, `target.py` e `output.py` são **funções puras**: recebem valores, devolvem valores, não imprimem nada e não tocam na rede. Por isso podem ser testadas sem servidor nenhum.

---

## 4. Requisitos

Cada requisito tem um ID. Usa-o nas mensagens de commit e nos nomes dos testes.

### Linha de comandos

| ID | Requisito |
| --- | --- |
| CLI-01 | `python3 -m portscan <alvo>` inicia a análise. O alvo é obrigatório e pode ser um endereço IPv4 ou um nome (`localhost`). |
| CLI-02 | `-p` define as portas: uma (`80`), uma lista (`22,80,443`), um intervalo (`8000-8010`) ou uma mistura (`22,80,8000-8010`). Sem `-p`, analisa de 1 a 1024. |
| CLI-03 | `--timeout` define o tempo limite por porta, em segundos, com casas decimais. Por omissão é 1.0. |
| CLI-04 | `-v` mostra todas as portas, não só as abertas. `--banner` tenta ler o banner das portas abertas. |
| CLI-05 | `--help` lista todas as opções, cada uma com uma linha de descrição. |
| CLI-06 | Argumentos inválidos dão uma mensagem clara no stderr e código de saída 2: porta fora de 1 a 65535, intervalo invertido (`100-50`), texto em vez de número, timeout menor ou igual a 0. |
| CLI-07 | Um nome que não existe dá uma mensagem clara e código de saída 3, sem traceback. |

### Segurança

| ID | Requisito |
| --- | --- |
| SEG-01 | O programa só aceita alvos de loopback (`127.0.0.0/8`) ou de redes privadas (`10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`). Qualquer outro endereço é recusado com uma mensagem clara e código de saída 4, sem tentar nenhuma ligação. A regra aplica-se ao endereço IP final, depois de resolver o nome. |

### Análise

| ID | Requisito |
| --- | --- |
| SCN-01 | Para cada porta, o programa tenta uma ligação TCP (IPv4) com o timeout definido. |
| SCN-02 | Cada porta é classificada como **aberta**, **fechada** ou **filtrada**, conforme a tabela da secção 2. |
| SCN-03 | Qualquer outro erro de rede (por exemplo "rede inacessível") é mostrado como **erro**, com o motivo, e contado no resumo. Nunca provoca um traceback. |
| SCN-04 | Todos os sockets são fechados, mesmo quando a ligação falha. |
| SCN-05 | As portas são analisadas por ordem crescente e sem repetidos: `-p 80,80,79-81` analisa 79, 80 e 81. |
| SCN-06 | Ctrl+C interrompe a análise, imprime o resumo do que já foi feito e termina com o código de saída 130, sem traceback. |

### Banners

| ID | Requisito |
| --- | --- |
| BAN-01 | Com `--banner`, depois de uma ligação bem-sucedida, o programa espera por dados até ao timeout e lê no máximo 1024 bytes. |
| BAN-02 | Mostra só a primeira linha do banner, com 80 caracteres no máximo. Bytes que não são texto visível são substituídos, e bytes que não são UTF-8 válido não fazem o programa falhar. |
| BAN-03 | Se não chegarem dados a tempo, a porta continua a ser **aberta**, só que sem banner. Não é um erro. |

### Saída

| ID | Requisito |
| --- | --- |
| OUT-01 | Antes da análise, uma linha indica o alvo (o IP final), o número de portas e o timeout. |
| OUT-02 | Cada porta mostrada ocupa uma linha, com colunas alinhadas: porta, estado, serviço, banner. |
| OUT-03 | A coluna do serviço mostra o nome habitual da porta (`ssh` para 22, `http` para 80), ou `-` se não for conhecida. Pista: o módulo `socket` tem uma função que converte um número de porta num nome de serviço. |
| OUT-04 | No fim, o resumo mostra quantas portas ficaram em cada estado e a duração total. |
| OUT-05 | Quando a análise chega ao fim, o código de saída é 0, haja ou não portas abertas. |

### Códigos de saída

| Código | Significado |
| --- | --- |
| 0 | Análise concluída |
| 2 | Argumentos inválidos |
| 3 | O nome do alvo não existe |
| 4 | Alvo não permitido (endereço público) |
| 130 | Interrompido com Ctrl+C |

### Qualidade do código

| ID | Requisito |
| --- | --- |
| QUA-01 | O código segue a estrutura de ficheiros da secção 3. Só `scanner.py` e `target.py` usam o módulo `socket`. |
| QUA-02 | Há pelo menos 12 testes com `unittest`, e todos passam com `python3 -m unittest`. Cobrem a conversão de portas (casos válidos e inválidos), a decisão sobre alvos permitidos e a limpeza do banner. |
| QUA-03 | Não há nenhum `except:` vazio nem `except Exception`. Apanhas só os erros que esperas. |
| QUA-04 | Todos os `import` são da biblioteca padrão. |
| QUA-05 | O `README.md` explica como correr o programa, descreve por palavras tuas a diferença entre aberta, fechada e filtrada, e tem o diário de aprendizagem. |

---

## 5. Critérios de aceitação

O projeto está concluído quando os 12 passam. Corre tudo dentro de `~/projects/security-lab/00-portscan`.

**Preparação:** num segundo terminal, arranca um servidor web de teste e deixa-o a correr:

```bash
python3 -m http.server 8000 --bind 127.0.0.1
```

- [ ] **CA-1 Porta aberta.** `python3 -m portscan 127.0.0.1 -p 8000` mostra a porta 8000 como aberta. A seguir, `echo $?` mostra 0.
- [ ] **CA-2 Intervalo.** `python3 -m portscan 127.0.0.1 -p 7990-8010 -v` mostra 21 linhas, por ordem. Só a 8000 está aberta, e o resumo diz `1 aberta, 20 fechadas, 0 filtradas, 0 erros`. Sem `-v`, aparece só a linha da 8000.
- [ ] **CA-3 Porta fechada.** Pára o servidor (Ctrl+C no segundo terminal) e repete o CA-1 com `-v`: a porta 8000 aparece agora como fechada. Volta a arrancar o servidor.
- [ ] **CA-4 Lista de portas.** `python3 -m portscan 127.0.0.1 -p 8000,8000,7999-8001 -v` mostra exatamente 3 linhas: 7999, 8000, 8001.
- [ ] **CA-5 Argumentos inválidos.** Cada um destes dá uma mensagem clara e código de saída 2, sem traceback: `-p 0`, `-p 70000`, `-p 100-50`, `-p abc`, `--timeout 0`.
- [ ] **CA-6 Alvos recusados.** `python3 -m portscan nao-existe.invalid -p 80` termina com o código 3. `python3 -m portscan 8.8.8.8 -p 53` é recusado com o código 4.
- [ ] **CA-7 Banner.** No segundo terminal, cria um serviço falso que envia um banner:

  ```bash
  printf 'SSH-2.0-Teste\r\n' | nc -l 127.0.0.1 9000
  ```

  `python3 -m portscan 127.0.0.1 -p 9000 --banner` mostra a porta aberta com o banner `SSH-2.0-Teste`. Com o servidor web, `-p 8000 --banner` mostra a porta aberta, sem banner, ao fim de cerca de 1 segundo.
- [ ] **CA-8 Banner com lixo.** Repete o CA-7 com bytes aleatórios no lugar do texto:

  ```bash
  head -c 200 /dev/urandom | nc -l 127.0.0.1 9000
  ```

  O programa mostra a porta como aberta e não falha. O banner aparece limpo, numa só linha.
- [ ] **CA-9 Timeout.** `python3 -m portscan 10.255.255.1 -p 80 --timeout 1 -v` demora cerca de 1 segundo e mostra a porta como filtrada. Com `--timeout 3`, demora cerca de 3 segundos. Se a tua rede responder "inacessível", o estado será erro, e isso também é aceitável, desde que não haja traceback.
- [ ] **CA-10 Ctrl+C.** Arranca `python3 -m portscan 10.255.255.1 -p 1-100 --timeout 2 -v` e carrega em Ctrl+C ao fim de alguns segundos. O programa imprime o resumo parcial, sem traceback, e `echo $?` mostra 130.
- [ ] **CA-11 Comparação com o sistema.** `ss -tln` lista as portas TCP à escuta na tua máquina. `python3 -m portscan 127.0.0.1 -p 1-10000` mostra como abertas as mesmas portas que o `ss` indica para `127.0.0.1`, `0.0.0.0` ou `*`.
- [ ] **CA-12 Testes e README.** `python3 -m unittest` passa com 12 testes ou mais. O README cumpre o QUA-05.

---

## 6. Gates

Trabalha num gate de cada vez. Um gate está passado quando a verificação passa: marca-o, faz commit e avança.

- [ ] **Gate 0: Terreno pronto (~1 h).** Cria a pasta e a estrutura de ficheiros, e faz `git init`. O `__main__.py` chama uma função de outro ficheiro do pacote, que imprime uma mensagem qualquer.
  *Passa quando:* `python3 -m portscan` imprime a mensagem.
  *Aprendes:* pacotes, `__init__.py`, `__main__.py`, `import`.

- [ ] **Gate 1: Uma porta (~2 h).** Com o alvo `127.0.0.1` e a porta `8000` escritos diretamente no código, o programa diz se a porta está aberta ou fechada.
  *Passa quando:* diz "aberta" com o servidor web a correr e "fechada" com ele parado, sem traceback em nenhum dos casos.
  *Aprendes:* criar um socket (família, tipo), ligar, fechar, apanhar um erro específico.
  *Cobre:* SCN-01, SCN-04.

- [ ] **Gate 2: Três estados (~2 h).** Acrescenta o timeout e a classificação completa.
  *Passa quando:* mudando o alvo no código para `10.255.255.1`, o programa espera o tempo do timeout e diz "filtrada" (ou "erro", com o motivo).
  *Aprendes:* timeouts, tipos diferentes de erros de rede.
  *Cobre:* SCN-02, SCN-03.

- [ ] **Gate 3: Linha de comandos (~2,5 h).** Sai tudo o que estava fixo no código: alvo, uma porta com `-p`, `--timeout`. Entram a validação do alvo e os códigos de saída. Escreve os primeiros testes, para a função que decide se um alvo é permitido.
  *Passa quando:* o CA-6 passa, e `-p 0`, `-p abc` e `--timeout 0` dão o código 2.
  *Aprendes:* `argparse`, códigos de saída, stderr, o módulo `ipaddress`, `unittest`.
  *Cobre:* CLI-01, CLI-03, CLI-05, CLI-07, SEG-01.

- [ ] **Gate 4: Muitas portas (~3 h).** Escreve a função pura que converte a especificação de portas numa lista, com os seus testes. Junta o ciclo, o `-v`, a tabela, os nomes dos serviços e o resumo.
  *Passa quando:* CA-1 a CA-5 e CA-11 passam.
  *Aprendes:* funções puras, testar casos inválidos, formatar colunas.
  *Cobre:* CLI-02, CLI-04, CLI-06, SCN-05, OUT-01 a OUT-05.

- [ ] **Gate 5: Banners (~2 h).** Lê dados de uma ligação aberta e limpa-os para mostrar. A limpeza é uma função pura, com testes.
  *Passa quando:* CA-7 e CA-8 passam.
  *Aprendes:* receber bytes, converter bytes em texto, lidar com bytes inválidos.
  *Cobre:* BAN-01 a BAN-03.

- [ ] **Gate 6: Acabamentos (~2 h).** Ctrl+C, revisão dos `except`, os testes que faltam e o README.
  *Passa quando:* CA-9, CA-10 e CA-12 passam, ou seja, os 12 critérios estão cumpridos.
  *Cobre:* SCN-06, QUA-01 a QUA-05.

---

## 7. O que levas daqui para o sniffer

| O que aprendes aqui | Onde o usas no sniffer |
| --- | --- |
| Pacotes, `__main__.py`, `import` | Gate 1: a estrutura é a mesma |
| Criar um socket escolhendo família e tipo | Gate 1: a mesma chamada, com outra família e outro tipo |
| `argparse`, códigos de saída, mensagens no stderr | Gate 2 |
| Funções puras e `unittest` | Gate 3 em diante: cada decoder é uma função pura |
| Bytes, conversão para texto, bytes inválidos | Gates 3, 7 e 9: no sniffer tudo são bytes |
| Aperto de mão TCP, RST, portas | Gate 6: vais ver esses pacotes com os teus olhos |
| Ctrl+C sem traceback e resumo final | Gate 6: as estatísticas de saída |
| Nunca falhar com dados inesperados | Gate 9: robustez |

Quando o sniffer estiver pronto, podes pô-lo a ouvir o `lo` enquanto corres este scanner. Vais ver os SYN que o scanner provoca e os RST das portas fechadas.

---

## 8. Onde ler

| Tema | Fonte |
| --- | --- |
| Introdução a sockets, para principiantes | [Socket Programming HOWTO](https://docs.python.org/3/howto/sockets.html) |
| Criar sockets, ligar, timeouts, receber dados | [socket](https://docs.python.org/3/library/socket.html): secções "Creating sockets", "Socket Objects" e "Notes on socket timeouts" |
| Os erros que uma ligação pode dar | [Built-in Exceptions](https://docs.python.org/3/library/exceptions.html): secção "OS exceptions" |
| Linha de comandos | [Argparse Tutorial](https://docs.python.org/3/howto/argparse.html) |
| Endereços privados e de loopback | [ipaddress](https://docs.python.org/3/library/ipaddress.html) |
| Bytes e texto | [Unicode HOWTO](https://docs.python.org/3/howto/unicode.html) |
| Pacotes e `__main__.py` | [`__main__`](https://docs.python.org/3/library/__main__.html) |
| Testes | [unittest](https://docs.python.org/3/library/unittest.html) |
| O aperto de mão TCP | [RFC 9293](https://www.rfc-editor.org/rfc/rfc9293), secção 3.5 |
| Comandos de teste | `man nc`, `man ss` |

---

## 9. Extras opcionais

Só depois de os 12 critérios passarem.

- **Mais rápido:** analisar várias portas ao mesmo tempo com `concurrent.futures`.
- **Saída em JSON:** `--json` imprime o resultado num formato que outros programas conseguem ler.
- **Banner HTTP:** nas portas sem banner, enviar um pedido HTTP mínimo e mostrar o cabeçalho `Server` da resposta.
