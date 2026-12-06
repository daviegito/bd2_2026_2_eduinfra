# INSE no estrato da comparação ajustada (#122)

A #122 pede para avaliar se o INSE pode entrar no estrato de rede, UF e localização. A medição abaixo usa a Gold nacional de 2024
(`metricas.base_analise`, 25.151 escolas com média geral do ENEM) e o arquivo de escolas do INSE mais recente publicado pelo INEP.

## Fonte

A [página do INSE no INEP](https://www.gov.br/inep/pt-br/acesso-a-informacao/dados-abertos/indicadores-educacionais/nivel-socioeconomico)
traz as edições 2011-2013, 2015, 2019, 2021 e 2023. Não há edição de 2024. O arquivo usado foi o
[INSE_2023_escolas.xlsx](https://download.inep.gov.br/informacoes_estatisticas/indicadores_educacionais/2023/nivel_socioeconomico/INSE_2023_escolas.xlsx),
com 69.756 escolas: 514 federais, 25.181 estaduais e 44.061 municipais. Nenhuma escola privada aparece no arquivo.

A [nota técnica do INSE 2023](https://download.inep.gov.br/publicacoes/institucionais/estatisticas_e_indicadores/indicador_nivel_socioeconomico_saeb_2023_nota_tecnica.pdf)
explica o motivo. O questionário do Saeb 2023 foi aplicado a alunos do 5º e do 9º ano do ensino fundamental e da 3ª e da 4ª série do
ensino médio. A aplicação foi censitária nas escolas públicas e amostral nas privadas. A coluna `ID_ESCOLA` é o código da escola no Censo
Escolar, então a junção com a Gold é direta por `co_entidade`.

## Como reproduzir

```bash
uv run --no-project --with openpyxl python docs/evidencias/issue-122/preparar_inse.py INSE_2023_escolas.xlsx inse_2023.csv
docker compose cp inse_2023.csv banco:/tmp/inse_2023.csv
docker compose exec -T banco sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -A -F " | "' < docs/evidencias/issue-122/consultas-inse.sql
```

As consultas estão em [consultas-inse.sql](consultas-inse.sql) e a saída em [saida-consultas-inse.txt](saida-consultas-inse.txt). Elas
usam só tabelas temporárias e não alteram a Gold. O ajuste repete a regra da métrica `diferenca_media_com_sem_item` 2.0.0, com mínimo
de 10 escolas de cada lado e peso `n1 * n2 / (n1 + n2)`. Na versão com INSE, o nível do INSE (I a VII) entra como quarta variável do
estrato.

## Resultado

| Rede | Escolas com ENEM | Com INSE 2023 | Cobertura |
| --- | ---: | ---: | ---: |
| estadual | 17.706 | 17.272 | 97,5% |
| federal | 598 | 495 | 82,8% |
| municipal | 106 | 95 | 89,6% |
| privada | 6.741 | 0 | 0,0% |
| total | 25.151 | 17.862 | 71,0% |

Nas 17.862 escolas públicas com INSE, a correlação entre a média geral do ENEM e a média do INSE é 0,603.

A tabela abaixo compara o ajuste atual com o ajuste que inclui o nível do INSE, nas mesmas 17.862 escolas.

| Item | Ajuste atual | Margem | Comparáveis | Com nível do INSE | Margem | Comparáveis |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| biblioteca | 13,0 | 1,5 | 91,7% | 10,0 | 1,4 | 73,6% |
| lab_ciencias | 10,0 | 1,0 | 94,7% | 6,9 | 0,9 | 87,9% |
| esgoto_rede_publica | 5,8 | 1,2 | 93,9% | 0,4 | 1,1 | 84,0% |
| quadra_esportes | 5,1 | 1,4 | 92,2% | 2,2 | 1,3 | 81,6% |
| lab_informatica | 4,2 | 1,2 | 91,4% | 3,1 | 1,0 | 80,7% |
| parque_infantil | 5,2 | 4,0 | 50,5% | -0,9 | 3,3 | 35,5% |
| internet | 3,4 | 3,6 | 10,8% | 2,4 | 3,3 | 7,8% |
| cozinha | -1,6 | 4,3 | 39,7% | -6,1 | 4,2 | 28,8% |

## Leitura

Com o nível do INSE no estrato, todas as diferenças positivas diminuem. A do esgoto cai de 5,8 para 0,4 pontos e fica dentro da margem.
A do parque infantil muda de sinal, mas a parte comparável cai para 35,5%, abaixo dos 50% exigidos para publicar. A parte comparável
cai em todos os itens, porque o mesmo número de escolas se divide em mais estratos.

O INSE não entrou no estrato. Isso tiraria do ajuste as 6.741 escolas privadas (26,8% das escolas com nota), que não têm INSE no
arquivo por escola. Além disso, o INSE é de 2023 e descreve alunos do Saeb, que não são os participantes do ENEM 2024. A medição
confirma que parte da diferença que sobra depois do ajuste por rede, UF e localização acompanha o nível socioeconômico. Por isso o
painel e o assistente continuam dizendo que a comparação é uma associação e não controla o INSE.
