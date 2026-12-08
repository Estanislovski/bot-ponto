# Bot do Ponto

Automação em Python que emite o espelho de ponto, analisa as ocorrências do dia, abre as justificativas no 1Doc e confere se o RH lançou o que foi pedido. Foi feita para servidores da Prefeitura Municipal de Caçador (SC), que usam o e-Servidor para o ponto e o 1Doc para os protocolos, seguindo a LC 56/2004 (Estatuto) e o Decreto 10.317/2022.

## O que o bot faz

Todo dia útil, no horário agendado (17:30):

1. Confere os critérios de atraso e de hora extra do `config.ini`. Se algum valor estiver inválido, para e avisa qual linha corrigir.
2. Entra no e-Servidor e baixa o relatório Apuração Colaborador (espelho) e o Banco de Horas Analítico.
3. Confere se o RH lançou os pedidos feitos há mais de 10 dias. Se não lançou ou lançou errado, movimenta o mesmo protocolo cobrando a correção.
4. Analisa os dias até ontem e abre um protocolo por ocorrência no 1Doc (Protocolos Servidores):

| Situação do dia | O que o bot pede |
| --- | --- |
| Só uma batida | Ajuste do registro (Justificativa) |
| Atraso ou saída antecipada e tempo a mais acima do limite | Inclusão de todo o tempo a mais no banco e, em outro protocolo, desconto de todo o atraso |
| Atraso ou saída antecipada e tempo a mais até o limite, completando a jornada | Compensação no mesmo dia (Justificativa) |
| Atraso ou saída antecipada sem completar a jornada | Desconto da diferença no banco de horas |
| Hora extra acima do limite, sem atraso | Inclusão no banco de horas |
| Falta no dia útil anterior | Pergunta se usa o art. 70 (abono) ou desconto no banco |
| Saldo insuficiente | Pergunta ou usa o modelo de desconto parcial com compensação posterior |

5. Registra tudo numa planilha por ano e mostra um resumo na tela.

Um dia já analisado nunca é refeito, mesmo que a regra ou os critérios mudem depois.

## Requisitos

* Windows 10 ou 11
* Python 3.11 ou mais novo, com "Add Python to PATH"
* Acesso ao e-Servidor e ao 1Doc da Prefeitura

Bibliotecas (instaladas pelo `instalar.bat`): playwright, pdfplumber, openpyxl e keyring.

## Instalação

1. Baixe ou clone o repositório numa pasta fixa, por exemplo `C:\BotPonto`.
2. Rode `instalar.bat`. Ele:
   * cria o `config.ini` a partir do `config.exemplo.ini`, se ainda não existir;
   * instala as bibliotecas e o navegador do Playwright;
   * pede usuário e senha do e-Servidor e do 1Doc, que ficam no Gerenciador de Credenciais do Windows;
   * agenda a tarefa "Bot do Ponto" para os dias úteis às 17:30.
3. Deixe o bot alguns dias em `modo = simulacao` e confira os prints em `logs` e a planilha em `Justificativas\Simulacao`.
4. Troque para `modo = real`.

## Configuração (`config.ini`)

O `config.ini` não vai para o repositório, porque guarda dados pessoais. Use o `config.exemplo.ini` como modelo.

| Seção | Chave | Para que serve |
| --- | --- | --- |
| geral | `modo` | `simulacao` (não protocola) ou `real` |
| geral | `processar_a_partir_de` | Ignora ocorrências antes desta data |
| geral | `mostrar_navegador` | `sim` para acompanhar o navegador |
| art70 | `datas_ja_usadas` | Abonos do art. 70 já usados no ano antes do bot |
| art70 | `prazo_resposta` | Horário limite para responder as perguntas do bot |
| conferencia | `dias_para_conferir` | Dias após o protocolo para conferir o lançamento do RH |
| criterios | `tolerancia_minutos` | Tolerância em cada entrada e saída (padrão 10) |
| criterios | `limite_hora_extra_minutos` | A hora extra precisa passar deste limite (padrão 20) |
| criterios | `peso_dia_util` | Peso da hora extra em dia útil (padrão 1,5) |
| criterios | `peso_dia_nao_util` | Peso em sábado, domingo, feriado e ponto facultativo (padrão 2,0) |
| criterios | `peso_hora_noturna` | Peso da hora extra no horário noturno (padrão 2,0) |
| criterios | `inicio_hora_noturna`, `fim_hora_noturna` | Horário noturno (padrão 22:00 a 05:00) |

Quando um minuto é noturno e também de dia não útil, vale o maior peso. Os pesos são usados para conferir o crédito lançado pelo RH; o protocolo sempre pede o tempo real.

## Uso

| Comando | O que faz |
| --- | --- |
| `executar_agora.bat` | Roda o bot na hora |
| `trocar_senha.bat` | Atualiza usuário e senha |
| `testar_login.bat` | Testa o login no 1Doc com o navegador visível |
| `desinstalar_agendamento.bat` | Remove o agendamento |
| `python bot_ponto.py --teste ESPELHO.pdf BANCO.pdf --hoje dd/mm/aaaa` | Simula a análise com PDFs já baixados, sem navegador |

## Estrutura

```
bot_ponto.py           orquestra a execução
ponto/criterios.py     critérios do config.ini e cálculo da hora noturna
ponto/regras.py        classificação das ocorrências e conferência do RH
ponto/espelho.py       leitura do PDF Apuração Colaborador
ponto/banco_horas.py   leitura do PDF Banco de Horas Analítico
ponto/eservidor.py     emissão dos relatórios no e-Servidor
ponto/umdoc.py         protocolos no 1Doc
ponto/planilha.py      planilha anual de justificativas
ponto/textos.py        modelos de texto dos protocolos
ponto/janelas.py       janelas de pergunta e resumo
tests/                 testes de aceitação das regras
docs/                  documentação no estilo XP
```

Pastas criadas na execução e fora do repositório: `Espelhos`, `Justificativas`, `logs` e `perfil_navegador`.

## Testes

```
python -m unittest discover -s tests
```

Os testes não abrem navegador e não acessam nenhum sistema.

## Documentação

* [Histórias de usuário](docs/historias.md)
* [Testes de aceitação](docs/testes-aceitacao.md)
* [Releases e iterações](docs/releases.md)
* [Glossário](docs/glossario.md)
* [Fluxograma da regra do banco de horas](docs/fluxograma-banco-de-horas.svg)

## Privacidade e segurança

* Senhas ficam no Gerenciador de Credenciais do Windows, nunca em arquivo.
* `config.ini`, espelhos, planilhas, logs e o perfil do navegador estão no `.gitignore`.
* O bot sempre desloga do 1Doc ao terminar.

## Base legal

LC 56/2004 (Estatuto dos Servidores de Caçador), arts. 65, 69 e 70; Decreto 10.317/2022 (IN 01/2022), arts. 9º, 10, 11, 15, 18 e 19.

---

Desenvolvido por Raphaella Cangane
