{# Comparação dentro do estrato (mesma rede, UF e localização). Sem ela, o total mistura escolas diferentes
   e pode apontar para o lado contrário de todos os estratos (paradoxo de Simpson).
   Peso nulo tira o estrato de todas as somas: falta escola em um dos lados ou a UF não é conhecida. #}
{% macro peso_do_estrato(lado_a, lado_b) -%}
case when sg_uf <> 'NI' and least({{ lado_a }}, {{ lado_b }}) >= {{ var('minimo_escolas') }}
    then {{ lado_a }}::numeric * {{ lado_b }} / ({{ lado_a }} + {{ lado_b }}) end
{%- endmacro %}

{% macro media_ajustada(valor) -%}
sum(peso * {{ valor }}) / sum(peso)
{%- endmacro %}

{# Supõe escolas independentes entre si, então a margem é indicativa. 1.96 é o valor da normal para 95%. #}
{% macro margem_ajustada(variancia) -%}
1.96 * sqrt(sum(peso * peso * {{ variancia }})) / sum(peso)
{%- endmacro %}

{% macro escolas_comparaveis(total) -%}
coalesce(sum({{ total }}) filter (where peso is not null), 0)::bigint
{%- endmacro %}

{% macro ajuste_publicavel() -%}
(n_escolas_comparaveis > 0 and 100.0 * n_escolas_comparaveis >= {{ var('cobertura_minima_pct') }} * n_escolas_dos_estratos)
{%- endmacro %}
