# Glossário

| Termo | Significado |
| --- | --- |
| e-Servidor | Sistema de ponto e de dados funcionais da Prefeitura |
| Espelho | Relatório Apuração Colaborador do e-Servidor, com as batidas e as situações de cada dia |
| Banco de Horas Analítico | Relatório com os lançamentos e o saldo do banco de horas |
| Período de apuração | Do dia 16 de um mês ao dia 15 do mês seguinte |
| 1Doc | Sistema de protocolos; as justificativas vão em Protocolos Servidores |
| Tolerância | Minutos em cada entrada e saída que não contam como atraso, saída antecipada ou hora extra |
| Limite de hora extra | A hora extra do dia só vai para o banco se passar deste limite |
| Tempo a mais | Tempo antes da entrada e depois da saída da escala, no mesmo dia |
| Inclusão integral | Regra da H7: todo o tempo a mais vai para o banco e todo o atraso é descontado em outro protocolo |
| Peso | Multiplicador da hora extra no banco: dia útil, dia não útil ou horário noturno |
| Horário noturno | Faixa configurável (padrão 22:00 a 05:00) com peso próprio |
| Art. 70 | Abono de falta por motivo particular relevante (LC 56/2004), até 1 por mês e 6 por ano |
| Modo simulação | Faz tudo, menos protocolar; grava em `Justificativas\Simulacao` |
| Chave | Identificador da ocorrência na planilha (data e tipo), usado para não repetir protocolos |

## Códigos do espelho usados pelo bot

| Código | Situação |
| --- | --- |
| 001 | Trabalhando |
| 016 | Horas Extras Não Autorizadas |
| 019 | Ponto Facultativo |
| 101 | Saída Antecipada |
| 103 | Atraso |
| 105 | Saída Intermediária |
| 152 | Falta abonada pelo art. 70 |
| 500 | Folga ou desconto do banco de horas |
| 505 | Hora extra 50% para o banco de horas |
| 523, 533 | Compensação autorizada ou realizada |
| 551 | Esqueceu de efetuar o registro |
| 999 | Marcação inválida |

## Modelos de texto dos protocolos

| Modelo | Uso |
| --- | --- |
| 1 | Abono pelo art. 70 |
| 2 | Falta descontada do banco de horas |
| 3 | Atraso ou saída compensados no mesmo dia |
| 4 | Atraso ou saída descontados do banco de horas |
| 5 | Batida não registrada |
| 6 | Inclusão de horas extras no banco de horas |
| 7 | Desconto do saldo disponível e compensação posterior do restante |
| 8 | Cobrança de lançamento divergente |
