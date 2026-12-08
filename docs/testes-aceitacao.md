# Testes de aceitação

Exemplos concretos das regras. Cada linha tem um teste automático em `tests/test_regras.py`. Escalas usadas: segunda a quinta das 13:00 às 19:00 e sexta das 09:00 às 15:00. Critérios padrão: tolerância 10 min, limite 20 min, pesos 1,5 / 2,0 / 2,0, horário noturno 22:00 a 05:00.

## Banco de horas (H3, H4, H7)

| Dado | Quando o bot analisa | Então | Teste |
| --- | --- | --- | --- |
| Sexta, batidas 09:18 e 15:35 (atraso de 18 min, 35 min a mais) | o tempo a mais passa do limite | protocolo 1: inclusão de 35 min; protocolo 2: desconto de 18 min | `test_tempo_a_mais_acima_do_limite_pede_inclusao_e_desconto_integrais` |
| Segunda, 13:15 e 19:20 (atraso de 15 min, 20 min a mais) | o tempo a mais é igual ao limite | compensação no mesmo dia (15 min) | `test_tempo_a_mais_igual_ao_limite_segue_a_regra_atual` |
| Segunda, 13:30 e 19:15 (atraso de 30 min, 15 min a mais) | o tempo a mais não cobre a falta | desconto de 15 min | `test_tempo_a_mais_menor_que_o_atraso_desconta_a_diferenca` |
| Segunda, 13:10 e 19:00 | atraso dentro da tolerância | nenhuma ocorrência | `test_atraso_dentro_da_tolerancia_nao_gera_nada` |
| Segunda, 13:00 e 19:20 / 13:00 e 19:25 | hora extra sem atraso | nada / inclusão de 25 min | `test_hora_extra_sem_atraso_so_conta_acima_do_limite` |
| Sexta do primeiro exemplo, espelho com 17 min de hora extra não autorizada | conferência antes de protocolar | a inclusão continua com 35 min | `test_credito_integral_nao_usa_a_sobra_calculada_pelo_ponto` |
| Mesmo dia, saldo zerado e sem resposta na tela | desconto integral sem saldo | só a inclusão é protocolada; o desconto fica pendente | `test_sem_saldo_e_sem_resposta_o_desconto_fica_pendente` |

## Critérios do config.ini (H8)

| Dado | Então | Teste |
| --- | --- | --- |
| Tolerância 5 e limite 30, batidas 13:08 e 19:00 | desconto de 8 min | `test_criterios_personalizados_mudam_a_analise` |
| Tolerância 5 e limite 30, batidas 13:00 e 19:25 | nada (25 não passa de 30) | `test_criterios_personalizados_mudam_a_analise` |
| Seção com os valores de exemplo | lidos iguais ao padrão | `test_valores_padrao_do_ini` |
| `tolerancia_minutos = dez`, `inicio_hora_noturna = 25:00`, `peso_dia_util` vazio | o bot para e lista as três linhas | `test_valor_invalido_para_com_a_linha_a_corrigir` |
| config.ini sem a seção `[criterios]` | a seção é criada com os padrões | `test_secao_ausente_e_acrescentada_com_os_padroes` |

## Hora noturna e pesos (H6, H9)

| Dado | Então | Teste |
| --- | --- | --- |
| Trechos 21:00 a 23:00 e 04:00 a 06:00 | 60 min noturnos em cada | `test_minutos_noturnos_atravessando_a_meia_noite` |
| Segunda, 13:00 e 22:30 | inclusão de 210 min, 30 noturnos; crédito esperado 180 x 1,5 + 30 x 2 = 330 min | `test_credito_esperado_com_hora_noturna` |
| Sábado ou feriado, 60 min | crédito esperado 120 min; com peso noturno 3 e 60 min noturnos, 180 min | `test_dia_nao_util_e_feriado_usam_o_peso_maior` |

## Planilha anual (H10) e dia analisado (H11)

| Dado | Então | Teste |
| --- | --- | --- |
| Planilhas de 16/10 a 15/11 e de 16/12 a 15/01, com uma linha repetida | `Justificativas_2026.xlsx` e `Justificativas_2027.xlsx` sem repetição; antigas movidas | `test_planilhas_por_periodo_viram_uma_por_ano_sem_duplicar` |
| Sexta do primeiro exemplo já registrada como compensação | nenhum protocolo novo | `test_dia_compensado_antes_da_regra_nova_nao_e_refeito` |
