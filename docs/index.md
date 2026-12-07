# EduInfra AI

**Infraestrutura escolar e desempenho no ENEM**

Uma escola com biblioteca, laboratório de ciências ou acesso à internet
apresenta desempenho diferente no ENEM? Cruzamos dados do **Censo Escolar e do
ENEM de 2024** para investigar essas relações e apoiar gestores na identificação
de necessidades de infraestrutura.

!!! question "Nossa pergunta de gestão"

    **Como a infraestrutura das escolas se relaciona com o desempenho dos estudantes no ENEM?**

[Explorar o painel](painel.html){ .md-button .md-button--primary }
[Como ler os resultados](guia-do-painel.md){ .md-button }

**Comece pelo painel:** escolha um estado e uma rede, compare os itens e confira
quantas escolas entram na análise. Não precisa escrever consultas nem configurar
um ambiente para explorar os gráficos publicados.

!!! info "Antes de interpretar os números"

    As comparações mostram **associações, não efeitos causais**. O ajuste compara
    escolas da mesma rede, UF e localização urbana ou rural, mas não controla o
    nível socioeconômico. Os dados se referem a 2024; a data de geração do painel
    indica quando o retrato foi produzido, não uma nova edição das fontes.

## Por onde você quer começar?

<div class="grid cards home-routes" markdown="1">

- **Explorar os resultados**

    Para gestores e visitantes que querem investigar perguntas sobre
    infraestrutura e desempenho.

    [Abrir o painel](painel.html) · [Ver um exemplo guiado](guia-do-painel.md#exemplo-biblioteca)

    [Entender o assistente](assistente.md#no-painel) · [Conhecer os limites da análise](guia-do-painel.md#limites)

- **Entender os dados**

    Para pesquisadores e analistas que precisam conferir a origem e o
    significado de cada número.

    [Ver as fontes e a cobertura](enem.md) · [Consultar o dicionário](dicionario-de-dados.md)

    [Entender os indicadores](metricas.md) · [Acompanhar a linhagem](linhagem.md)

- **Conhecer a implementação**

    Para quem quer entender o fluxo, executar o projeto ou avaliar suas decisões.

    [Ver a arquitetura](arquitetura.md) · [Executar o projeto](execucao.md)

    [Conferir testes](testes.md) · [Ler decisões e evidências](adr/README.md)

</div>

## Um exemplo do que investigamos

**Escolas com biblioteca têm desempenho diferente das escolas sem biblioteca?**
O painel apresenta a diferença observada, a margem de erro e a quantidade de
escolas comparáveis. O [exemplo passo a passo](guia-do-painel.md#exemplo-biblioteca)
mostra onde encontrar e como interpretar esses resultados.

Essa comparação **não prova que construir uma biblioteca, por si só, aumenta a
nota no ENEM**. Também não deve ser interpretada como uma avaliação de antes e
depois de uma obra.

## Disponível hoje { #estado-atual-e4 }

| O que você pode fazer | Onde encontrar |
| --- | --- |
| Explorar infraestrutura, notas e diferenças entre escolas | [Painel analítico](painel.html) e [guia de leitura](guia-do-painel.md) |
| Conferir fórmulas, filtros, versões e regras dos indicadores | [Métricas](metricas.md) e [dicionário de dados](dicionario-de-dados.md) |
| Fazer perguntas em português sobre os recortes disponíveis | [Assistentes do painel e da CLI](assistente.md) |
| Entender quais escolas são priorizadas para uma vistoria | [Priorização de vistorias — ETL reverso](etl-reverso.md) |
| Ver como os dados são tratados e transformados | [Arquitetura](arquitetura.md) e [execução](execucao.md) |
| Conferir acessos, tratamento de dados pessoais e rastreabilidade | [Controle de acesso](controle-de-acesso.md), [LGPD](lgpd.md) e [linhagem](linhagem.md) |

Os gráficos e o assistente do painel usam o retrato da Gold embutido no HTML.
O assistente da CLI, o analista e o ETL reverso consultam a camada semântica.
Ver [os dois caminhos na arquitetura](arquitetura.md#consumo-e-assistentes-dois-caminhos).

## Evoluções futuras

INSE e IBGE não estão integrados como fontes da Gold. O INSE foi avaliado em
bancada, com [limites documentados](modelo-analitico.md#por-que-o-ajuste-e-feito-assim-122).
Assistente RAG, busca vetorial e cache permanecem previstos; são diferentes dos
assistentes de consulta às métricas e aos dados do painel já entregues.

## Sobre o projeto e a entrega

Projeto de Sistemas de Banco de Dados 2 — UnB/FCTE, 2026/2.
Veja [fontes, equipe e entregas](projeto.md), o que foi construído nas
[Release Notes 4](release-notes-4.md) e as medições e mudanças de rota no
[diário de bordo](diario/diario-de-bordo.md).
