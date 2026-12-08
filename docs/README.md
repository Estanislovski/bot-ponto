# Documentação do Bot do Ponto

Documentação no estilo XP (Extreme Programming): o sistema é descrito por histórias curtas, cada uma com critérios de aceitação verificáveis, entregues em iterações pequenas e cobertas por testes automáticos.

* [historias.md](historias.md): cartões das histórias de usuário, com critérios de aceitação
* [testes-aceitacao.md](testes-aceitacao.md): exemplos concretos de cada regra e o teste que a garante
* [releases.md](releases.md): plano de releases, histórico das iterações e backlog
* [glossario.md](glossario.md): termos do ponto, códigos do espelho e modelos de texto
* [fluxograma-banco-de-horas.svg](fluxograma-banco-de-horas.svg): fluxograma BPMN aprovado da regra do banco de horas

Práticas adotadas:

* Cliente presente: toda regra nova passa por perguntas, fluxograma BPMN e aprovação antes do código.
* Entregas pequenas: cada iteração muda uma regra ou um grupo pequeno de regras.
* Testes de aceitação automáticos em `tests/`, rodados com `python -m unittest discover -s tests`.
* Projeto simples: só o necessário para a história da vez; o que fica para depois vai para o backlog.
* Modo simulação: toda mudança roda alguns dias sem protocolar antes de ir para o modo real.
