# Releases e iterações

## Plano de releases

| Release | Objetivo | Situação |
| --- | --- | --- |
| R1 | Emitir, analisar, justificar e conferir o ponto todo dia útil | Em uso desde out/2026 |
| R2 | Regras configuráveis e banco de horas com inclusão integral | Iteração I2 (dez/2026) |
| R3 | Interface de configuração e uso por colegas | Backlog |

## Iterações

### I0. Descoberta (out/2026)

* Briefing, regras de negócio e modelos de texto definidos com a usuária.
* Fluxograma BPMN da análise diária aprovado.
* Decisões: Python com Playwright; um protocolo por ocorrência no 1Doc, sem anexo; tolerância de 10 min; banco de horas só acima de 20 min; peso 1,5 em dia útil e 2,0 em dia não útil.

### I1. Primeira versão (out a nov/2026)

* Histórias H1 a H6.
* Modo simulação com prints do formulário, depois modo real.
* Login automático, logout do 1Doc ao terminar e teste de login.
* Planilha de justificativas por período (16 a 15).

### I2. Critérios configuráveis e regra nova do banco de horas (dez/2026)

* H7: tempo a mais acima do limite vira inclusão integral e desconto integral, com pergunta quando o saldo não cobre.
* H8: critérios de atraso e de hora extra no config.ini, com validação que para a execução.
* H9: hora noturna com início e fim configuráveis.
* H10: uma planilha por ano, com migração das planilhas por período.
* H11: dia já analisado não é refeito.
* README, `config.exemplo.ini`, `.gitignore`, esta documentação e testes de aceitação automáticos.

## Backlog

* Interface (janela) para editar os critérios, no lugar de editar o config.ini.
* Cobrança de protocolos registrados sem o código do 1Doc: hoje a divergência aparece no resumo, mas não pode ser cobrada automaticamente.
* Versão para colegas de trabalho, incluindo uma versão portátil para computadores sem permissão de instalação.
