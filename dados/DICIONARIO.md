# Dicionário da carteira sintética

| Coluna | Uso | Descrição |
| --- | --- | --- |
| id_proposta | identificação | Código fictício da proposta. |
| renda_mensal | modelo | Renda mensal sintética, em reais. |
| comprometimento_renda | modelo | Parcela da renda já comprometida, entre 0 e 1. |
| valor_solicitado | modelo | Valor pedido na proposta, em reais. |
| prazo_meses | modelo | Prazo contratual simulado. |
| tempo_relacionamento_meses | modelo | Tempo fictício de relacionamento. |
| atrasos_12m | modelo | Quantidade sintética de atrasos em 12 meses. |
| score_externo | modelo | Escore externo fictício, de 300 a 900. |
| possui_garantia | modelo | 1 se a proposta simulada tiver garantia. |
| faixa_etaria | auditoria | Faixa etária sintética. Não entra no modelo. |
| regiao | auditoria | Região sintética. Não entra no modelo. |
| inadimplente | alvo | 1 se a proposta sintética inadimpliu. |

A geração é reproduzível com a semente 42. O alvo segue uma relação econômica didática: maior comprometimento, mais atrasos, menor escore, prazo longo e valor alto elevam o risco; relacionamento e garantia reduzem o risco.
