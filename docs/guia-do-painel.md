# Como usar o painel

O [painel analítico](painel.html) permite explorar relações entre infraestrutura
escolar e desempenho no ENEM com dados de 2024. Este guia ajuda a escolher
recortes e interpretar os números; não é necessário instalar o projeto.

[Abrir o painel](painel.html){ .md-button .md-button--primary }

## Comece em três passos

1. **Escolha o recorte.** Nos filtros do topo, selecione **Estado**, **Rede de
   ensino** e **Nota**. Brasil e todas as redes dão uma visão geral; um estado e
   uma rede ajudam a investigar um contexto específico.
2. **Leia a resposta e as contagens.** A seção **Resposta** resume o recorte.
   Confira **escolas do Censo**, **escolas com nota do ENEM** e **média das escolas**.
   As duas populações não são iguais: nem toda escola do Censo participa da junção
   com o ENEM, e nem toda escola encontrada tem nota válida para cada cálculo.
3. **Explore as comparações.** Veja os gráficos de infraestrutura, a comparação
   com/sem item e a cobertura. Antes de concluir, confira a margem e quantas
   escolas puderam ser comparadas.

## Qual parte responde à sua pergunta?

| Quero saber… | Procure no painel |
| --- | --- |
| O que diferencia as escolas com maiores e menores notas | **O que diferencia as escolas de maior e de menor desempenho** |
| Qual a diferença de nota entre escolas com e sem um item | **Quanto a nota muda entre escolas com e sem cada item** |
| Quais escolas estão nas faixas de maior e menor desempenho | **Escolas de maior e de menor desempenho**; a lista usa a média geral |
| Como a presença de um item varia entre estados | **Onde as escolas têm o item?**; use o seletor **Item** dessa seção |
| Quais dados entraram e como os números foram calculados | **Cobertura e método** e suas tabelas de conferência |
| Fazer uma pergunta em português | **Pergunte ao assistente**, quando o serviço estiver configurado e disponível |

O seletor **Item** pertence ao gráfico de presença do item por estado. A comparação
de notas mostra os vários itens; não é necessário selecionar biblioteca nesse
seletor para localizar sua barra na comparação.

## Exemplo: escolas com e sem biblioteca { #exemplo-biblioteca }

1. Abra o painel e escolha **Estado: Brasil**, **Rede de ensino: Todas as redes**
   e **Nota: Média geral**.
2. Vá até **Quanto a nota muda entre escolas com e sem cada item** e procure
   **Biblioteca**. Passe o cursor sobre a barra para conferir a diferença, a
   margem e a cobertura das escolas comparáveis.
3. A diferença ajustada compara escolas da mesma **rede, UF e localização**.
   Uma diferença positiva indica maior média no grupo com biblioteca; uma
   negativa indica menor média. É uma associação observada, não o efeito de
   construir uma biblioteca.
4. Se a barra estiver marcada com asterisco, a diferença é menor ou igual à
   margem de erro. Não a apresente como uma diferença clara entre os grupos.
5. Altere o estado ou a rede e observe se o resultado e a cobertura mudam.
   O valor de um recorte não deve ser reutilizado para descrever outro.

O exemplo não fixa uma nota: use o resultado exibido na versão e no recorte
abertos. Se biblioteca não aparecer, confira as regras de disponibilidade
abaixo; ausência da barra não equivale a diferença zero.

## Como interpretar os números

| Termo | O que significa |
| --- | --- |
| Recorte | Combinação de ano, estado, rede e nota analisada |
| Média das escolas | Cada escola tem o mesmo peso; não é uma média ponderada pelo número de participantes |
| Escolas parecidas | Mesma rede de ensino, mesma UF e mesma localização urbana ou rural |
| Diferença ajustada | Comparação com/sem item dentro desses grupos, combinada segundo a regra do indicador |
| Margem de erro | Faixa indicativa de incerteza da diferença; não é o desvio padrão das notas |
| Desvio padrão | Dispersão das notas entre as escolas do recorte |
| Maior/menor desempenho | Os 20% de escolas com maior/menor nota dentro da própria rede; não são dois grupos fixos nacionais |
| Cobertura da junção | Escolas do ENEM encontradas no Censo |
| Cobertura da comparação | Parte das escolas que pertence aos grupos comparáveis usados no ajuste |

As duas coberturas têm denominadores diferentes. Para fórmulas e filtros exatos,
consulte [métricas](metricas.md) e o [dicionário de dados](dicionario-de-dados.md).

## Por que um resultado pode não aparecer?

- **Grupo pequeno:** grupos com menos de dez escolas com nota têm médias
  suprimidas. Isso não significa que a média seja zero.
- **Poucas escolas comparáveis:** a diferença ajustada usa apenas grupos com
  pelo menos dez escolas de cada lado. Só é publicada se os grupos comparáveis
  reunirem ao menos 50% das escolas, conforme a regra atual.
- **Dados ausentes:** uma escola pode não ter nota válida ou informação de
  infraestrutura disponível. **Não informado** não é o mesmo que **inexistente**.
- **Restrição da seção:** o perfil de maior/menor desempenho é nacional; o
  próprio painel indica quando o recorte estadual não está disponível nele.

Amplie o recorte quando fizer sentido, mantendo explícito que a população mudou.
As regras completas estão em [métricas](metricas.md).

## Perguntas ao assistente

Quando habilitado, o assistente recebe a pergunta e o ano do painel. Por exemplo:

> Qual a diferença de nota entre escolas com e sem biblioteca?

Ele pode responder, pedir esclarecimento ou recusar um recorte não suportado.
Os números vêm das tabelas da Gold embutidas no HTML; a interpretação da pergunta
não transforma a resposta em uma análise causal. Se o assistente estiver
indisponível, os filtros, gráficos e tabelas continuam sendo o caminho de consulta.
Veja [como funciona o assistente](assistente.md#no-painel).

## Limites da análise { #limites }

!!! warning "Associação não demonstra causa"

    O ajuste considera rede, UF e localização. Ele não controla o nível
    socioeconômico, porte e todas as diferenças entre escolas. Não conclua que
    instalar um item aumentaria a nota no valor observado.

- As fontes integradas são de **2024**. A data de geração no rodapé informa
  quando o painel foi produzido, não uma atualização do Censo ou do ENEM.
- O painel publicado é um **retrato da Gold**, não uma consulta ao banco em
  tempo real. Novas vistorias só aparecem após processamento e nova publicação.
- A relação entre infraestrutura e notas não mede a evolução de uma escola
  antes/depois de uma obra.
- A máscara de códigos de escolas com poucos participantes limita a junção
  ENEM × Censo. Consulte a [cobertura medida](enem.md#cobertura-medida).

## Confira a origem ou continue explorando

- [Fontes e cobertura do ENEM](enem.md): de onde vêm os registros e quais entraram.
- [Dicionário de dados](dicionario-de-dados.md): significado de campos, chaves e valores.
- [Métricas](metricas.md): fórmulas, versões, filtros e supressão.
- [Linhagem](linhagem.md): caminho da fonte até os resultados.
- [Priorização de vistorias](etl-reverso.md): como a análise retorna à operação.
