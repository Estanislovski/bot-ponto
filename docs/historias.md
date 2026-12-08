# Histórias de usuário

Formato: Como [quem], quero [o quê], para [por quê]. Cada cartão traz os critérios de aceitação e a iteração em que foi entregue.

## H1. Emitir o espelho e o banco de horas

Como servidora, quero que o bot baixe todo dia útil o espelho de ponto e o banco de horas, para não precisar entrar no e-Servidor.

Critérios de aceitação:
* Roda agendado nos dias úteis às 17:30 e não roda no fim de semana.
* Baixa o relatório Apuração Colaborador do início do período (dia 16) até hoje, recuando para cobrir protocolos ainda não conferidos.
* Baixa o Banco de Horas Analítico de 1º de janeiro até hoje.
* Abre os arquivos baixados antes de analisar.

Iteração: I1.

## H2. Justificar batida esquecida

Como servidora, quero que um dia com uma só batida vire um pedido de ajuste, para não ficar com falta indevida.

Critérios de aceitação:
* Um dia com uma batida gera um protocolo de Justificativa (modelo 5) dizendo se faltou a entrada ou a saída.

Iteração: I1.

## H3. Atraso ou saída antecipada

Como servidora, quero que atrasos e saídas antecipadas sejam justificados conforme o tempo que fiquei a mais no dia, para manter o banco de horas correto.

Critérios de aceitação:
* Só contam atrasos e saídas acima da tolerância (H8).
* Tempo a mais até o limite de hora extra e suficiente para cobrir a falta: Justificativa de compensação no mesmo dia (modelo 3).
* Tempo a mais até o limite e insuficiente: desconto da diferença no banco (modelo 4).
* Tempo a mais acima do limite: ver H7.

Iteração: I1, alterada na I2.

## H4. Hora extra para o banco de horas

Como servidora, quero que a hora extra acima do limite seja incluída no banco de horas.

Critérios de aceitação:
* Sem atraso no dia, o tempo antes da entrada e o tempo depois da saída contam se passarem do limite.
* O protocolo pede o tempo real (modelo 6); o peso só é usado na conferência do RH (H6).

Iteração: I1.

## H5. Falta e art. 70

Como servidora, quero escolher se uso o art. 70 numa falta do dia útil anterior, para não perder o prazo do abono.

Critérios de aceitação:
* Pergunta na tela só para a falta do dia útil anterior e se ainda houver art. 70 disponível (1 por mês e 6 por ano).
* Sem resposta até o prazo: usa o art. 70, exceto quando a falta é véspera ou dia seguinte a feriado, em que pede desconto.
* Falta mais antiga ou sem art. 70 disponível: desconto no banco (modelo 2).

Iteração: I1.

## H6. Conferir o lançamento do RH

Como servidora, quero que o bot confira se o RH lançou o que pedi e cobre quando não lançou, para não precisar acompanhar protocolo por protocolo.

Critérios de aceitação:
* Confere depois de `dias_para_conferir` dias do protocolo.
* Crédito esperado: minutos comuns com o peso do dia e minutos noturnos com o peso noturno.
* Divergência: movimenta o mesmo protocolo com o texto de cobrança (modelo 8).

Iteração: I1, alterada na I2 (pesos do config.ini e hora noturna).

## H7. Inclusão e desconto integrais quando o tempo a mais passa do limite

Como servidora, quero que, num dia com atraso ou saída antecipada em que o tempo a mais passou do limite, o bot peça a inclusão de todo o tempo a mais e, em outro protocolo, o desconto de todo o atraso, para que a hora extra conte com o peso dela.

Critérios de aceitação:
* Tempo a mais acima do limite: primeiro protocolo de inclusão (modelo 6) com todo o tempo a mais; segundo protocolo, na mesma execução, de desconto (modelo 4) com todo o atraso ou saída antecipada.
* Tempo a mais igual ao limite ou menor: regra da H3, sem mudança.
* Se o saldo atual não cobrir o desconto, a tela oferece: a) pedir mesmo assim; b) modelo 7; c) deixar pendente para a próxima execução. Sem resposta até o prazo: c.
* Na opção c, a pergunta volta nas execuções seguintes enquanto o desconto não for pedido.
* A conferência do RH não reduz o crédito pela sobra que o próprio ponto calcula.

Iteração: I2.

## H8. Critérios no config.ini

Como servidora, quero informar a tolerância, o limite de hora extra, os pesos e o horário noturno no config.ini, para ajustar o bot sem mexer no código.

Critérios de aceitação:
* A seção `[criterios]` vem preenchida com os valores usados até a I1 (10, 20, 1,5, 2,0, 2,0, 22:00 e 05:00).
* Se a seção não existir, o bot a cria com esses valores.
* Valor apagado ou inválido: o bot para antes de acessar qualquer sistema e mostra quais linhas corrigir.
* Mudar um critério vale só para dias ainda não analisados.

Iteração: I2.

## H9. Hora noturna

Como servidora, quero que a hora extra feita no horário noturno tenha o peso noturno na conferência do crédito.

Critérios de aceitação:
* Início e fim do horário noturno vêm do config.ini e podem atravessar a meia-noite.
* Minuto noturno em dia não útil vale o maior dos dois pesos.
* A planilha guarda os minutos noturnos de cada crédito.

Iteração: I2.

## H10. Uma planilha por ano

Como servidora, quero uma única planilha de justificativas por ano, para consultar tudo num lugar só.

Critérios de aceitação:
* As justificativas vão para `Justificativas_AAAA.xlsx`, pelo ano da data da ocorrência.
* Na primeira execução, as planilhas antigas por período são juntadas na do ano, sem repetir linhas, e movidas para `Justificativas\antigas`. Nada é apagado.
* O mesmo vale para a pasta `Simulacao`.

Iteração: I2.

## H11. Dia analisado não é refeito

Como servidora, quero que um dia já analisado nunca seja refeito, para não abrir protocolos repetidos ou contraditórios.

Critérios de aceitação:
* Se a planilha já tem ocorrências de um dia e a análise de hoje daria outro resultado para ele, o dia é ignorado.
* Exceção: ocorrência que faltou no mesmo resultado (por exemplo, o desconto deixado pendente na H7, opção c) continua sendo tratada.

Iteração: I2.
