// Listas fechadas que o modelo pode escolher. Os códigos são os mesmos do painel (dim_item e AREAS de
// src/eduinfra/consumo/painel.py) e do assistente da CLI (src/eduinfra/assistente/vocabulario.py);
// tests/test_proxy_assistente.py confere que continuam iguais.

export const UFS = [
    'AC', 'AL', 'AM', 'AP', 'BA', 'CE', 'DF', 'ES', 'GO', 'MA', 'MG', 'MS', 'MT', 'PA', 'PB', 'PE', 'PI',
    'PR', 'RJ', 'RN', 'RO', 'RR', 'RS', 'SC', 'SE', 'SP', 'TO',
];

export const REDES = ['federal', 'estadual', 'municipal', 'privada'];

export const AREAS = {
    media_geral: 'Média geral',
    media_cn: 'Ciências da Natureza',
    media_ch: 'Ciências Humanas',
    media_lc: 'Linguagens',
    media_mt: 'Matemática',
    media_redacao: 'Redação',
};

export const ITENS = {
    biblioteca: 'Biblioteca',
    sala_leitura: 'Sala de leitura',
    lab_ciencias: 'Laboratório de ciências',
    lab_informatica: 'Laboratório de informática',
    quadra_esportes: 'Quadra de esportes',
    parque_infantil: 'Parque infantil',
    patio_coberto: 'Pátio coberto',
    refeitorio: 'Refeitório',
    cozinha: 'Cozinha',
    almoxarifado: 'Almoxarifado',
    agua_potavel: 'Água potável',
    energia_rede_publica: 'Energia da rede pública',
    esgoto_rede_publica: 'Esgoto da rede pública',
    internet: 'Acesso à internet',
    internet_alunos: 'Internet disponível para alunos',
    acessibilidade_rampas: 'Rampas ou vias de acesso acessíveis',
    banheiro_pne: 'Banheiro adaptado para PNE',
};

export const SITUACOES = ['existente', 'inexistente', 'em_obra', 'inutilizavel', 'nao_informado'];

export const CONSULTAS = ['media', 'diferenca_com_sem_item', 'situacao_do_item', 'cobertura', 'perfil_das_faixas', 'ranking_de_estados'];
