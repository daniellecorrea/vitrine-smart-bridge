# Vitrine Smart Bridge

## Regras que valem sem nenhum bot

- Segredo nunca vai para log, código ou PR. O CI roda Gitleaks com saída
  mascarada. O teste de `bridge_log.py` verifica a máscara e confirma que o
  workflow usa o filtro antes de escrever nos logs públicos.
- Use só plano grátis. Os checks usam Gitleaks, Ruff e pytest sem licença
  paga. Qualquer mudança de plano fica fora deste fluxo.
- Não faça merge sem os checks `gitleaks` e `test` verdes. Configure os
  dois como obrigatórios na proteção de `main`. Sem essa configuração,
  a pessoa que faz o merge precisa conferir os checks.
- O Telegram não muda. Os testes do bridge sobem o app simulado e verificam o
  log sem enviar mensagens. Não mude canal, credenciais ou agendamento
  para testar o filtro.
