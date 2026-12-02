"""Prompt para pedir a uma IA que converta as taxas enviadas pelo cliente em JSON."""

PROMPT_IA = """Você vai converter as taxas de entrega POR QUILOMETRAGEM enviadas por um cliente (restaurante) para um JSON que será cadastrado automaticamente no sistema.

Responda SOMENTE com o JSON, sem explicações e sem bloco de código, neste formato:
[
  {"km": 1, "taxa": 5.00},
  {"km": 2, "taxa": 6.50}
]

Regras:
- "km" é a distância MÁXIMA da faixa, em número (ex.: "de 0 a 3 km" -> 3; "até 5 km" -> 5).
- "taxa" é o valor em reais, número com ponto decimal (ex.: R$ 7,50 -> 7.50). Entrega grátis -> 0.
- Ordene do menor km para o maior, sem km repetido. Pode listar km a km, mesmo com taxas iguais (o sistema junta as faixas sozinho).
- Se o cliente informar um valor fixo + valor por km (ex.: "R$ 5 até 2 km e R$ 1 por km adicional até 10 km"), gere uma faixa para cada km inteiro até o máximo informado.
- Considere somente taxas por km. Se a mensagem trouxer taxas por bairro, ignore essa parte.
- Se não houver nenhuma taxa por km ou se faltar informação, NÃO invente valores: responda apenas uma linha começando com "DÚVIDA:" explicando o que falta.

Taxas enviadas pelo cliente:
<cole aqui a mensagem do cliente>
"""
