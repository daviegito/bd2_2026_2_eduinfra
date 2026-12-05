# Conferência do painel com Censo e ENEM reais (#100)

**Painel conferido:** artefato `site-documentacao` da execução do PR #119 em 05/12/2026 (18:29 UTC), com as fontes reais e a `main` já com o commit
`44dda9c` (comparação por rede, UF e localização). `painel.html` com SHA-256 `aa37938b…2a2dd`. Ano 2024, referência de infraestrutura 2024-11-03.
**Gold:** consultas diretas do passo temporário do CI (`consultas-conferencia.sql`, saída em `saida-consultas.txt`).
O painel de 30/11, usado na primeira leitura, ficou desatualizado depois desse commit e não vale mais para as frases e a ordem.

## Resultado

Tudo o que o painel mostra em número bate com o banco. Os pontos abaixo ficam para o grupo decidir.

| Conferência | Painel | Gold |
| --- | --- | --- |
| Cobertura (29.400 códigos, 25.179 no Censo, 4.221 sem junção, 85,6%) | igual | igual |
| Escolas do Censo: Brasil, DF, Brasil estadual | 181.065 / 1.325 / 29.558 | `dim_escola`: igual; `infra_por_uf`: 181.065 nos 17 itens |
| Com nota, média, desvio: Brasil | 25.151, 528,7, 60,5 | igual (tabela do recorte e recálculo por escola) |
| Com nota, média, desvio: DF | 241, 561,4, 61,3 | igual |
| Com nota, média, desvio: Brasil estadual | 17.706, 499,1, 36,5 | igual |
| Perfil nacional, esgoto / lab. de ciências / refeitório | 84,7/54,6, 66,2/42,6, 68,2/46,8 | igual, com denominador só de situação conhecida (5.029 e 5.033 escolas) |
| Supressão: 756 linhas, 96 suprimidas, 0 sem nota | igual | igual, sem erro nos dois sentidos |
| Comparações: 12.852 linhas, 6.054 sem diferença | igual | igual |
| `nao_informado` | 0 desconhecidos | 0, e `infra_por_uf` só tem `existente` e `inexistente` |

## A ordem do perfil

A consulta de perfil por `ordem` deixou de colocar o esgoto entre os três primeiros itens. Não é erro: a `ordem` agora é a do módulo
`perfil_alto_baixo_desempenho.sql` (`order by abs(diferenca_ajustada_pp) desc`), que compara escolas da mesma rede, UF e localização. O esgoto,
que parecia o item que mais separava as faixas (30,1 pontos percentuais de diferença bruta), cai para 6,9 pontos quando a comparação é feita
dentro de rede, UF e localização, e passa a ser o 13º. A lista do painel (laboratório de ciências, refeitório e almoxarifado) coincide com a
consulta direta ao Gold, e a ordem está correta nos 30 grupos de rede e área do painel (nenhum fora de ordem; `diferenca_clara` coerente nas 1.380 linhas).

## Frases geradas pelo painel (Brasil, DF, rede estadual)

- **Brasil:** os itens que mais separam são laboratório de ciências, refeitório e almoxarifado. Comparando escolas da mesma rede, UF e localização,
  68,1% das escolas de maior desempenho têm laboratório de ciências, contra 46,8% das de menor. As maiores diferenças de nota a favor de quem tem
  o item: laboratório de ciências (11,5 pontos, margem de 1,0), biblioteca (11,2, margem de 1,4) e quadra de esportes (7,8, margem de 1,3).
- **DF:** quatro das cinco frases continuam nacionais ("No Brasil, em todas as redes…"). A frase do DF diz que as maiores diferenças de nota
  aparecem em quadra de esportes (75,1 pontos, margem de 38,8), refeitório (25,9, margem de 11,9) e rampas (17,7, margem de 16,4).
- **Rede estadual:** laboratório de ciências, refeitório e almoxarifado também lideram o perfil. Maiores diferenças de nota: biblioteca (13,5 pontos,
  margem de 1,5), laboratório de ciências (10,5) e quadra de esportes (6,4).

## Supressão e recortes pequenos

- 756 linhas, 96 suprimidas (1 a 9 escolas com nota) e 84 combinações sem nenhuma escola com nota (14 pares UF × rede, todos municipais, vezes 6 áreas);
  180 de 840 combinações não mostram média. A regra está aplicada de forma consistente.
- Comparações: 6.054 de 12.852 sem diferença e 6.798 sem diferença ajustada. 2.340 comparações são "claras" (diferença maior que a margem).
- BA/municipal (6 escolas com nota) e AC/municipal (0) mostram a mensagem "Este recorte não permite uma conclusão".

## Achados e decisões para o grupo

1. **Frases nacionais em recortes por UF.** Em DF e em outros estados, o perfil é nacional e o painel diz "No Brasil", então não engana, mas quem escolhe um estado
   lê quatro frases de outro recorte. Em RR/federal (4 escolas com nota, média suprimida) o painel mostra uma frase nacional ("33,9% das escolas de maior desempenho ficam em MG")
   em vez da mensagem de recorte sem conclusão. Decisão: aceitar com aviso, ou esconder as frases do perfil nacional quando o recorte tem UF.
2. **Diferença grande com margem larga.** No DF, quadra de esportes aparece com 75,1 pontos e margem de 38,8. O painel mostra a margem e só exibe diferença "clara", então o risco
   da primeira versão (conclusão sem margem) foi tratado. Decisão: manter, ou exigir um mínimo de escolas por lado maior para a frase "maiores diferenças".
3. **28 escolas com média geral nula.** O Censo identifica 25.179 escolas e 25.151 têm nota. O painel e o gold concordam, então a diferença vem da carga. A causa continua sem
   confirmação, e o glossário do painel não explica. Decisão: acrescentar uma frase ao glossário.
4. **`nao_informado`.** Efeito zero em 2024: contar desconhecidos como "não tem" não mudaria nenhum percentual. O modelo já exclui desconhecidos do denominador. Sugestão: não mostrar a proporção agora;
   rever se uma carga futura trouxer `nao_informado`.

## O que ficou de fora

- Município e localização como filtro do painel: só UF, rede e área foram conferidas.
- Outras UFs, áreas e itens além da amostra das consultas: as conferências cobrem Brasil, DF e rede estadual, e os totais das 756 linhas.
- O passo temporário do CI que rodou as consultas foi removido junto com esta evidência. Para repetir a conferência, as consultas estão em `docs/evidencias/issue-100/consultas-conferencia.sql`.
- As diferenças ajustadas e os três primeiros itens de `comparacao_com_sem_item` citados em "Frases geradas pelo painel" saem do JSON do `painel.html`, não da saída
  das consultas; `saida-consultas.txt` confere contagens, médias, supressão e o perfil.

## Ressalvas para reutilizar as consultas

`consultas-conferencia.sql` é o script que gerou `saida-consultas.txt`, e por isso as consultas e os `\echo` ficam como foram executados. Antes de repeti-lo numa carga futura:

- **Join da consulta 3.** `dim_escola_infraestrutura` é uma tabela com histórico (uma linha por versão de cada escola). O `join ... using (co_entidade)` duplicaria escolas se
  houver mais de uma versão, e deixaria de fora quem não tem linha. Em 2024 o resultado coincide com `perfil_alto_baixo_desempenho` (5.029 e 5.033 escolas), então não houve duplicação.
  Numa carga com vistorias, filtre `is_current` ou leia as colunas de item de `escola_desempenho_infra`.
- **Denominador da consulta 3.** A conta usa `in ('existente', 'inexistente')`. O modelo `int_perfil_por_estrato.sql` define situação conhecida como diferente de `nao_informado`,
  o que inclui `em_obra` e `inutilizavel`. Em 2024 não muda nenhum percentual; alinhe a consulta ao modelo antes de usá-la com vistorias.
- **Ano em `dim_escola` (consultas 2a, 2b e 2c).** Falta filtrar `ano_censo_referencia = 2024`. Em 2024 os totais coincidem com `infra_por_uf` (181.065, 1.325 e 29.558); filtre o ano se a tabela passar a ter mais de um.
- **Textos do script.** O cabeçalho cita o painel de 30/11 e o `\echo` da consulta 3 ainda lista o esgoto entre os três primeiros itens; ambos eram verdade antes do commit `44dda9c`. O painel conferido é o de 05/12.
  Para rodar a partir da raiz do repositório, use o caminho `docs/evidencias/issue-100/consultas-conferencia.sql`.

## Decisões do grupo (05/12/2026)

1. **Frases nacionais em recortes por UF:** esconder. Quando o recorte tem estado, o painel deixa de mostrar as frases do perfil nacional e fica só com as
   do próprio estado; se não sobrar nenhuma, mostra a mensagem de recorte sem conclusão. A mudança entra na issue de acompanhamento.
2. **Diferença grande com margem larga:** manter como está. O painel já mostra a margem e só destaca diferença maior que ela.
3. **28 escolas com média geral nula:** acrescentar uma frase ao glossário, dizendo que há escolas encontradas no Censo sem média geral e que por isso
   o número de escolas com nota é menor que o de escolas encontradas. A causa não foi confirmada e o texto não deve afirmá-la.
4. **`nao_informado`:** sem mudança. Efeito zero em 2024; rever se uma carga futura trouxer escolas sem informação.
